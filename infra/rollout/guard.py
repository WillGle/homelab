"""Reject unsafe guest plans and incomplete health observations."""

import argparse
import json
import time
from pathlib import Path

GUESTS = {"bao": 120, "identity": 121, "glance": 122, "loki": 123}
NODES = ("pve-mini", "pve-hp-ryzen", "pve-lenovo-m920q")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def plan(doc, target, public_key):
    require(not doc.get("errored") and doc.get("complete", True), "Incomplete plan")
    changes = []
    for item in doc["resource_changes"]:
        if item["change"]["actions"] == ["no-op"]:
            continue
        require(item["change"]["actions"] == ["create"], "Only creates are allowed")
        changes.append(item)
    require(len(changes) == 1, "One guest per rollout")
    item = changes[0]
    spec = item["change"]["after"]
    require(
        item["address"]
        == f'proxmox_virtual_environment_container.platform["{target}"]',
        "Unexpected resource",
    )
    require(
        spec["node_name"] == "pve-hp-ryzen"
        and spec["vm_id"] == GUESTS[target]
        and spec["unprivileged"] is True,
        "Unexpected guest or host",
    )
    require(
        public_key.startswith("ssh-ed25519 ")
        and len(public_key.splitlines()) == 1
        and spec["started"] is True
        and spec["start_on_boot"] is True
        and spec["operating_system"]
        == [
            {
                "template_file_id": "local:vztmpl/debian-12-standard_12.12-1_amd64.tar.zst",
                "type": "debian",
            }
        ]
        and spec["initialization"]
        == [
            {
                "hostname": f"kepler-{target}",
                "dns": [],
                "ip_config": [
                    {"ipv4": [{"address": "dhcp", "gateway": None}], "ipv6": []}
                ],
                "user_account": [{"keys": [public_key], "password": None}],
            }
        ],
        "Unexpected template, boot settings, network or SSH access",
    )
    cores, ram, disk = {
        "bao": (1, 1024, 8),
        "identity": (1, 1024, 8),
        "glance": (1, 512, 8),
        "loki": (2, 2048, 32),
    }[target]
    require(
        len(spec["cpu"]) == 1
        and spec["cpu"][0]["cores"] == cores
        and spec["memory"] == [{"dedicated": ram, "swap": 0}]
        and spec["disk"] == [{"datastore_id": "local-lvm", "size": disk}],
        "Unexpected resource limits",
    )
    interfaces = spec["network_interface"]
    require(
        len(interfaces) == 1
        and interfaces[0]["bridge"] == "vmbr0"
        and interfaces[0]["name"] == "eth0"
        and interfaces[0]["vlan_id"] == 0
        and interfaces[0]["enabled"] is True,
        "Unexpected guest network",
    )
    require(
        spec["mount_point"] == []
        and spec["device_passthrough"] == []
        and spec["features"]
        == [{"fuse": False, "keyctl": True, "mount": None, "nesting": True}],
        "Unexpected guest access to host resources",
    )
    require(not doc.get("resource_drift"), "Resolve state drift first")


def read_samples(path):
    # A systemd handoff wrote its stderr notice to the append-only journal.
    return [
        json.loads(line)
        for line in path.read_text().splitlines()
        if line != "Waiting for the current collector to exit"
    ]


def progress(rows, now, since):
    """Report continuous coverage without approving a change."""
    require(rows and 0 <= now - rows[-1]["timestamp"] <= 65, "Stale or absent probes")
    previous = start = None
    for row in rows:
        stamp = row["timestamp"]
        if previous is not None:
            require(stamp > previous, "Unordered probes")
            if stamp - previous > 40:
                start = None
        previous = stamp
        if not all(row[n]["good"] is True for n in NODES):
            start = None
        elif stamp >= since and start is None:
            start = stamp
    require(start is not None, "No healthy sample after change")
    return {
        "continuous_since": start,
        "observed_seconds": previous - start,
        "earliest_24h": start + 86400,
    }


def window(rows, seconds, now, since=None):
    require(rows and 0 <= now - rows[-1]["timestamp"] <= 65, "Stale or absent probes")
    start = rows[-1]["timestamp"] - seconds
    if since is not None:
        require(start >= since, "Post-change observation still in progress")
        start = since
    first = max((i for i, r in enumerate(rows) if r["timestamp"] <= start), default=0)
    rows = rows[first:]
    require(rows[0]["timestamp"] <= start, "Observation still in progress")
    for a, b in zip(rows, rows[1:]):
        require(0 < b["timestamp"] - a["timestamp"] <= 40, "Missing probe")
    for row in rows:
        require(all(row[n]["good"] for n in NODES), "Failed probe")
    return {
        n: {"samples": len(rows), "max_latency_s": max(r[n]["seconds"] for r in rows)}
        for n in (NODES[0], NODES[2])
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--progress", action="store_true")
    mode.add_argument("--target", choices=GUESTS)
    mode.add_argument("--minutes", type=int, choices=[15, 30, 1440])
    parser.add_argument(
        "--since", type=int, help="Change completion time in Unix seconds"
    )
    args = parser.parse_args()
    if (args.progress or args.minutes in (30, 1440)) and args.since is None:
        parser.error("Post-change checks require --since")
    if args.progress:
        print(progress(read_samples(args.path), time.time(), args.since))
    elif args.target:
        plan(
            json.loads(args.path.read_text()),
            args.target,
            (Path.home() / ".ssh/id_ed25519.pub").read_text().strip(),
        )
        print("One expected create. No updates or removals.")
    else:
        print(
            window(
                read_samples(args.path),
                args.minutes * 60,
                time.time(),
                args.since,
            )
        )
