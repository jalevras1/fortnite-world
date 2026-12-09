#!/usr/bin/env bash
# Small CPU-only Wine GUI smoke test. Installs distro packages, not UEFN.
set -euo pipefail
if command -v nvidia-smi >/dev/null && nvidia-smi -L >/dev/null 2>&1; then
  echo "GPU detected. Switch to the free CPU Studio before installing."; exit 1
fi
if [[ "${1:-}" != "--install" ]]; then
  echo "Run with --install only on the free CPU Studio with sufficient storage allowance."; exit 1
fi
if [[ $(uname -m) != x86_64 ]]; then echo "Unsupported architecture"; exit 1; fi
if [[ $EUID -eq 0 ]]; then elevate=(); else elevate=(sudo -n); fi
"${elevate[@]}" true || { echo "Noninteractive package installation unavailable."; exit 1; }
export DEBIAN_FRONTEND=noninteractive
"${elevate[@]}" apt-get -o Acquire::Retries=0 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 update
# No upgrades or recommended extras; stop if apt proposes removing packages.
"${elevate[@]}" apt-get -s --no-install-recommends --no-remove install wine64 xvfb xauth
"${elevate[@]}" apt-get -y --no-install-recommends --no-remove install wine64 xvfb xauth
winebin="$(command -v wine64 || true)"
if [[ -z "$winebin" && -x /usr/lib/wine/wine64 ]]; then winebin=/usr/lib/wine/wine64; fi
if [[ -z "$winebin" ]]; then echo "Wine executable not located."; exit 1; fi
"$winebin" --version
prefix="$(mktemp -d /tmp/fortnite-wine-test.XXXXXX)"
cleanup() {
  if [[ -x /usr/lib/wine/wineserver64 ]]; then WINEPREFIX="$prefix" /usr/lib/wine/wineserver64 -k >/dev/null 2>&1 || true; fi
  if command -v wineserver >/dev/null; then WINEPREFIX="$prefix" wineserver -k >/dev/null 2>&1 || true; fi
  rm -rf -- "$prefix"
}
trap cleanup EXIT
export WINEPREFIX="$prefix" WINEARCH=win64 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
timeout 120s xvfb-run -a -s "-screen 0 1280x720x24" "$winebin" cmd.exe /c 'echo WINE_CPU_SMOKE_OK'
echo "Wine process and virtual X display smoke test passed. No GPU rendering, Epic login, UEFN startup or editor access verified."
