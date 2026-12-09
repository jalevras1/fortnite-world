#!/usr/bin/env python3
"""One-command desktop repair. CPU only; no install, remote shell, or public ports."""
import datetime, fcntl, hashlib, json, os, pathlib, re, shutil, signal, socket, subprocess, threading, time
ROOT=pathlib.Path(__file__).resolve().parent
REPO="jalevras1/fortnite-world"
APPROVED_SHA="60725cd553b279e4967f038386aa52b7c688beb2"
def report(status, port=None):
    data={"status":status,"uefn_live_editor_verified":False,"browser_preview_verified":False}
    if port is not None: data["web_port"]=port
    body="Managed desktop report — "+datetime.datetime.now(datetime.timezone.utc).isoformat()+"\n\n"+json.dumps(data,sort_keys=True)+"\n\nNo passwords, raw logs, GPU switches or game downloads."
    try:
        r=subprocess.run(["gh","api","--hostname","github.com","--method","POST","repos/"+REPO+"/issues/1/comments","-f","body="+body,"--jq",".id"],capture_output=True,text=True,timeout=20)
        print("GitHub status:", "reported" if r.returncode==0 and r.stdout.strip().isdigit() else "not posted",flush=True)
    except (OSError,subprocess.TimeoutExpired): print("GitHub report unavailable.",flush=True)
def owned_processes(name, switches):
    # Inspect only processes belonging to this user. Match exact script path and arguments,
    # never a substring, executable name alone, a port owner, or arbitrary shell text.
    for proc in pathlib.Path("/proc").iterdir():
        if not proc.name.isdecimal() or int(proc.name)==os.getpid(): continue
        try:
            if proc.stat().st_uid!=os.getuid(): continue
            args=(proc/"cmdline").read_bytes().split(b"\0")
            args=[os.fsdecode(x) for x in args if x]
            if len(args)<3: continue
            exe=pathlib.Path(args[0]).name
            if name.endswith(".py") and not re.fullmatch(r"python(?:3(?:\.\d+)?)?",exe): continue
            if name.endswith(".sh") and exe!="bash": continue
            path=(proc/"cwd").resolve()/args[1] if not os.path.isabs(args[1]) else pathlib.Path(args[1])
            if path.resolve()!=ROOT/name or tuple(args[2:]) not in switches: continue
            yield int(proc.name)
        except (OSError,ValueError): continue
def stop_known(name,switches,sig):
    for pid in list(owned_processes(name,switches)):
        try:
            # pidfd protects against PID reuse. Revalidate the command after opening it.
            with_pidfd=hasattr(os,"pidfd_open") and hasattr(signal,"pidfd_send_signal")
            if not with_pidfd: continue
            fd=os.pidfd_open(pid)
            try:
                if pid in set(owned_processes(name,switches)): signal.pidfd_send_signal(fd,sig)
            finally: os.close(fd)
        except OSError: pass
def free_port(candidates):
    for port in candidates:
        with socket.socket() as s:
            try: s.bind(("127.0.0.1",port)); return port
            except OSError: continue
    raise RuntimeError("no_free_local_port")
def terminate(p):
    if p is None: return
    try: os.killpg(p.pid,signal.SIGTERM)
    except ProcessLookupError: pass
    try: p.wait(timeout=8)
    except subprocess.TimeoutExpired: pass
    try: os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError: pass
    p.wait()
def main():
    if os.geteuid()==0: raise SystemExit("Run as your normal Studio user.")
    if shutil.which("nvidia-smi"):
        try:
            if subprocess.run(["nvidia-smi","-L"],capture_output=True,timeout=8).returncode==0:
                raise SystemExit("Switch to free CPU first.")
        except subprocess.TimeoutExpired: raise SystemExit("GPU state unclear; no desktop started.")
    launcher=ROOT/"launcher-desktop-managed.sh"
    data=launcher.read_bytes()
    if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=APPROVED_SHA:
        raise SystemExit("Managed launcher integrity check failed.")
    if not all(shutil.which(x) for x in ("bash","x11vnc","websockify","xvfb-run","dbus-run-session","curl")) or not pathlib.Path("/usr/share/novnc/vnc.html").is_file():
        raise SystemExit("Desktop packages missing; no installation attempted.")
    state=pathlib.Path.home()/".local/state/fortnite-bridge"
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (state/"lock").open("a") as lock:
        print("Checking existing Fortnite sessions...",flush=True)
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            stop_known("studio-bridge.py",{("--listen",),("--listen","--allow-desktop")},signal.SIGINT)
            stop_known("studio-desktop-manager.py",{("--restart",)},signal.SIGTERM)
            limit=time.monotonic()+25
            while True:
                try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB); break
                except BlockingIOError:
                    if time.monotonic()>limit:
                        report("existing_bridge_lock_not_released")
                        raise SystemExit("Another session still holds the lock. No unrelated process was stopped.")
                    time.sleep(0.5)
        # Stop only our old verified desktop session, allowing its cleanup trap to run.
        for name in ("launcher-desktop.sh","launcher-desktop-managed.sh"):
            stop_known(name,{("--session",)},signal.SIGTERM)
        limit=time.monotonic()+15
        while any(list(owned_processes(n,{("--session",)})) for n in ("launcher-desktop.sh","launcher-desktop-managed.sh")):
            if time.monotonic()>limit:
                report("old_desktop_cleanup_incomplete")
                raise SystemExit("Previous desktop did not shut down safely.")
            time.sleep(0.5)
        web=free_port(range(6080,6100))
        vnc=free_port(range(5907,5930))
        env=os.environ.copy()
        env.update(FW_WEB_PORT=str(web),FW_VNC_PORT=str(vnc))
        ready=threading.Event()
        p=None
        try:
            print("Starting a fresh private desktop on port",web,flush=True)
            p=subprocess.Popen(["bash",str(launcher),"--run-only"],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True)
            def display():
                for line in p.stdout:
                    print(line,end="",flush=True)
                    if line.startswith("LOCAL DESKTOP READY:"): ready.set()
            threading.Thread(target=display,daemon=True).start()
            limit=time.monotonic()+65
            while p.poll() is None and time.monotonic()<limit and not ready.wait(0.5): pass
            if not ready.is_set() or p.poll() is not None:
                report("managed_desktop_start_failed")
                raise SystemExit("Desktop could not start. See local terminal output.")
            report("managed_local_desktop_ready",web)
            print("Use the PRIVATE authenticated HTTPS preview for port",web,"and /vnc.html.",flush=True)
            print("Do not share passwords or expose the VNC port. Ctrl+C closes this session.",flush=True)
            p.wait(timeout=1250)
        finally: terminate(p)
if __name__=="__main__":
    import sys
    if sys.argv[1:]!=["--restart"]: raise SystemExit("Use --restart to approve replacing previous Fortnite desktop sessions.")
    def interrupted(signum,frame): raise KeyboardInterrupt
    for sig in (signal.SIGTERM,signal.SIGHUP): signal.signal(sig,interrupted)
    try: main()
    except KeyboardInterrupt: print("\nManaged session stopped.",flush=True)
    except subprocess.TimeoutExpired: print("Managed session timed out and was cleaned up.",flush=True)
