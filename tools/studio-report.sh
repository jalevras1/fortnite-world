#!/usr/bin/env bash
# Authorized, bounded reporting only. No command queue, remote shell, or GPU provisioning.
set -eu
repo='jalevras1/fortnite-world'
issue=1
mode="${1:-}"
case "$mode" in
  --install|--report) ;;
  *) echo "Use --install once, or --report."; exit 2 ;;
esac
if ! command -v gh >/dev/null; then
  echo "GitHub CLI unavailable. Connect GitHub in Lightning Global settings > Integrations."
  exit 1
fi
# Never print authentication details, raw logs, or environment variables.
if ! timeout 20s gh api "repos/$repo/issues/$issue" --jq '.number' >/dev/null 2>&1; then
  echo "Cannot reach report inbox. Check Lightning GitHub integration."; exit 1
fi
winebin="$(command -v wine64 || true)"
if [[ -z "$winebin" && -x /usr/lib/wine/wine64 ]]; then winebin=/usr/lib/wine/wine64; fi
wine=missing; display=missing; gpu=not_detected; vulkan=not_checked
if [[ -n "$winebin" ]] && timeout 10s "$winebin" --version >/dev/null 2>&1; then wine=available; fi
if command -v xvfb-run >/dev/null; then display=available; fi
if command -v nvidia-smi >/dev/null && timeout 10s nvidia-smi -L >/dev/null 2>&1; then
  gpu=detected
  if command -v vulkaninfo >/dev/null; then
    v="$(timeout 15s vulkaninfo --summary 2>/dev/null || true)"
    if grep -q 'PHYSICAL_DEVICE_TYPE_DISCRETE_GPU' <<<"$v"; then vulkan=discrete_device_reported; else vulkan=not_verified; fi
  fi
fi
report="$(printf 'Automated Studio inventory — %s UTC\n\n- Wine executable: %s\n- Virtual display utility: %s\n- NVIDIA device: %s\n- Vulkan: %s\n- UEFN startup and editor connection: NOT TESTED\n\nInventory only. No raw logs, credentials, installs, or machine switches.' "$(date -u +%Y-%m-%dT%H:%M:%S)" "$wine" "$display" "$gpu" "$vulkan")"
# REST endpoint avoids the extra GraphQL lookups of gh issue comment.
# Keep error text in memory; print only recognized HTTP status, not raw output.
if response="$(timeout 30s gh api --hostname github.com --method POST "repos/$repo/issues/$issue/comments" -f "body=$report" --jq '.id' 2>&1)"; then
  if ! [[ "$response" =~ ^[0-9]+$ ]]; then
    echo "Report request returned an unexpected response. Check issue #1 before retrying."; exit 1
  fi
else
  case "$response" in
    *"HTTP 401"*|*"Bad credentials"*) echo "GitHub authentication missing or expired (401).";;
    *"HTTP 403"*|*"Resource not accessible"*) echo "GitHub denied issue write access (403).";;
    *"HTTP 404"*) echo "GitHub cannot access the issue through the current integration (404).";;
    *) echo "GitHub report request failed; check integration or service availability.";;
  esac
  echo "In Lightning Global settings > Integrations, configure the GitHub App for fortnite-world only."
  exit 1
fi
echo "Sanitized inventory posted to https://github.com/$repo/issues/$issue"
if [[ "$mode" == --install ]]; then
  # Install a local copy, not a script that downloads and executes future changes.
  dest="$HOME/.local/share/fortnite-report/report.sh"
  hook="$HOME/.lightning_studio/on_start.sh"
  mkdir -p "$(dirname "$dest")" "$(dirname "$hook")"
  install -m 700 "$0" "$dest"
  if [[ ! -e "$hook" ]]; then printf '#!/bin/bash\n' >"$hook"; fi
  if ! grep -Fq '# fortnite-inventory-v1' "$hook"; then
    printf '\n# fortnite-inventory-v1\n( bash "$HOME/.local/share/fortnite-report/report.sh" --report ) >/dev/null 2>&1 || true\n' >>"$hook"
  fi
  echo "Reporting installed for future Studio launches. No continuous polling."
  echo "To disable, remove the fortnite-inventory-v1 block from .lightning_studio/on_start.sh."
fi
