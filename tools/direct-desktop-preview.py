#!/usr/bin/env python3
"""One-command launcher preview via official Lightning SDK.
Explicit opt-in to an externally reachable HTTPS port, protected by the existing
desktop authentication. No VNC port exposure, GPU provisioning, or auto-start.
The port registration may persist after the temporary desktop closes.
"""
import base64, datetime, http.client, json, os, pathlib, queue, re, secrets, signal, ssl, subprocess, sys, threading, time
from urllib.parse import urlsplit

ROOT=pathlib.Path(__file__).resolve().parent

def sdk_url(port):
    code = """
import contextlib, json, os, sys
port=int(sys.argv[1])
with open(os.devnull,'w') as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
    from lightning_sdk import Studio
    s=Studio(create_ok=False)
    if getattr(s.machine,'slug',None)!='cpu-4':
        raise RuntimeError('CPU Studio not confirmed')
    endpoints=s.list_ports()
    existing=[e for e in endpoints if str(port) in [str(p) for p in (e.ports or [])]]
    matches=existing or s.add_ports(port)
    urls=[str(u) for e in matches for u in (e.urls or [])]
print(json.dumps(urls))
"""
    env=dict(os.environ,DEBUG="0",LIGHTNING_DEBUG="0")
    r=subprocess.run([sys.executable,"-c",code,str(port)],env=env,capture_output=True,text=True,timeout=45)
    if r.returncode: raise RuntimeError("Lightning SDK port lookup/registration failed")
    urls=json.loads(r.stdout.strip().splitlines()[-1])
    for url in urls:
        u=urlsplit(url)
        host=u.hostname or ""
        if (u.scheme=="https" and (host.endswith(".litng.ai") or host.endswith(".lightning.ai"))
            and not u.username and not u.password and not u.query and not u.fragment
            and u.port in (None,443) and u.path in ("","/")):
            return "https://"+host
    raise RuntimeError("No recognized HTTPS preview URL returned")

def request(base,path,password=None,ws=False):
    u=urlsplit(base)
    conn=http.client.HTTPSConnection(u.hostname,443,timeout=7,context=ssl.create_default_context())
    headers={}
    if password:
        headers["Authorization"]="Basic "+base64.b64encode(("desktop:"+password).encode()).decode()
    if ws:
        headers.update({"Connection":"Upgrade","Upgrade":"websocket","Sec-WebSocket-Version":"13",
                        "Sec-WebSocket-Key":base64.b64encode(secrets.token_bytes(16)).decode(),
                        "Origin":base,"Sec-WebSocket-Protocol":"binary"})
    try:
        conn.request("GET",path,headers=headers)
        r=conn.getresponse()
        return r.status,r.read(65536) if not ws and r.status==200 else b""
    finally:
        conn.close()

def publish(status):
    body="Direct HTTPS preview check — "+datetime.datetime.now(datetime.timezone.utc).isoformat()+"\n\n- Result: "+status+"\n- UEFN editor: NOT VERIFIED\n\nNo URL, credentials, or raw logs published. No GPU changes."
    try:
        subprocess.run(["gh","api","--hostname","github.com","--method","POST",
                        "repos/jalevras1/fortnite-world/issues/1/comments","-f","body="+body],
                       capture_output=True,timeout=20)
    except (OSError,subprocess.SubprocessError): pass

def main():
    if sys.argv[1:]!=["--authorize-https"]:
        raise SystemExit("Use --authorize-https to approve an externally reachable password-protected preview.")
    if os.geteuid()==0: raise SystemExit("Use your normal Studio user.")
    p=subprocess.Popen([sys.executable,str(ROOT/"studio-desktop-manager.py"),"--restart"],
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True)
    q=queue.Queue()
    def reader():
        for line in p.stdout: q.put(line.rstrip())
        q.put(None)
    threading.Thread(target=reader,daemon=True).start()
    status="desktop_not_ready"
    try:
        port=0; password=None; vnc=None
        print("Starting managed CPU desktop and checking direct HTTPS access.",flush=True)
        deadline=time.monotonic()+115
        while time.monotonic()<deadline:
            try: line=q.get(timeout=1)
            except queue.Empty: continue
            if line is None: break
            m=re.fullmatch(r"LOCAL DESKTOP READY: port (\d+), path /vnc.html",line)
            if m: port=int(m[1])
            if line.startswith("Browser password: "): password=line.split(": ",1)[1]
            if line.startswith("VNC password: "): vnc=line.split(": ",1)[1]
            if port and password and vnc: break
        if not (6080<=port<6100 and password and vnc):
            raise RuntimeError("Desktop did not become ready")
        # Verify local HTTP and WebSocket authentication before exposing anything.
        c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
        try:
            c.request("GET","/websockify",headers={"Connection":"Upgrade","Upgrade":"websocket",
                "Sec-WebSocket-Version":"13","Sec-WebSocket-Key":base64.b64encode(secrets.token_bytes(16)).decode()})
            if c.getresponse().status not in (401,403):
                raise RuntimeError("Local unauthenticated WebSocket rejection not confirmed")
        finally: c.close()
        status="sdk_https_registration_failed"
        base=sdk_url(port)
        status="https_auth_or_websocket_not_verified"
        # Never follow redirects or send credentials to an unrecognized domain.
        # Verify both unauthenticated denial and authenticated access.
        for _ in range(4):
            try:
                a,_=request(base,"/vnc.html")
                b,page=request(base,"/vnc.html",password)
                c,_=request(base,"/websockify",ws=True)
                d,_=request(base,"/websockify",password,ws=True)
                if a==401 and b==200 and b"noVNC" in page and c in (401,403) and d==101: break
            except (OSError,http.client.HTTPException): pass
            time.sleep(2)
        else:
            raise RuntimeError("HTTPS authentication or WebSocket checks failed. Closing desktop; no Epic login attempted.")
        status="direct_https_preview_verified"
        publish(status)
        print("\nDIRECT DESKTOP LINK:",base+"/vnc.html",flush=True)
        print("Username: desktop\nBrowser password:",password,"\nVNC password:",vnc,flush=True)
        print("Open the link in Chrome. Keep these credentials private. No Epic download yet.",flush=True)
        print("The desktop expires automatically; Ctrl+C closes it. The registered port may remain listed in Lightning.",flush=True)
        p.wait(timeout=1250)
    except (KeyboardInterrupt,subprocess.TimeoutExpired):
        print("Session stopped or timed out.",flush=True)
    except Exception:
        print("Direct preview not verified. Closing the desktop safely.",flush=True)
        publish(status)
        raise SystemExit(1)
    finally:
        if p.poll() is None:
            p.send_signal(signal.SIGINT)
            try: p.wait(timeout=18)
            except subprocess.TimeoutExpired:
                p.terminate()
                try: p.wait(timeout=10)
                except subprocess.TimeoutExpired: p.kill(); p.wait()

if __name__=="__main__": main()
