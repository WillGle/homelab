"""Collect bounded read-only rollout samples without recording customer data."""

import argparse
import concurrent.futures
import fcntl
import select
import sys
import json
import os
from pathlib import Path
import shlex
import subprocess
import time

BASE = Path(__file__).resolve().parents[2]
PRIVATE = BASE / "plank-private"


def load_hosts():
    return json.loads((PRIVATE / "node-connections.json").read_text())["all"]["hosts"]


PROBE = (BASE / "infra/ansible/playbooks/files/probe-openbranch.py").read_text()
ORIGIN = (
    "set -e; test $(hostname -s) = pve-mini; pct exec 108 -- bash -ec "
    + shlex.quote(r"""
set -o pipefail
curl -fsS --max-time 6 -w "\n%{http_code} %{time_total}\n" http://127.0.0.1:3000/blog | awk '/OpenBranch \/ Blog/{found=1} END{if (!found) exit 1;print}'
docker inspect -f "{{.State.Health.Status}}" openbranch-prod-db-1
docker inspect -f "{{.State.Running}}" openbranch-prod-worker-1
docker exec openbranch-prod-db-1 sh -c 'psql -XAtq -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select count(*) from extraction_jobs where updated_at >= now() - make_interval(mins => 15)"'
""")
    + "\n"
)
STATS = """set -e
awk '/MemAvailable:/{print $2}' /proc/meminfo
df -Pk / | awk 'END{print $4}'
lvs --noheadings --units g --nosuffix -o lv_size,data_percent,metadata_percent --select 'lv_attr=~^t'"""


def remote(name, cmd):
    h = load_hosts()[name]
    result = subprocess.run(
        [
            "ssh",
            "-oBatchMode=yes",
            "-oConnectTimeout=5",
            "-oStrictHostKeyChecking=yes",
            *shlex.split(h.get("ansible_ssh_common_args", "")),
            "root@" + h["ansible_host"],
            cmd,
        ],
        text=True,
        timeout=24,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    if result.returncode:
        raise subprocess.CalledProcessError(
            result.returncode, f"SSH to {name}", result.stdout
        )
    return result.stdout


def sample(name):
    try:
        if name == "pve-lenovo-m920q":
            try:
                return json.loads(remote(name, "python3 -c " + shlex.quote(PROBE)))
            except subprocess.CalledProcessError as error:
                failure = dict(good=False, exit_code=error.returncode)
                if error.returncode == 1 and error.stdout:
                    details = json.loads(error.stdout)
                    if isinstance(details, dict):
                        for field in (
                            "curl_exit",
                            "status",
                            "tls_verified",
                            "expected_response",
                        ):
                            if type(details.get(field)) in (int, bool):
                                failure[field] = details[field]
                return failure
        rows = remote(name, (ORIGIN if name == "pve-mini" else "") + STATS).splitlines()
        result = {}
        if name == "pve-mini":
            code, latency = rows.pop(0).split()
            result.update(
                status=int(code),
                seconds=float(latency),
                db=rows.pop(0),
                worker=rows.pop(0),
                jobs_updated_15m=int(rows.pop(0)),
            )
        result.update(
            ram_kib=int(rows[0]),
            disk_kib=int(rows[1]),
            pools=[list(map(float, row.split())) for row in rows[2:]],
        )
        result["good"] = (
            bool(result["pools"])
            and result["ram_kib"] > 1048576
            and result["disk_kib"] > 10485760
            and all(used < 85 and meta < 80 for size, used, meta in result["pools"])
        )
        if name == "pve-mini":
            result["good"] &= (
                result["status"] == 200
                and result["db"] == "healthy"
                and result["worker"] == "true"
            )
        else:
            result["good"] &= any(
                size * (1 - used / 100) >= 160 for size, used, meta in result["pools"]
            )
        return result
    except (ValueError, IndexError, subprocess.SubprocessError) as exc:
        return dict(good=False, error=type(exc).__name__)


def wait_for_writer(pid, output):
    handle = os.pidfd_open(pid)
    try:
        proc = Path("/proc") / str(pid)
        args = (proc / "cmdline").read_bytes().split(b"\0")
        if not any(
            a in (b"infra/rollout/watch.py", os.fsencode(__file__)) for a in args
        ):
            raise ValueError("Unexpected writer")
        if not os.path.samefile(proc / "fd/1", output):
            raise ValueError("Different output file")
        poller = select.poll()
        poller.register(handle, select.POLLIN)
        print("Waiting for the current collector to exit", file=sys.stderr, flush=True)
        if not any(flags & select.POLLIN for _, flags in poller.poll()):
            raise RuntimeError("Cannot verify collector exit")
    finally:
        os.close(handle)


def resume_delay(last, now):
    if now < last:
        raise ValueError("Clock moved backwards")
    return max(0, last + 30 - now)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--after-pid", type=int)
    args = parser.parse_args()
    os.umask(0o077)
    delay = 0
    if args.after_pid is not None:
        output = PRIVATE / "rollout-p0.jsonl"
        if not os.path.samefile(output, sys.stdout.fileno()):
            raise ValueError("Append to the existing P0 journal")
        if not fcntl.fcntl(sys.stdout, fcntl.F_GETFL) & os.O_APPEND:
            raise ValueError("Append mode required")
        fcntl.flock(sys.stdout, fcntl.LOCK_EX | fcntl.LOCK_NB)
        wait_for_writer(args.after_pid, output)
        last = json.loads(output.read_text().splitlines()[-1])
        delay = resume_delay(last["timestamp"], time.time())
    start = time.monotonic() + delay
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for i in range(int(os.getenv("SAMPLES", "1"))):
            time.sleep(max(0, start + i * 30 - time.monotonic()))
            names = ["pve-mini", "pve-hp-ryzen", "pve-lenovo-m920q"]
            row = dict(timestamp=int(time.time()))
            row.update(zip(names, pool.map(sample, names)))
            print(json.dumps(row), flush=True)
