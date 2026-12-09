#!/usr/bin/env python3
"""Bounded graphical startup check; no credentials, GPU switch or public ports."""
import os, sys, subprocess, tempfile, pathlib, shlex, shutil, signal, time, re, datetime
REPO = "jalevras1/fortnite-world"
PKG = "epic-games-launcher"

def run(args, timeout=10, **kw):
    return subprocess.run(args, text=True, capture_output=True, timeout=timeout, **kw)

def report(status):
    msg = ("Epic launcher graphical smoke test — " +
           datetime.datetime.now(datetime.timezone.utc).isoformat() +
           "\n\n- Result: " + status +
           "\n- UEFN installation and startup: NOT TESTED\n\n"
           "No credentials, raw logs, public ports, GPU switches or game downloads requested.")
    if shutil.which("gh"):
        try:
            r = run(["gh", "api", "--hostname", "github.com", "--method", "POST",
                     "repos/"+REPO+"/issues/1/comments", "-f", "body="+msg,
                     "--jq", ".id"], 20)
            print("GitHub report:", "posted" if r.returncode == 0 and r.stdout.strip().isdigit() else "not posted")
        except subprocess.TimeoutExpired:
            print("GitHub report timed out.")

def check():
    if os.geteuid() == 0:
        return "refused_root"
    if shutil.which("nvidia-smi"):
        try:
            if run(["nvidia-smi","-L"]).returncode == 0:
                return "switch_to_free_cpu_first"
        except subprocess.TimeoutExpired:
            return "gpu_status_unverified"
    if not shutil.which("xvfb-run"):
        return "virtual_display_missing"
    listing = run(["dpkg","-L",PKG])
    if listing.returncode:
        return "launcher_package_missing"
    entries = []
    for file in listing.stdout.splitlines():
        if file.endswith(".desktop") and "/applications/" in file:
            try:
                block = pathlib.Path(file).read_text().split("[Desktop Entry]",1)[1].split("\n[",1)[0]
                line = next(x for x in block.splitlines() if x.startswith("Exec="))
                command = [x for x in shlex.split(line[5:]) if x not in ("%u","%U","%f","%F","%i","%c","%k")]
                if command and not any("%" in x for x in command):
                    entries.append(command)
            except (OSError, ValueError, StopIteration, IndexError):
                pass
    if not entries:
        return "launcher_desktop_command_not_found"
    # Query named mapped top-level windows via Xlib, without needing x11-utils.
    helper = """
import ctypes as c, ctypes.util, os, subprocess, sys, time
lib = c.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
W = c.c_ulong
D = c.c_void_p
lib.XOpenDisplay.argtypes=[c.c_char_p]; lib.XOpenDisplay.restype=D
lib.XDefaultRootWindow.argtypes=[D]; lib.XDefaultRootWindow.restype=W
lib.XQueryTree.argtypes=[D,W,c.POINTER(W),c.POINTER(W),c.POINTER(c.POINTER(W)),c.POINTER(c.c_uint)]
lib.XQueryTree.restype=c.c_int
lib.XFetchName.argtypes=[D,W,c.POINTER(c.c_void_p)]; lib.XFetchName.restype=c.c_int
lib.XFree.argtypes=[c.c_void_p]; lib.XFree.restype=c.c_int
lib.XCloseDisplay.argtypes=[D]
d = lib.XOpenDisplay(None)
if not d: sys.exit(12)
root = lib.XDefaultRootWindow(d)
def names():
    rt, parent, children, n = W(),W(),c.POINTER(W)(),c.c_uint()
    values=[]
    if lib.XQueryTree(d,root,c.byref(rt),c.byref(parent),c.byref(children),c.byref(n)):
        for i in range(n.value):
            name=c.c_void_p()
            if lib.XFetchName(d,children[i],c.byref(name)) and name.value:
                values.append(c.string_at(name).decode(errors="replace").lower())
                lib.XFree(name)
        if children: lib.XFree(children)
    return values
try:
    before=set(names())
    p=subprocess.Popen(sys.argv[1:],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(24):
        time.sleep(2)
        titles=set(names())-before
        if any("epic" in title for title in titles):
            sys.exit(0)
        if p.poll() not in (None,0):
            sys.exit(13)
    sys.exit(14)
finally:
    lib.XCloseDisplay(d)
"""
    with tempfile.TemporaryDirectory(prefix="fw-launcher-test-") as temp:
        env=os.environ.copy()
        # Do not access existing launcher login state or write persistent test data.
        for key, sub in (("HOME","home"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache"),("XDG_DATA_HOME","data"),("XDG_STATE_HOME","state")):
            path=pathlib.Path(temp)/sub
            path.mkdir(mode=0o700)
            env[key]=str(path)
        env["LIBGL_ALWAYS_SOFTWARE"]="1"
        env.pop("WAYLAND_DISPLAY",None)
        env.pop("DBUS_SESSION_BUS_ADDRESS",None)
        # Do not pass developer credentials to the tested application.
        for key in list(env):
            if re.search(r"token|secret|password|api.?key|credential",key,re.I):
                env.pop(key,None)
        args=["xvfb-run","-a","-s","-screen 0 1280x720x24"]
        if shutil.which("dbus-run-session"):
            args+=["dbus-run-session","--"]
        args += [sys.executable,"-c",helper]+entries[0]
        p=subprocess.Popen(args,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            rc=p.wait(timeout=75)
            return {0:"epic_named_window_detected",12:"virtual_display_failed",13:"launcher_process_exited_with_error",14:"no_epic_window_detected"}.get(rc,"startup_failed")
        except subprocess.TimeoutExpired:
            return "startup_timeout"
        finally:
            try: os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            time.sleep(1)
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            p.wait()

if __name__ == "__main__":
    try:
        status=check()
    except (OSError, subprocess.SubprocessError):
        status="environment_check_failed"
    print("Launcher startup result:",status)
    report(status)
    print("This tests window creation only, not login or UEFN compatibility.")
    sys.exit(0 if status=="epic_named_window_detected" else 1)
