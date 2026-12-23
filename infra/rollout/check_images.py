"""Check live OpenBranch image IDs and the bytes needed for offline recovery."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

from registry_coverage import DIGEST, SERVICES, running

BASE = Path(__file__).resolve().parents[2]


def verify_layers(path, image):
    members = {}
    manifest = None
    with tarfile.open(path, "r|gz") as archive:
        for entry in archive:
            if not entry.name.startswith("blobs/sha256/") or entry.isdir():
                continue
            digest = "sha256:" + entry.name.removeprefix("blobs/sha256/")
            if not DIGEST.fullmatch(digest) or digest in members or not entry.isfile():
                raise ValueError("Invalid OCI blob entry")
            with archive.extractfile(entry) as stream:
                if digest == image:
                    if entry.size > 8388608:
                        raise ValueError("Oversized manifest")
                    raw = stream.read()
                    actual = hashlib.sha256(raw)
                    manifest = json.loads(raw)
                else:
                    actual = hashlib.file_digest(stream, "sha256")
            if digest != "sha256:" + actual.hexdigest():
                raise ValueError("OCI blob checksum mismatch")
            members[digest] = entry.size
    if not manifest or manifest.get("schemaVersion") != 2 or not manifest.get("layers"):
        raise ValueError("Missing image manifest or layers")
    for ref in [manifest["config"], *manifest["layers"]]:
        if ref["digest"] not in members or members[ref["digest"]] != ref["size"]:
            raise ValueError("Missing OCI blob or size mismatch")
    return len(manifest["layers"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("images", type=Path)
    args = parser.parse_args()
    link = BASE / "backups/current"
    point = link.resolve(strict=True)
    if point.parent != link.parent or not re.fullmatch(
        r"openbranch-prod-\d+T\d+Z", point.name
    ):
        raise SystemExit("Unexpected recovery point")
    before = running()
    subprocess.run(
        [
            sys.executable,
            BASE / "infra/ansible/playbooks/files/verify-openbranch.py",
            point,
            "--images",
            args.images,
            "--check-age",
            "--check-ingress",
        ],
        check=True,
    )
    captured = dict(
        line.split(maxsplit=2)[:2]
        for line in (point / "images.tsv").read_text().splitlines()
    )
    for service in SERVICES:
        image = captured[f"openbranch-prod-{service}-1"]
        if before[service] != image:
            raise SystemExit(f"{service} has changed since backup")
        count = verify_layers(args.images / f"openbranch-{service}-image.tar.gz", image)
        print(f"{service} matches the backup. Config and {count} layers verified.")
    if running() != before or link.resolve(strict=True) != point:
        raise SystemExit("Production or backup changed during verification")
    print("All three images match", point.name)


if __name__ == "__main__":
    main()
