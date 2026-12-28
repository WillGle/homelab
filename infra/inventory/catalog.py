"""Build the inventory and compare private Proxmox logs with the reviewed snapshot."""
import argparse
import json
import re
from datetime import date
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parent
OUT = BASE.parents[1] / "docs/src/inventory"


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        if len(result) != len(node.value):
            raise ValueError(f"Duplicate key near {node.start_mark}")
        return result


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load():
    data = yaml.load((BASE / "catalog.yml").read_text(), Loader=UniqueLoader)
    groups = yaml.safe_load((BASE / "hosts.yml").read_text())["all"]["children"]
    hosts = {}
    for site in ("vn", "ca"):
        hosts.update(groups[f"site_{site}"]["children"][f"{site}_hypervisors"]["hosts"])
    return data, hosts


def validate(data, hosts):
    date.fromisoformat(data["as_of"])
    nodes, disks, guests, services = (data[k] for k in ("nodes", "disks", "guests", "services"))
    require(nodes.keys() == hosts.keys(), "Node list differs from hosts.yml")
    require(not nodes.keys() & guests.keys(), "Ambiguous service target")
    schema = {
        "nodes": "model cpu threads ram usable bridge",
        "disks": "node model gib role",
        "guests": "disk id type state cores ram root network",
        "services": "target access",
    }
    require(set(data) == set(schema) | {"as_of"}, "Unexpected catalog section")
    for section, fields in schema.items():
        required = set(fields.split())
        optional = {"guests": {"mounts", "app_environment"}, "services": {"needs"}}.get(section, set())
        for key, row in data[section].items():
            require(re.fullmatch("[a-z0-9-]+", key), key)
            require(required <= row.keys() <= required | optional, key)
            for field in required:
                value = row[field]
                if field in ("id", "threads", "cores"):
                    valid = type(value) is int and value > 0
                elif field in ("ram", "usable", "root", "gib"):
                    valid = type(value) in (float, int) and value > 0
                else:
                    valid = isinstance(value, str) and value.strip()
                require(valid, f"{key}.{field}")
    for key, disk in disks.items():
        require(disk["node"] in nodes, key)
    seen = set()
    for key, g in guests.items():
        disk = disks[g["disk"]]
        identity = disk["node"], g["id"]
        require(identity not in seen and disk["role"] in ("local-lvm", "mini-sata"), key)
        seen.add(identity)
        if "app_environment" in g:
            require(g["app_environment"] in ("staging", "production"), f"{key}.app_environment")
        require(g["state"] in ("running", "stopped") and g["type"] in ("lxc", "qemu"), key)
        require(g["network"] in ("static", "dhcp", "isolated", "unknown"), key)
        for path, size in g.get("mounts", {}).items():
            require(path.startswith("/") and type(size) in (float, int) and size > 0, key)
    for key, service in services.items():
        require(service["target"] in guests.keys() | nodes.keys(), key)
        needs = service.get("needs", [])
        require(isinstance(needs, list) and set(needs) <= services.keys() - {key}, key)


def table(header, rows):
    return "\n".join(["| " + header + " |", "|" + " --- |" * (header.count("|") + 1)] +
                     ["| " + " | ".join(map(str, row)) + " |" for row in rows]) + "\n"


def pages(data, hosts):
    nodes, disks, guests, services = (data[k] for k in ("nodes", "disks", "guests", "services"))
    capacity, assets, compute, routes, catalog = [], [], [], [], []
    for node, n in nodes.items():
        local = [g for g in guests.values() if disks[g["disk"]]["node"] == node]
        cpu = sum(g["cores"] for g in local)
        ram = sum(g["ram"] for g in local)
        active = sum(g["ram"] for g in local if g["state"] == "running")
        storage = sum(g["root"] + sum(g.get("mounts", {}).values()) for g in local)
        capacity.append((node, hosts[node]["hardware_failure_domain"], n["model"], n["cpu"],
                         n["ram"], f'{cpu} / {n["threads"]}', f'{ram} / {n["usable"]}', active, storage))
        routes.append((node, n["bridge"], hosts[node]["node_network_method"], hosts[node]["node_network_family"]))
    for key, d in disks.items():
        targets = [k for k, g in guests.items() if g["disk"] == key]
        users = [s for s, v in services.items() if v["target"] in targets]
        assets.append((key, d["node"], d["model"], d["gib"], d["role"], ", ".join(users) or "—"))
    for key, g in guests.items():
        d = disks[g["disk"]]
        mounts = ", ".join(f"{p} {s}" for p, s in g.get("mounts", {}).items())
        compute.append((key, d["node"], g["type"], g["id"], g["state"], g["cores"], g["ram"],
                        g["root"], mounts or "—", g["disk"], g["network"]))
    for name, s in services.items():
        target = s["target"]
        g = guests.get(target)
        if g:
            d = disks[g["disk"]]
            placement = f'{d["node"]} / {target} ({g["id"]})'
            limits = f'{g["cores"]} / {g["ram"]} / {g["root"]}'
            pool = d["role"] + " / " + g["disk"]
        else:
            placement, limits, pool = target, "Host", "See host"
        catalog.append((name, placement, limits, pool, s["access"], ", ".join(s.get("needs", [])) or "—"))
    header = f'\nBaseline from {data["as_of"]}. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.\n\n'
    return {
        "services": "# Service catalog\n" + header +
        "Services on the same guest share its limits. Ports describe listeners. Check firewall rules before assuming access. A dash means no recorded dependency.\n\n" +
        table("Service | Host and guest | vCPU / RAM / root (GiB) | Pool / disk | Access | Depends on", catalog) +
        "\nSee [guest volumes](compute.md), [network paths](network.md) and [backup coverage](../concepts/backup-and-dr.md).\n",
        "hardware": "# Hardware and capacity\n" + header +
        "Totals include stopped guests. Running RAM adds the limits of running guests. Disk totals count virtual sizes. Check actual use before placing a guest.\n\n" +
        table("Host | Site | Model | CPU | Installed GB | vCPU / threads | RAM assigned / usable GiB | Running RAM GiB | Guest disks GiB", capacity) +
        "\nSee [components and the on-demand GPU machine](../reference/hardware.md) and [disk assignments](storage.md).\n",
        "storage": "# Disk assignments\n" + header +
        "The last column lists services with guest volumes on each disk. A host boot disk failure can also stop every guest on that host.\n\n" +
        table("Disk ID | Host last seen | Model | Raw GiB | Pool or status | Direct guest services", assets) +
        "\nSee [volume sizes](compute.md) and [disk health and backup storage](../reference/storage.md).\n",
        "compute": "# Guest allocations\n" + header +
        "Sizes are in GiB. Mini keeps a stopped rollback copy of CT 106. Ryzen runs staging.\n\n" +
        table("Guest key | Host | Type | ID | State | vCPU | RAM | Root | Extra mounts | Disk | IPv4 mode", compute) +
        "\nSee [services](services.md), [disks](storage.md) and [ownership and placement history](../reference/workloads.md).\n",
        "network": "# Network access\n" + header +
        "Host settings come from the Ansible inventory. Each bridge uses nic0. Keep addresses and credentials in private connection files.\n\n" +
        table("Host | Bridge | Address method | Family", routes) +
        "\nSee [guest address modes](compute.md), [service ports](services.md) and [listeners and routes](../reference/network.md).\n",
    }


def section(log, name):
    match = re.search(r"^=== " + re.escape(name) + r" ===\n(.*?)^=== exit (\d+) ===", log, re.M | re.S)
    require(match and match[2] == "0", f"Missing or failed section: {name}")
    return match[1].strip()


def drift(data, node, log):
    require(section(log, "identity").split(".")[0] == node, "Wrong host")
    expected = {(g["type"], g["id"]): g for g in data["guests"].values()
                if data["disks"][g["disk"]]["node"] == node}
    actual = {(r["type"], int(r["vmid"])): r for r in json.loads(section(log, "guests"))
              if r["node"] == node}
    for kind, number in sorted(expected.keys() | actual.keys()):
        key = kind, number
        label = f"{node} {kind} {number}"
        if key not in expected or key not in actual:
            yield label + (" missing" if key in expected else " unexpected")
            continue
        g = expected[key]
        cfg = json.loads(section(log, f"{kind} {number} config"))
        checks = {
            "state": actual[key]["status"] == g["state"],
            "cores": int(cfg.get("cores", 0)) * int(cfg.get("sockets", 1)) == g["cores"],
            "ram": int(cfg["memory"]) == g["ram"] * 1024,
            "root": int(actual[key]["maxdisk"]) == g["root"] * 2**30,
        }
        pool = data["disks"][g["disk"]]["role"]
        volumes = [v for k, v in cfg.items() if re.fullmatch("rootfs|(?:scsi|virtio|sata|ide|mp)[0-9]+", k)
                   and "media=cdrom" not in v]
        checks["pool"] = bool(volumes) and all(v.startswith(pool + ":") for v in volumes)
        if kind == "lxc":
            # Proxmox reports filesystem capacity for a running LXC and
            # provisioned bytes for a stopped LXC. Compare the configured disk.
            size = re.search(r"(?:^|,)size=([0-9.]+)([KMGT])(?:,|$)", cfg["rootfs"])
            require(size is not None, f"Missing root size for {label}")
            checks["root"] = float(size[1]) * 1024 ** ("KMGT".index(size[2]) - 2) == g["root"]
            mounts = {}
            for k, v in cfg.items():
                if re.fullmatch("mp[0-9]+", k):
                    options = dict(item.split("=", 1) for item in v.split(",") if "=" in item)
                    mounts[options["mp"]] = options.get("size")
            checks["mounts"] = mounts == {p: f"{s}G" for p, s in g.get("mounts", {}).items()}
            nets = [v for k, v in cfg.items() if re.fullmatch("net[0-9]+", k)]
            mode = g["network"]
            if mode != "unknown":
                addresses = re.findall(r"(?:^|,)ip=([^,]+)", cfg.get("net0", ""))
                checks["network"] = not nets if mode == "isolated" else (
                    len(nets) == 1 and len(addresses) == 1 and
                    (addresses[0] == "dhcp" if mode == "dhcp" else "/" in addresses[0]) and
                    "bridge=" + data["nodes"][node]["bridge"] in nets[0].split(","))
        for field, matches in checks.items():
            if not matches:
                yield f"{label} {field} differs"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["check", "build", "drift"])
    parser.add_argument("logs", nargs="?", type=Path)
    args = parser.parse_args()
    data, hosts = load()
    validate(data, hosts)
    if args.action == "drift":
        if not args.logs:
            parser.error("Provide the private discovery directory")
        files = sorted(args.logs.glob("*.log"))
        require(files, "No discovery logs")
        differences = []
        for path in files:
            require(path.stem in hosts, "Unknown host log")
            log = path.read_text()
            print(path.stem, section(log, "time"))
            differences.extend(drift(data, path.stem, log))
        if differences:
            raise SystemExit("\n".join(differences))
        print("Checked guest fields match for the hosts listed above.")
        return
    for slug, content in pages(data, hosts).items():
        path = OUT / f"{slug}.md"
        if args.action == "build":
            path.write_text(content)
        elif not path.exists() or path.read_text() != content:
            raise SystemExit(f"Stale page {path.name}. Run just inventory-build.")


if __name__ == "__main__":
    main()
