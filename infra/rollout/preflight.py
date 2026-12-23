"""Capture a private pre-change point using the existing operator SSH identity."""

import os
from pathlib import Path
import subprocess
import tempfile
from watch import BASE, load_hosts

os.umask(0o077)
source = load_hosts()["pve-mini"]
alias = source["node_ssh_host_key_alias"]
keys = subprocess.check_output(["ssh-keygen", "-F", alias], text=True)
pinned = [line.split()[1:3] for line in keys.splitlines() if not line.startswith("#")]
if not pinned or not any(k[0] == "ssh-ed25519" for k in pinned):
    raise SystemExit("No pinned Mini key")
mount, device = subprocess.check_output(
    ["findmnt", "-n", "-T", str(BASE / "backups"), "-o", "TARGET,SOURCE"], text=True
).split()
if (mount, device) != ("/mnt/vault", "/dev/nvme0n1p2"):
    raise SystemExit("Unexpected backup filesystem")
lib = BASE / "infra/ansible/playbooks/files"
with tempfile.TemporaryDirectory() as tmp:
    known = Path(tmp) / "known_hosts"
    known.write_text("".join("pve-mini " + " ".join(key) + "\n" for key in pinned))
    env = dict(
        os.environ, OPENBRANCH_KNOWN_HOSTS=str(known), OPENBRANCH_CAPTURE_MAX_MIB="4096"
    )
    result = subprocess.run(
        [
            "bash",
            str(lib / "backup-openbranch.sh"),
            source["ansible_host"],
            "22",
            str(BASE / "backups"),
            mount,
            device,
        ],
        env=env,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    point = Path(result.stdout.split("Recovery point: ")[-1].strip())
    subprocess.run(
        [
            "python3",
            str(lib / "verify-openbranch.py"),
            str(point),
            "--check-ingress",
            "--check-age",
        ],
        check=True,
    )
    print(point.name)
