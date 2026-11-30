#!/usr/bin/env python3
"""Validate a private target profile and prepare a gated native installer bundle."""

import argparse
import base64
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import tempfile
import tomllib
import uuid


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ISO_VERSION = "9.2-1"
ISO_SHA256 = "4e88fe416df9b527624a175f24c9aa07c714d3332afb1ee3dbf3879573ef2c6c"
ASSISTANT_VERSION = "9.2.9"
ASSISTANT = "proxmox-auto-install-assistant"
FIELDS = {
    "target": {"site", "node", "hardware_id", "disk_key", "disk_id", "disk_bus", "nic_mac"},
    "network": {"fqdn", "cidr", "gateway", "dns"},
    "locale": {"country", "keyboard", "timezone", "mailto"},
}


class ProvisioningError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ProvisioningError(message)


def group_hosts(inventory, group):
    values = inventory.get(group, {})
    return set(values.get("hosts", ())).union(
        *(group_hosts(inventory, child) for child in values.get("children", ()))
    )


def hardware_id(value):
    identifier = uuid.UUID(value)
    require(str(identifier) == value and identifier.int not in (0, (1 << 128) - 1),
            "A real, lowercase DMI product UUID is required.")
    return identifier


def validate(profile, inventory, peers):
    require(set(profile) == set(FIELDS), "Unexpected or missing profile sections.")
    for section, fields in FIELDS.items():
        require(isinstance(profile[section], dict) and set(profile[section]) == fields
                and all(isinstance(v, str) and v for v in profile[section].values()),
                f"Unexpected or missing {section} fields.")
    target, network, locale = (profile[key] for key in FIELDS)
    site, node = target["site"], target["node"]
    require(site in ("vn", "ca") and re.fullmatch(r"[a-z][a-z0-9-]{0,61}[a-z0-9]", node),
            "Expected one canonical site and node name.")
    require(node not in inventory and node in group_hosts(inventory, "plank_provisioning")
            and node in group_hosts(inventory, f"site_{site}")
            and node not in group_hosts(inventory, "proxmox"), "Target is outside the candidate scope.")
    host = inventory["_meta"]["hostvars"][node]
    require(host.get("hardware_lifecycle") == "candidate"
            and host.get("hardware_failure_domain") == site
            and host.get("hardware_role") in ({"production", "local-recovery"} if site == "vn"
                                               else {"observability-dr"})
            and host.get("hardware_placement") == [], "Target must be an unplaced same-site candidate.")
    uid = hardware_id(target["hardware_id"])
    require(target["disk_key"] in ("ID_WWN", "ID_SERIAL_SHORT")
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{4,127}", target["disk_id"])
            and target["disk_bus"] in ("ata", "sata", "scsi", "sas", "nvme"),
            "Use one literal persistent disk identifier on a supported internal bus.")
    mac = target["nic_mac"]
    require(re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}", mac)
            and mac != "00:00:00:00:00:00" and not int(mac[:2], 16) & 1,
            "A lowercase unicast NIC MAC is required.")
    fqdn = network["fqdn"].split(".")
    require(len(fqdn) >= 2 and fqdn[0] == node
            and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in fqdn),
            "FQDN must start with the canonical node name.")
    require(re.search(r"/[0-9]+$", network["cidr"]), "Management address requires an explicit CIDR prefix.")
    interface = ipaddress.ip_interface(network["cidr"])
    gateway, dns = (ipaddress.ip_address(network[key]) for key in ("gateway", "dns"))
    require(not any(address.is_unspecified or address.is_loopback or address.is_multicast
                    for address in (interface.ip, gateway, dns))
            and interface.version == gateway.version
            and (gateway in interface.network or gateway.version == 6 and gateway.is_link_local)
            and (interface.version == 6 or not {gateway, interface.ip}
                 & {interface.network.network_address, interface.network.broadcast_address})
            and "%" not in "".join(network.values()) and gateway != interface.ip,
            "Invalid management address, gateway or DNS.")
    require(re.fullmatch(r"[a-z]{2}", locale["country"])
            and re.fullmatch(r"[a-z0-9-]+", locale["keyboard"])
            and re.fullmatch(r"[A-Za-z0-9_+/-]+", locale["timezone"])
            and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", locale["mailto"]), "Invalid installer locale.")
    require(isinstance(peers, list), "Expected a reviewed list of existing identities.")
    peer_names, peer_ips, peer_hardware = set(), set(), set()
    for peer in peers:
        require(isinstance(peer, dict) and set(peer) == {"node", "address", "hardware_id"},
                "Each existing identity needs node, address and hardware_id.")
        name = peer["node"].casefold().split(".")[0]
        address, identifier = ipaddress.ip_address(peer["address"]), hardware_id(peer["hardware_id"])
        require(name not in peer_names | {node} and address not in peer_ips | {interface.ip}
                and identifier not in peer_hardware | {uid}, "Duplicate node, address or hardware identity.")
        peer_names.add(name)
        peer_ips.add(address)
        peer_hardware.add(identifier)
    require(group_hosts(inventory, "proxmox") <= peer_names,
            "Existing identity evidence must include every deployed Proxmox node.")


def answer(profile, password_hash, key):
    target, network, locale = (profile[k] for k in FIELDS)
    pairs = (
        ("global", locale | {"fqdn": network["fqdn"], "root-password-hashed": password_hash,
                             "root-ssh-keys": [key], "reboot-on-error": False}),
        ("network", {"source": "from-answer", **{k: network[k] for k in ("cidr", "gateway", "dns")}}),
        ("network.filter", {"ID_NET_NAME_MAC": "enx" + target["nic_mac"].replace(":", "")}),
        ("disk-setup", {"filesystem": "ext4"}),
        ("disk-setup.filter", {target["disk_key"]: target["disk_id"]}),
        ("first-boot", {"source": "from-iso", "ordering": "network-online"}),
    )
    return "\n".join(f"[{section}]\n"
                     + "".join(f"{key} = {json.dumps(value, ensure_ascii=False)}\n"
                               for key, value in values.items()) for section, values in pairs)


def protected(path, mode, directory=False):
    path = path.resolve(strict=True)
    info = path.stat()
    require(ROOT not in (path, *path.parents)
            and not any((parent / ".git").is_file() or (parent / ".git" / "HEAD").is_file()
                    for parent in (path, *path.parents)),
            "Private inputs and outputs must be outside Git checkouts.")
    require((stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == mode,
            f"Expected an operator-owned {'directory' if directory else 'file'} of mode {mode:o}.")
    return path


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def native(*args):
    # Native error output can contain parsed private values.
    result = subprocess.run([ASSISTANT, *args], capture_output=True, text=True, check=False)
    require(result.returncode == 0, f"Native {args[0]} failed. Review its output privately.")
    return (result.stdout or result.stderr).strip()


def write_script(path, source, variables):
    preamble = "".join(f"{key}={shlex.quote(value)}\n" for key, value in variables.items())
    path.write_text("#!/bin/sh\n" + preamble + source.read_text())
    path.chmod(0o700)


def public_key(key):
    require(re.fullmatch(r"ssh-ed25519 [A-Za-z0-9+/=]+", key), "Expected a bare Ed25519 public key.")
    raw_key = base64.b64decode(key.split()[1], validate=True)
    require(len(raw_key) == 51 and raw_key.startswith(b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20"),
            "Invalid Ed25519 public key.")
    return key


def prepare(profile, credentials, iso, parent, render_only):
    auth = tomllib.loads(protected(credentials, 0o600).read_text())
    require(set(auth) == {"root_password_hash", "bootstrap_ssh_key"}, "Invalid credential fields.")
    password_hash = auth["root_password_hash"]
    key = public_key(auth["bootstrap_ssh_key"])
    require(re.fullmatch(r"\$y\$[./A-Za-z0-9]+\$[./A-Za-z0-9]+\$[./A-Za-z0-9]{43}", password_hash),
            "Generate a unique, high-entropy console password with a yescrypt hash.")
    require(native("--version") == f"proxmox-installer-common v{ASSISTANT_VERSION}",
            f"Expected native {ASSISTANT} {ASSISTANT_VERSION}.")
    if not render_only:
        require(iso.is_file() and sha256(iso) == ISO_SHA256,
                f"Source ISO must match the published {ISO_VERSION} SHA-256.")
    parent = protected(parent, 0o700, directory=True)
    target, network = profile["target"], profile["network"]
    with tempfile.TemporaryDirectory(prefix=".plank-", dir=parent) as staging:
        stage = Path(staging)
        answer_file = stage / "answer.toml"
        answer_file.write_text(answer(profile, password_hash, key))
        native("validate-answer", str(answer_file))
        digest = sha256(answer_file)
        label = f"plank-{digest[:24]}"
        hook = stage / "first-boot"
        write_script(hook, HERE / "first-boot.sh", {
            "node": target["node"], "uuid": target["hardware_id"],
            "cidr": network["cidr"], "gateway": network["gateway"], "dns": network["dns"],
        })
        write_script(stage / "arm-target", HERE / "arm-target.sh", {
            "uuid": target["hardware_id"], "disk_key": target["disk_key"], "disk_id": target["disk_id"],
            "disk_bus": target["disk_bus"], "mac": target["nic_mac"], "digest": digest, "label": label,
        })
        if not render_only:
            native("prepare-iso", "--fetch-from", "partition", "--partition-label", label,
                   "--on-first-boot", str(hook), "--tmp", str(stage),
                   "--output", str(stage / "installer.iso"), str(iso.resolve()))
        (stage / "match-devices.pl").write_text((HERE / "match-devices.pl").read_text())
        outputs = ["answer.toml", "first-boot", "arm-target", "match-devices.pl"] + ([] if render_only else ["installer.iso"])
        (stage / "SHA256SUMS").write_text("".join(f"{sha256(stage / name)}  {name}\n" for name in outputs))
        bundle = Path(tempfile.mkdtemp(prefix=f"{target['node']}-", dir=parent))
        for name in (*outputs, "SHA256SUMS"):
            (stage / name).rename(bundle / name)
        print(f"Private bundle prepared at {bundle}")


def manage(profile, host_key_path, private_key_path, reconcile):
    require(host_key_path and private_key_path, "Supply the independently verified host key and dedicated SSH identity.")
    key = public_key(protected(host_key_path, 0o600).read_text().strip())
    identity = protected(private_key_path, 0o600)
    target, network = profile["target"], profile["network"]
    address = str(ipaddress.ip_interface(network["cidr"]).ip)
    with tempfile.TemporaryDirectory(prefix="plank-ssh-") as directory:
        known_hosts = Path(directory) / "known_hosts"
        known_hosts.write_text(f"{address} {key}\n")
        extra = Path(directory) / "vars.json"
        extra.write_text(json.dumps({
            "ansible_host": address, "ansible_user": "root", "ansible_connection": "ssh",
            "ansible_ssh_private_key_file": str(identity), "plank_hardware_uuid": target["hardware_id"],
            "plank_reconcile": reconcile,
        }))
        ssh = ("-F /dev/null -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=10 "
               "-o StrictHostKeyChecking=yes -o GlobalKnownHostsFile=/dev/null "
               "-o UpdateHostKeys=no -o HostKeyAlgorithms=ssh-ed25519 "
               f"-o UserKnownHostsFile={shlex.quote(str(known_hosts))}")
        env = {key: value for key, value in os.environ.items() if not key.startswith("ANSIBLE_SSH_")}
        env.update(ANSIBLE_CONFIG=str(ROOT / "infra/ansible/ansible.cfg"), ANSIBLE_SSH_ARGS=ssh,
                   ANSIBLE_HOST_KEY_CHECKING="True", ANSIBLE_LOCAL_TEMP=directory)
        subprocess.run(["ansible-playbook", "-i", "../inventory/hosts.yml",
                        "--limit", target["node"], "-e", "@" + str(extra),
                        "playbooks/provision-proxmox.yml"], cwd=ROOT / "infra/ansible",
                       env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("existing_identities", type=Path)
    parser.add_argument("--credentials", type=Path)
    parser.add_argument("--output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--iso", type=Path)
    mode.add_argument("--answer-only", action="store_true")
    mode.add_argument("--check-node", action="store_true")
    mode.add_argument("--configure-node", action="store_true")
    parser.add_argument("--host-key", type=Path)
    parser.add_argument("--ssh-identity", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        profile = tomllib.loads(protected(args.profile, 0o600).read_text())
        peers = json.loads(protected(args.existing_identities, 0o600).read_text())
        subprocess_inventory = subprocess.check_output(
            ["ansible-inventory", "-i", "../inventory/hosts.yml", "--list"],
            cwd=ROOT / "infra/ansible", text=True)
        validate(profile, json.loads(subprocess_inventory), peers)
        if args.check_node or args.configure_node:
            require(not (args.credentials or args.output), "Node checks use the SSH key files.")
            manage(profile, args.host_key, args.ssh_identity, args.configure_node)
        elif args.iso or args.answer_only:
            require(args.credentials and args.output, "Generation requires credentials and a private output directory.")
            prepare(profile, args.credentials, args.iso, args.output, args.answer_only)
        else:
            require(not (args.credentials or args.output), "Specify a generation mode to use credentials or output.")
            print("Target profile validated against canonical inventory and supplied identity evidence.")
    except ProvisioningError as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(2) from None
    except (OSError, subprocess.SubprocessError, KeyError, AttributeError, TypeError, ValueError):
        print("Provisioning input or dependency failed.", file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
