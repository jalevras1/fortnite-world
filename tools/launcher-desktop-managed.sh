#!/usr/bin/env bash
# Temporary authenticated launcher desktop. No GPU switch, public-port creation,
# automatic game downloads, or credentials in GitHub. Run from your own Studio.
set -euo pipefail
umask 077
export FW_VNC_PORT="${FW_VNC_PORT:-5907}" FW_WEB_PORT="${FW_WEB_PORT:-6080}"
[[ "$FW_VNC_PORT" =~ ^59[0-9][0-9]$ && "$FW_WEB_PORT" =~ ^60[0-9][0-9]$ ]] || { echo "Invalid local desktop ports."; exit 1; }
if [[ $EUID -eq 0 ]]; then echo "Run as your normal Studio user, not root."; exit 1; fi
if command -v nvidia-smi >/dev/null && nvidia-smi -L >/dev/null 2>&1; then
  echo "Switch to the free CPU machine first."; exit 1
fi
if [[ "${1:-}" != "--session" ]]; then
  if [[ "${1:-}" != "--install" && "${1:-}" != "--run-only" ]]; then
    echo "Usage: bash tools/launcher-desktop.sh --install or --run-only"; exit 2
  fi
  if ! command -v x11vnc >/dev/null || ! command -v websockify >/dev/null || [[ ! -f /usr/share/novnc/vnc.html ]]; then
    [[ "${1:-}" == "--install" ]] || { echo "Desktop packages missing; no installation requested."; exit 1; }
    sudo -n true || { echo "Package installation not available."; exit 1; }
    sudo -n apt-get -o Acquire::Retries=0 update
    echo "Check the displayed package size against your free storage allowance; decline if it does not fit."
    sudo apt-get --no-remove --no-install-recommends install x11vnc novnc websockify
  fi
  command -v xvfb-run >/dev/null
  command -v dbus-run-session >/dev/null
  runtime="$(mktemp -d /tmp/fw-runtime.XXXXXX)"
  chmod 700 "$runtime"
  export XDG_RUNTIME_DIR="$runtime"
  trap 'rm -rf -- "$runtime"' EXIT
  xvfb-run -a -s "-screen 0 1280x800x24 -nolisten tcp" dbus-run-session -- bash "$0" --session
  exit $?
fi
[[ -n "${DISPLAY:-}" ]] || { echo "Private virtual display missing."; exit 1; }
work="$(mktemp -d /tmp/fw-launcher-desktop.XXXXXX)"
vpid=; wpid=; lpid=
cleanup() {
  trap - EXIT
  for p in "$wpid" "$vpid" "$lpid"; do
    if [[ -n "$p" ]]; then kill "$p" 2>/dev/null || true; fi
  done
  for p in "$wpid" "$vpid" "$lpid"; do
    if [[ -n "$p" ]]; then wait "$p" 2>/dev/null || true; fi
  done
  rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# Refuse to reuse ports belonging to another process.
python3 - <<'PY'
import os, socket
for port in (int(os.environ["FW_VNC_PORT"]),int(os.environ["FW_WEB_PORT"])):
    with socket.socket() as s:
        try: s.bind(("127.0.0.1", port))
        except OSError: raise SystemExit(f"Port {port} already in use. Stop the previous session first.")
PY
webpass="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
vncpass="$(python3 -c 'import secrets,string; print("".join(secrets.choice(string.ascii_letters+string.digits) for _ in range(8)))')"
x11vnc -storepasswd "$vncpass" "$work/vnc.pass" >/dev/null 2>&1
chmod 600 "$work/vnc.pass"
x11vnc -localhost -rfbport "$FW_VNC_PORT" -rfbauth "$work/vnc.pass" -forever -shared -noxdamage -quiet >"$work/vnc.log" 2>&1 &
vpid=$!
websockify --web /usr/share/novnc --web-auth --auth-plugin BasicHTTPAuth --auth-source "desktop:$webpass" "127.0.0.1:$FW_WEB_PORT" "127.0.0.1:$FW_VNC_PORT" >"$work/web.log" 2>&1 &
wpid=$!
# Fail closed unless unauthenticated HTTP access is denied and authenticated
# access works. The WebSocket uses the same authentication plugin.
ready=0
for _ in $(seq 1 20); do
  kill -0 "$vpid" 2>/dev/null && kill -0 "$wpid" 2>/dev/null || { echo "Desktop server failed to start."; exit 1; }
  code="$(curl --noproxy '*' -s --max-time 2 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$FW_WEB_PORT/vnc.html" || true)"
  if [[ "$code" == 401 ]]; then ready=1; break; fi
  if [[ "$code" == 200 ]]; then echo "Unauthenticated access detected. Shutting down."; exit 1; fi
  sleep 1
done
[[ "$ready" == 1 ]] || { echo "HTTP authentication could not be verified. Shutting down."; exit 1; }
code="$(curl --noproxy '*' -s --max-time 5 -u "desktop:$webpass" -o /dev/null -w '%{http_code}' "http://127.0.0.1:$FW_WEB_PORT/vnc.html")"
[[ "$code" == 200 ]] || { echo "Authenticated desktop page failed. Shutting down."; exit 1; }
# Resolve the installed package's desktop entry, and launch in a separate
# persistent user profile with a minimal environment. No shell evaluation.
python3 - <<'PY' >"$work/launcher.log" 2>&1 &
import os, pathlib, subprocess, shlex
files=subprocess.check_output(["dpkg","-L","epic-games-launcher"],text=True).splitlines()
cmd=None
for f in files:
    if "/applications/" in f and f.endswith(".desktop"):
        try:
            block=pathlib.Path(f).read_text().split("[Desktop Entry]",1)[1].split("\n[",1)[0]
            line=next(x for x in block.splitlines() if x.startswith("Exec="))
            a=[x for x in shlex.split(line[5:]) if x not in ("%u","%U","%f","%F","%i","%c","%k")]
            if a and not any("%" in x for x in a):
                cmd=a; break
        except (OSError,ValueError,StopIteration,IndexError): pass
if not cmd: raise SystemExit("Launcher executable not located")
home=pathlib.Path.home()/".local/share/fortnite-launcher-profile"
home.mkdir(mode=0o700,parents=True,exist_ok=True)
env={k:os.environ[k] for k in ("PATH","DISPLAY","XAUTHORITY","DBUS_SESSION_BUS_ADDRESS","XDG_RUNTIME_DIR","LANG","LC_ALL","USER","LOGNAME","TZ") if k in os.environ}
env.update(HOME=str(home),LIBGL_ALWAYS_SOFTWARE="1")
for key, name in (("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache"),("XDG_DATA_HOME","data"),("XDG_STATE_HOME","state")):
    p=home/name
    p.mkdir(mode=0o700,exist_ok=True)
    env[key]=str(p)
os.execvpe(cmd[0],cmd,env)
PY
lpid=$!
sleep 2
kill -0 "$lpid" 2>/dev/null || echo "Launcher process exited early; window may not be available."
echo ""
echo "LOCAL DESKTOP READY: port $FW_WEB_PORT, path /vnc.html"
echo "Browser username: desktop"
echo "Browser password: $webpass"
echo "VNC password: $vncpass"
echo "Keep these passwords private. Do not screenshot or post them."
echo "Use only Lightning's authenticated HTTPS Studio preview or an SSH tunnel."
echo "Never expose VNC port $FW_VNC_PORT or enable public sharing. Stop if private access is unavailable."
echo "Session closes automatically in 20 minutes, or press Ctrl+C."
echo "Do not install UEFN or games yet; first check the library."
deadline=$((SECONDS+1200))
while (( SECONDS < deadline )); do
  kill -0 "$vpid" 2>/dev/null && kill -0 "$wpid" 2>/dev/null || { echo "Desktop server stopped."; exit 1; }
  sleep 2
done
echo "Temporary session finished."
