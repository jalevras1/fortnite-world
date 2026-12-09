#!/usr/bin/env python3
"""Bounded Studio bridge: fixed diagnostics and explicitly opted-in desktop startup.
No arbitrary shell, remote code downloads, credential transfer, or GPU provisioning.
"""
import argparse, base64, datetime, fcntl, hashlib, json, os, pathlib, re, shutil, signal, socket, subprocess, threading, time
REPO="jalevras1/fortnite-world"
DESKTOP_SHA="2e5fe8282d2a9945b77facac95e22de301482c35"
def gh(*args):
    return subprocess.run(["gh","api","--hostname","github.com",*args],capture_output=True,text=True,timeout=20)
def command_ok(args):
    try:
        return subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=8).returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False
def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1",port),timeout=1): return True
    except OSError: return False
def probe():
    return {"wine_available":bool(shutil.which("wine64") or pathlib.Path("/usr/lib/wine/wine64").is_file()),
            "virtual_display_available":bool(shutil.which("xvfb-run")),
            "epic_package_installed":command_ok(["dpkg-query","-s","epic-games-launcher"]),
            "uefn_live_editor_verified":False}
def ports():
    return {"vnc_listener_detected":port_open(5907),"web_listener_detected":port_open(6080)}
def publish(task_id,op,values):
    body="Studio execution bridge report — "+datetime.datetime.now(datetime.timezone.utc).isoformat()+"\n\nTask: "+task_id+"\nOperation: "+op+"\nResult: "+json.dumps(values,sort_keys=True)+"\n\nNo credentials or raw logs posted; no GPU changes or game installation."
    result=gh("--method","POST","repos/"+REPO+"/issues/1/comments","-f","body="+body,"--jq",".id")
    if result.returncode or not result.stdout.strip().isdigit(): raise ValueError("GitHub report write failed")
def start_desktop():
    if any(ports().values()):
        return None,{"status":"ports_busy_no_processes_killed"}
    if not all(shutil.which(x) for x in ("x11vnc","websockify","xvfb-run","dbus-run-session","curl")) or not pathlib.Path("/usr/share/novnc/vnc.html").is_file():
        return None,{"status":"packages_missing_no_installation"}
    script=pathlib.Path(__file__).resolve().with_name("launcher-desktop.sh")
    data=script.read_bytes()
    if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=DESKTOP_SHA:
        return None,{"status":"approved_local_script_mismatch"}
    # Local terminal only: the output may contain temporary passwords.
    # GitHub receives fixed result labels, never process output.
    p=subprocess.Popen(["bash",str(script),"--run-only"],stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True)
    ready=threading.Event()
    def display():
        for line in p.stdout:
            print(line,end="",flush=True)
            if line.startswith("LOCAL DESKTOP READY:"): ready.set()
    threading.Thread(target=display,daemon=True).start()
    deadline=time.monotonic()+65
    try:
        while time.monotonic()<deadline and p.poll() is None:
            if ready.wait(0.5):
                return p,{"status":"local_desktop_ready","web_preview_verified":False,"uefn_live_editor_verified":False}
        stop(p)
        return None,{"status":"desktop_start_failed_or_timed_out"}
    except BaseException:
        stop(p)
        raise
def stop(p):
    if p is None: return
    try: os.killpg(p.pid,signal.SIGTERM)
    except ProcessLookupError: pass
    try: p.wait(timeout=8)
    except subprocess.TimeoutExpired: pass
    try: os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError: pass
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--listen",action="store_true",help="Listen for up to eight minutes")
    parser.add_argument("--allow-desktop",action="store_true",help="Allow one temporary authenticated desktop in this terminal")
    args=parser.parse_args()
    if not shutil.which("gh"): raise SystemExit("GitHub CLI unavailable")
    if shutil.which("nvidia-smi") and command_ok(["nvidia-smi","-L"]): raise SystemExit("Switch to free CPU first")
    state=pathlib.Path.home()/".local/state/fortnite-bridge"
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (state/"lock").open("a") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise SystemExit("A bridge is already running. Stop that bridge or let its eight-minute session end.")
        seen=state/"completed"
        done=set(seen.read_text().splitlines()) if seen.exists() else set()
        deadline=time.monotonic()+(480 if args.listen else 0)
        print("Studio bridge active; fixed approved operations only.",flush=True)
        while True:
            desktop=None
            try:
                response=gh("repos/"+REPO+"/contents/.automation/studio-task.json?ref=main")
                if response.returncode: raise ValueError("GitHub task read failed")
                file=json.loads(response.stdout)
                task=json.loads(base64.b64decode(file["content"]))
                if not isinstance(task,dict) or set(task)!={"id","operation"}: raise ValueError("Invalid task")
                task_id=task["id"]; op=task["operation"]
                if not isinstance(task_id,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",task_id) or op not in ("probe","launcher_ports","launcher_desktop"):
                    raise ValueError("Unsupported task")
                if task_id not in done:
                    if op=="launcher_desktop":
                        if not args.allow_desktop: raise ValueError("Desktop startup not opted in")
                        desktop,values=start_desktop()
                    else:
                        values={"probe":probe,"launcher_ports":ports}[op]()
                    publish(task_id,op,values)
                    with seen.open("a") as out: out.write(task_id+"\n")
                    done.add(task_id)
                    print("Task completed and reported:",task_id,flush=True)
                    if desktop:
                        print("Desktop is active. Open the private HTTPS preview; Ctrl+C stops this session.",flush=True)
                        # Do not accept more tasks during an interactive login session.
                        desktop.wait(timeout=1250)
                        break
            except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError):
                print("Task read, execution or report failed. No arbitrary command executed.",flush=True)
            finally:
                if desktop: stop(desktop)
            if time.monotonic()>=deadline: break
            time.sleep(min(30,max(0,deadline-time.monotonic())))
        print("Bridge stopped. No machine or sleep settings changed.",flush=True)
if __name__=="__main__": main()
