#!/usr/bin/env bash
# Install only Epic's official Linux launcher on a free CPU Studio.
# Does not install Fortnite/UEFN, start GPU machines, or read credentials.
set -euo pipefail
if [[ "${1:-}" != "--install" ]]; then
  echo "Use --install after checking free storage quota and CPU mode."; exit 2
fi
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
  echo "Switch to free CPU before proceeding."; exit 1
fi
if [[ "$(dpkg --print-architecture)" != amd64 ]]; then
  echo "This installer requires amd64 Ubuntu."; exit 1
fi
if [[ $EUID -eq 0 ]]; then elevate=(); else elevate=(sudo -n); fi
"${elevate[@]}" true || { echo "Package install permission unavailable."; exit 1; }
work="$(mktemp -d /tmp/epic-launcher.XXXXXX)"
chmod 755 "$work"
stage=download
report() {
  rc=$?
  trap - EXIT
  rm -rf -- "$work"
  outcome=failed_or_cancelled
  if [[ $rc -eq 0 && "$stage" == complete ]]; then outcome=package_installed; fi
  if command -v gh >/dev/null 2>&1; then
    msg="$(printf 'Epic Linux launcher preparation — %s UTC\n\n- Result: %s\n- Last stage: %s\n- UEFN startup: NOT TESTED\n\nNo raw logs, credentials, machine switches or Fortnite downloads.' "$(date -u +%Y-%m-%dT%H:%M:%S)" "$outcome" "$stage")"
    if timeout 20s gh api --hostname github.com --method POST repos/jalevras1/fortnite-world/issues/1/comments -f "body=$msg" --jq '.id' >/dev/null 2>&1; then
      echo "Sanitized result posted to GitHub issue #1."
    else
      echo "Could not post sanitized status report."
    fi
  fi
  exit "$rc"
}
trap report EXIT
url="https://launcher-public-service-prod06.ol.epicgames.com/launcher/api/installer/download/EpicGamesLauncher-x86_64.deb"
curl --fail --show-error --silent --location --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 240 --max-filesize 300000000 "$url" -o "$work/epic.deb"
stage=package_check
pkg="$(dpkg-deb --field "$work/epic.deb" Package)"
arch="$(dpkg-deb --field "$work/epic.deb" Architecture)"
[[ "$pkg" =~ ^[a-z0-9.+-]+$ && "$arch" == amd64 ]] || { echo "Unexpected package metadata."; exit 1; }
dpkg-deb --field "$work/epic.deb" Package Version Architecture Installed-Size
stage=dependency_preview
"${elevate[@]}" apt-get -s --no-remove --no-install-recommends install "$work/epic.deb"
stage=install
echo "Check the download/install size below against your remaining free storage quota."
echo "Approve apt only if it fits; otherwise enter n. Do not add paid storage."
"${elevate[@]}" apt-get --no-remove --no-install-recommends install "$work/epic.deb"
stage=verify
[[ "$(dpkg-query -W -f='${Status}' "$pkg")" == "install ok installed" ]]
stage=complete
echo "Official launcher package installed. Graphical startup and UEFN still need testing."
