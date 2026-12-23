"""Match the stopped Ryzen guest's recovery point to the rehearsed local copy."""

import hashlib
import re
import shlex
from pathlib import Path

from watch import BASE, remote


def identity(folder):
    name = str((folder / "current").readlink())
    if not re.fullmatch(r"openbranch-prod-\d+T\d+Z", name):
        raise ValueError("Invalid local recovery point")
    point = folder / name
    manifest = point / "SHA256SUMS"
    if point.is_symlink() or manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Unsafe local manifest")
    return name, hashlib.sha256(manifest.read_bytes()).hexdigest()


def check():
    folder = BASE / "backups"
    name, digest = identity(folder)
    script = Path(__file__).with_name("restore-preflight.sh").read_text()
    output = remote("pve-hp-ryzen", "bash -c " + shlex.quote(script))
    expected = f"Ryzen CT 107 remains stopped. Verified {name} {digest}"
    if output.splitlines()[-1:] != [expected] or identity(folder) != (name, digest):
        raise RuntimeError("Recovery points differ or verification was incomplete")
    print("Recovery manifests match. Ryzen CT 107 is stopped and disconnected.")


if __name__ == "__main__":
    check()
