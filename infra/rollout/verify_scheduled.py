"""Verify the timer's exact point on the operator machine and rehearse recovery."""

import argparse
import fcntl
import hashlib
import tarfile
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from watch import BASE, load_hosts, remote

parser = argparse.ArgumentParser()
parser.add_argument("images", type=Path)
parser.add_argument("--after", help="Require a point newer than this directory name")
args = parser.parse_args()
os.umask(0o077)
node = "pve-hp-ryzen"
directory = "/srv/openbranch-backups/production"
h = load_hosts()[node]
folder = BASE / "backups"
if folder.is_symlink() or not folder.is_dir() or folder.stat().st_mode & 0o077:
    raise SystemExit("Require a private backup directory")
lock = os.open(folder, os.O_DIRECTORY)
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
old = os.readlink(folder / "current")
identity = remote(
    node,
    f"""set -eu
cd {directory}
systemctl is-active --quiet kepler-backup.timer
test "$(systemctl show -p Result --value kepler-backup.service)" = success
name=$(readlink current)
journalctl -u kepler-backup.service -n 25 -o cat | grep -Fxq "Published $name"
echo "$name"
test ! -L "$name"
sha256sum "$name/SHA256SUMS" | cut -d' ' -f1
""",
).splitlines()
name, digest = identity
if not re.fullmatch(r"openbranch-prod-\d+T\d+Z", name) or not re.fullmatch(
    "[0-9a-f]{64}", digest
):
    raise SystemExit("Invalid receiver metadata")
if args.after and (old != args.after or name <= args.after):
    raise SystemExit("Expected a new point after the recorded version")
if name < old:
    raise SystemExit("Refusing to move the local pointer backwards")
dest = folder / name
if dest.is_symlink():
    raise SystemExit("Unexpected local symlink")
verify = BASE / "infra/ansible/playbooks/files/verify-openbranch.py"
with tempfile.TemporaryDirectory(dir=folder) as tmp:
    point = Path(tmp) / "received"
    point.mkdir(mode=0o700)
    cmd = [
        "ssh",
        "-oBatchMode=yes",
        "-oStrictHostKeyChecking=yes",
        *shlex.split(h["ansible_ssh_common_args"]),
        "root@" + h["ansible_host"],
        f"tar -C {directory}/{name} -cf - .",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        remaining = 4096 * 1024**2
        expected = set(
            "database.dump roles.sql originals.tar references.tsv guests.tar runtime.tar ingress.tar images.tsv manifest.txt SHA256SUMS".split()
        )

        with tarfile.open(fileobj=proc.stdout, mode="r|") as bundle:
            for item in bundle:
                if item.isdir() and item.name == ".":
                    continue
                filename = item.name.removeprefix("./")
                if (
                    not item.isfile()
                    or filename not in expected
                    or not 0 <= item.size <= remaining
                ):
                    proc.kill()
                    raise SystemExit("Unexpected archive entry or size")
                expected.remove(filename)
                remaining -= item.size
                bundle.extract(item, point, filter="data")
        if proc.wait() or expected:
            raise SystemExit("Transfer failed")

    if hashlib.sha256((point / "SHA256SUMS").read_bytes()).hexdigest() != digest:
        raise SystemExit("Receiver digest mismatch")
    subprocess.run(
        [
            sys.executable,
            str(verify),
            str(point),
            "--check-age",
            "--check-ingress",
            "--images",
            str(args.images),
        ],
        check=True,
    )
    subprocess.run(
        [
            "bash",
            str(BASE / "tests/reliability/restore-openbranch.sh"),
            str(point),
            str(args.images),
        ],
        check=True,
    )
    if not dest.exists():
        point.rename(dest)
    else:
        if (point / "SHA256SUMS").read_bytes() != (dest / "SHA256SUMS").read_bytes():
            raise SystemExit("Local point conflict")
        subprocess.run(
            [sys.executable, str(verify), str(dest), "--check-age", "--check-ingress"],
            check=True,
        )
    if (
        os.readlink(folder / "current") != old
        or remote(node, f"readlink {directory}/current").strip() != name
    ):
        raise SystemExit("Recovery point changed during verification")
    link = Path(tmp) / "current"
    link.symlink_to(name)
    os.replace(link, folder / "current")
print("Restored and promoted", name)
