#!/usr/bin/env python3
"""Bounded Studio-side bridge. Accepts only built-in read-only checks from main.
No remote shell, dynamic script downloads, credentials transfer, GPU switching, or wakeups.
"""
import argparse, base64, datetime, fcntl, json, os, pathlib, re, shutil, socket, subprocess, time
REPO="jalevras1/fortnite-world"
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
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--listen",action="store_true",help="Listen for up to eight minutes on the already-running CPU Studio")
    args=parser.parse_args()
    if not shutil.which("gh"): raise SystemExit("GitHub CLI unavailable")
    if shutil.which("nvidia-smi") and command_ok(["nvidia-smi","-L"]): raise SystemExit("Switch to free CPU first")
    state=pathlib.Path.home()/".local/state/fortnite-bridge"
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (state/"lock").open("a") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise SystemExit("A bridge is already running")
        seen=state/"completed"
        done=set(seen.read_text().splitlines()) if seen.exists() else set()
        deadline=time.monotonic()+(480 if args.listen else 0)
        print("Studio bridge active; approved checks only; no public ports.",flush=True)
        while True:
            try:
                response=gh("repos/"+REPO+"/contents/.automation/studio-task.json?ref=main")
                if response.returncode: raise ValueError("GitHub task read failed")
                file=json.loads(response.stdout)
                task=json.loads(base64.b64decode(file["content"]))
                if not isinstance(task,dict) or set(task)!={"id","operation"}: raise ValueError("Invalid task")
                id=task["id"]; op=task["operation"]
                if not isinstance(id,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",id) or op not in ("probe","launcher_ports"):
                    raise ValueError("Unsupported task")
                if id not in done:
                    values={"probe":probe,"launcher_ports":ports}[op]()
                    body="Studio execution bridge report — "+datetime.datetime.now(datetime.timezone.utc).isoformat()+"\n\nTask: "+id+"\nOperation: "+op+"\nResult: "+json.dumps(values,sort_keys=True)+"\n\nNo credentials, raw logs, GPU changes, or game installation."
                    result=gh("--method","POST","repos/"+REPO+"/issues/1/comments","-f","body="+body,"--jq",".id")
                    if result.returncode or not result.stdout.strip().isdigit(): raise ValueError("GitHub report write failed")
                    with seen.open("a") as out: out.write(id+"\n")
                    done.add(id)
                    print("Task completed and reported:",id,flush=True)
            except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError):
                print("Task read or report failed; no arbitrary command executed.",flush=True)
            if time.monotonic()>=deadline: break
            time.sleep(min(30,max(0,deadline-time.monotonic())))
        print("Bridge stopped. No machine or sleep settings changed.",flush=True)
if __name__=="__main__": main()
