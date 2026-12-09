#!/usr/bin/env bash
# Read-only preflight for Linux GPU/UEFN experiments.
# Never provisions a GPU, downloads software, uses credentials, or writes files.
set -u
printf '\n=== Fortnite editor host preflight ===\n'
printf 'Architecture: '; uname -m
printf 'OS: '; (grep '^PRETTY_NAME=' /etc/os-release 2>/dev/null || uname -s)
python3 - <<'PY'
import os, pathlib, shutil, platform
G = 1024**3
def read(path):
    try: return pathlib.Path(path).read_text().strip()
    except OSError: return ""
cpus = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 0
quota = read("/sys/fs/cgroup/cpu.max").split()
if len(quota) == 2 and quota[0] != "max":
    cpus = min(cpus, int(quota[0])/int(quota[1]))
total = next((int(s.split()[1])*1024 for s in read("/proc/meminfo").splitlines() if s.startswith("MemTotal:")), 0)
for path in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
    value = read(path)
    if value.isdecimal() and 0 < int(value) < total:
        total = int(value)
print(f"Visible effective CPU count: {cpus:g} (4 or more preferred)")
print(f"Visible RAM ceiling: {total/G:.1f} GiB (16 GiB minimum target)")
print(f"CPU/RAM screen: {'PASS' if cpus>=4 and total>=16*G else 'BELOW TARGET'}")
for label,path in (("Home",os.path.expanduser("~")),("Temporary", "/tmp"),("Working directory",os.getcwd())):
    print(f"{label} free disk: {shutil.disk_usage(path).free/G:.1f} GiB (filesystem capacity, NOT free billing quota)")
print("Wine:", "present" if shutil.which("wine") else "not installed")
print("Display server:", "configured" if os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY") else "not configured")
print("NVIDIA driver capabilities:", os.getenv("NVIDIA_DRIVER_CAPABILITIES","not declared"))
PY
printf '\n=== GPU availability ===\n'
if command -v nvidia-smi >/dev/null 2>&1; then
    timeout 12s nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || echo "NVIDIA GPU not usable or query failed."
else
    echo "nvidia-smi not installed; NVIDIA GPU access unverified."
fi
printf '\n=== Vulkan graphics availability ===\n'
if command -v vulkaninfo >/dev/null 2>&1; then
    output=$(timeout 15s vulkaninfo --summary 2>&1)
    status=$?
    if [ "$status" -eq 0 ]; then
        printf '%s\n' "$output" | grep -E 'deviceName|deviceType|apiVersion|driverName' | head -n 35 || true
        echo "Vulkan query succeeded. Software-only devices do not prove hardware acceleration."
    else
        echo "Vulkan graphics query failed (exit $status)."
    fi
else
    echo "vulkaninfo not installed. Hardware-accelerated graphics remains unverified."
fi
printf '\nRESULT: Host inventory only; UEFN startup, editor access, and billing eligibility NOT verified.\n'
echo "No installation, GPU switch, credentials, or paid resources requested by this script."
