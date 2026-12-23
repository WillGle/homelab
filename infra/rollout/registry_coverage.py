"""Compare running Docker IDs with tagged OCI manifests on the staging registry."""

import hashlib
import json
from pathlib import Path
import re
import shlex
import socket
import subprocess
import sys

DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
SERVICES = ("web", "worker", "db")


def tagged(root):
    manifests, configs = set(), set()
    tags = 0

    def visit(repo, descriptor, depth=0):
        digest = descriptor["digest"]
        if depth > 4 or not DIGEST.fullmatch(digest):
            raise ValueError("Invalid OCI descriptor")
        blob = repo / "blobs" / "sha256" / digest[7:]
        if not blob.resolve().is_relative_to(root) or blob.stat().st_size > 8388608:
            raise ValueError("Unexpected manifest location or size")
        raw = blob.read_bytes()
        if "sha256:" + hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Manifest checksum mismatch")
        doc = json.loads(raw)
        if "manifests" in doc:
            for child in doc["manifests"]:
                visit(repo, child, depth + 1)
        else:
            config = doc["config"]["digest"]
            if not DIGEST.fullmatch(config):
                raise ValueError("Invalid config digest")
            configs.add(config)
        manifests.add(digest)

    for layout in root.rglob("oci-layout"):
        index = layout.parent / "index.json"
        if not index.resolve().is_relative_to(root):
            raise ValueError("Unexpected index location")
        initial = index.read_bytes()
        for descriptor in json.loads(initial)["manifests"]:
            if descriptor.get("annotations", {}).get(
                "org.opencontainers.image.ref.name"
            ):
                tags += 1
                visit(layout.parent, descriptor)
        if index.read_bytes() != initial:
            raise ValueError("Registry changed during the check")
    return tags, manifests, configs


def coverage(ids, root):
    tags, manifests, configs = tagged(root)
    result = {"tags": tags}
    for service in SERVICES:
        image = ids[service]
        if not DIGEST.fullmatch(image):
            raise ValueError("Unexpected Docker image ID")
        result[service] = (
            "manifest"
            if image in manifests
            else "config only" if image in configs else "unmatched"
        )
    return result


def guest(ids):
    if socket.gethostname().split(".")[0] != "platform-stage":
        raise SystemExit("Wrong staging guest")
    root = subprocess.check_output(
        [
            "docker",
            "volume",
            "inspect",
            "--format",
            "{{.Mountpoint}}",
            "platform-services_zot-data",
        ],
        text=True,
        timeout=5,
    ).strip()
    print(json.dumps(coverage(ids, Path(root).resolve(strict=True))))


def running():
    from watch import remote

    cmd = "pct exec 108 -- docker inspect --format '{{.State.Running}} {{.Image}}' "
    cmd += " ".join(f"openbranch-prod-{name}-1" for name in SERVICES)
    lines = remote("pve-mini", cmd).splitlines()
    ids = dict(zip(SERVICES, lines, strict=True))
    if not all(re.fullmatch(r"true sha256:[0-9a-f]{64}", line) for line in lines):
        raise SystemExit("Missing or stopped production service")
    return {name: line.split()[1] for name, line in ids.items()}


def main():
    from watch import remote

    ids = running()
    command = "qm guest exec 110 -- python3 -c " + shlex.quote(
        Path(__file__).read_text()
    )
    response = json.loads(
        remote("pve-hp-ryzen", command + " --guest " + shlex.quote(json.dumps(ids)))
    )
    if response.get("exitcode") != 0 or response.get("out-truncated"):
        raise SystemExit("Incomplete registry check")
    result = json.loads(response["out-data"])
    if ids != running():
        raise SystemExit("Production changed during the check")
    print(json.dumps(result))
    if not all(result[s] == "manifest" for s in SERVICES):
        raise SystemExit("Full manifest coverage unverified")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--guest"]:
        guest(json.loads(sys.argv[2]))
    else:
        main()
