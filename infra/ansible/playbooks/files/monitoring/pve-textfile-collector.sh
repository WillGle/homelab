#!/usr/bin/env bash
# Collect local Proxmox guest/storage metrics for node_exporter textfile collector.
set -u
python3 - <<'PY'
import json, os, socket, subprocess, tempfile

node = socket.gethostname().split(".")[0]
out_dir = os.environ.get("TEXTFILE_DIR", "/var/lib/prometheus/node-exporter")
backup_file = os.environ.get("BACKUP_POINT_FILE", "/var/lib/plank/latest-backup-point")
lines = []

def esc(v):
    return str(v).replace("\\", "\\\\").replace('"', '\\"')

def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""

# Guest status from cluster resources (local node only).
raw = run(["pvesh", "get", "/cluster/resources", "--output-format", "json"])
try:
    resources = json.loads(raw) if raw else []
except Exception:
    resources = []
for r in resources:
    if r.get("node") != node or r.get("type") not in ("qemu", "lxc"):
        continue
    labels = f'node="{esc(node)}",vmid="{r.get("vmid")}",name="{esc(r.get("name", ""))}",type="{r.get("type")}"'
    lines.append(f'pve_guest_up{{{labels},status="{esc(r.get("status", "unknown"))}"}} '
                 f'{1 if r.get("status") == "running" else 0}')
    if r.get("cpu") is not None:
        lines.append(f"pve_guest_cpu_ratio{{{labels}}} {float(r['cpu'])}")
    if r.get("mem") is not None:
        lines.append(f"pve_guest_mem_used_bytes{{{labels}}} {int(float(r['mem']))}")
    if r.get("maxmem"):
        lines.append(f"pve_guest_mem_total_bytes{{{labels}}} {int(float(r['maxmem']))}")

# Storage capacities from pvesm text output (KiB columns).
for line in run(["pvesm", "status"]).splitlines()[1:]:
    parts = line.split()
    if len(parts) < 6:
        continue
    name, _typ, status = parts[0], parts[1], parts[2]
    try:
        total, used, avail = int(parts[3]) * 1024, int(parts[4]) * 1024, int(parts[5]) * 1024
    except ValueError:
        continue
    labels = f'node="{esc(node)}",storage="{esc(name)}",status="{esc(status)}"'
    lines.append(f"pve_storage_total_bytes{{{labels}}} {total}")
    lines.append(f"pve_storage_used_bytes{{{labels}}} {used}")
    lines.append(f"pve_storage_avail_bytes{{{labels}}} {avail}")

# Verified backup point timestamp, written by the operator backup workflow.
try:
    ts = int(os.stat(backup_file).st_mtime)
    lines.append(f'plank_backup_point_timestamp_seconds{{node="{esc(node)}"}} {ts}')
except Exception:
    pass

os.makedirs(out_dir, exist_ok=True)
fd, tmp = tempfile.mkstemp(prefix=".pve.prom.", dir=out_dir)
with os.fdopen(fd, "w") as fh:
    fh.write("\n".join(lines) + "\n")
os.chmod(tmp, 0o644)
os.replace(tmp, os.path.join(out_dir, "pve.prom"))
PY
