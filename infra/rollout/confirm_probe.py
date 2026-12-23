"""Confirm new failed probes from two sites without modifying the rollout journal."""

from datetime import datetime, timezone
import json
import os
import shlex
import subprocess
import time

from watch import PRIVATE, PROBE, remote, sample


def confirm():
    canada = sample("pve-lenovo-m920q")
    ipv4 = PROBE.replace('"curl", "-6"', '"curl", "-4"')
    if ipv4 == PROBE:
        raise ValueError("IPv4 probe not configured")
    try:
        ryzen = json.loads(remote("pve-hp-ryzen", "python3 -c " + shlex.quote(ipv4)))
    except subprocess.CalledProcessError as error:
        ryzen = json.loads(error.stdout or "{}")
        ryzen.update(good=False, exit_code=error.returncode)
    except subprocess.TimeoutExpired:
        ryzen = {"good": False, "timeout": True}
    return {"canada_ipv6": canada, "ryzen_ipv4": ryzen}


def follow(journal, deadline):
    with journal.open() as stream:
        stream.seek(0, os.SEEK_END)
        while time.monotonic() < deadline:
            offset = stream.tell()
            line = stream.readline()
            if not line.endswith("\n"):
                stream.seek(offset)
                time.sleep(1)
                continue
            row = json.loads(line)
            if any(
                not row[n]["good"]
                for n in ("pve-mini", "pve-hp-ryzen", "pve-lenovo-m920q")
            ):
                print(
                    json.dumps({"failed_at": row["timestamp"], **confirm()}), flush=True
                )


if __name__ == "__main__":
    print(
        json.dumps({"started": datetime.now(timezone.utc).isoformat(), **confirm()}),
        flush=True,
    )
    follow(PRIVATE / "rollout-p0.jsonl", time.monotonic() + 25 * 3600)
