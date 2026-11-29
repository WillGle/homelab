"""Check a private OpenBranch bundle without unpacking user files or credentials."""

import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import tarfile


def verify(bundle, check_age):
    files = {
        "database.dump", "roles.sql", "originals.tar", "references.tsv",
        "guests.tar", "runtime.tar", "ingress.tar", "images.tsv", "manifest.txt",
    }
    checksums = {}
    for line in (bundle / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name not in files or name in checksums:
            raise ValueError("Invalid or duplicate bundle checksum entry")
        with (bundle / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Checksum mismatch for {name}")
        checksums[name] = digest
    if set(checksums) != files:
        raise ValueError("Incomplete backup checksum list")
    with (bundle / "database.dump").open("rb") as dump:
        if dump.read(5) != b"PGDMP":
            raise ValueError("Invalid PostgreSQL custom-format dump header")

    originals = {}
    object_key = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\.original"
    with tarfile.open(bundle / "originals.tar", "r:") as archive:
        for member in archive:
            name = member.name.removeprefix("./")
            if not member.isfile() or not re.fullmatch(object_key, name) or name in originals:
                raise ValueError("Invalid or duplicate originals archive member")
            with archive.extractfile(member) as stream:
                originals[name] = hashlib.file_digest(stream, "sha256").hexdigest()

    references = {}
    for line in (bundle / "references.tsv").read_text().splitlines():
        digest, name = line.split("\t")
        if name in references or originals.get(name) != digest:
            raise ValueError("An active database reference is missing or has a checksum mismatch")
        references[name] = digest
    print(f"Backup verified: {len(checksums)} artifacts, {len(references)} active refs, {len(originals)} originals")
    if check_age:
        prefix = "database-dump-start-utc: "
        starts = [line.removeprefix(prefix) for line in (bundle / "manifest.txt").read_text().splitlines()
                  if line.startswith(prefix)]
        if len(starts) != 1:
            raise ValueError("Missing or ambiguous database dump timestamp")
        started = datetime.fromisoformat(starts[0])
        if started.tzinfo is None:
            raise ValueError("Database dump timestamp must include its timezone")
        age = (datetime.now(timezone.utc) - started).total_seconds() / 3600
        if not 0 <= age <= 24:
            raise ValueError(f"Database point age {age:.2f}h outside 0–24h")
        print(f"Database point age: {age:.2f} hours (limit 24 hours)")


def verify_images(bundle, image_dir):
    archives = {
        f"openbranch-prod-{service}-1": f"openbranch-{service}-image.tar.gz"
        for service in ("db", "web", "worker")
    }
    checksums = {}
    for line in (image_dir / "images.SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name not in archives.values() or name in checksums or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("Invalid or duplicate image archive checksum")
        with (image_dir / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Image archive checksum mismatch for {name}")
        checksums[name] = digest
    if set(checksums) != set(archives.values()):
        raise ValueError("Incomplete image archive checksum list")

    matched = set()
    for line in (bundle / "images.tsv").read_text().splitlines():
        service, image, _ = line.split(maxsplit=2)
        if service not in archives or service in matched or not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
            raise ValueError("Invalid or duplicate captured image identity")
        with tarfile.open(image_dir / archives[service], "r:gz") as archive:
            digest = image.removeprefix("sha256:")
            with archive.extractfile(f"blobs/sha256/{digest}") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"Captured image manifest mismatch for {service}")
        matched.add(service)
    if matched != set(archives):
        raise ValueError("Incomplete captured image identities")
    print(f"Image archive checksums and captured manifest identities verified: {len(matched)}")


def verify_ingress(bundle):
    with tarfile.open(bundle / "runtime.tar", "r:") as runtime:
        key = runtime.extractfile("etc/openbranch-origin/id_ed25519.pub").read().decode().split()
        unit = runtime.extractfile("etc/systemd/system/openbranch-origin.service").read()
        if len(key) < 2 or key[0] != "ssh-ed25519":
            raise ValueError("Invalid archived OpenBranch relay public key")
        if b"openbranch-origin@" not in unit or b"127.0.0.1:13080:127.0.0.1:3000" not in unit:
            raise ValueError("Archived OpenBranch origin service does not declare the expected relay")

    with tarfile.open(bundle / "ingress.tar", "r:") as ingress:
        relay_path = "var/lib/openbranch-origin/.ssh/authorized_keys"
        try:
            authorization = ingress.getmember(relay_path)
        except KeyError:
            raise ValueError("Ingress archive lacks the dedicated OpenBranch relay authorization") from None
        if not authorization.isfile() or authorization.mode & 0o077:
            raise ValueError("Archived OpenBranch relay authorization must be a private regular file")
        relay_keys = ingress.extractfile(authorization).read().decode().splitlines()
        matched = [line for line in relay_keys if key[1] in line.split() and not line.lstrip().startswith("#")]
        if len(matched) != 1 or 'permitlisten="127.0.0.1:13080"' not in matched[0]:
            raise ValueError("Archived OpenBranch relay key or its listener restriction does not match")
        if not ingress.getmember("etc/ssh/sshd_config").isfile():
            raise ValueError("Ingress archive lacks the SSH daemon configuration")
        caddyfile = ingress.extractfile("etc/caddy/Caddyfile").read()
        if b"http://openbranch.link {" not in caddyfile or b"reverse_proxy 127.0.0.1:13080" not in caddyfile:
            raise ValueError("Archived Caddy configuration lacks the OpenBranch relay route")
    print("Ingress archive includes the dedicated restricted relay key, SSH and Caddy configuration")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("point", type=Path)
parser.add_argument("--check-age", action="store_true")
parser.add_argument("--images", type=Path)
parser.add_argument("--check-ingress", action="store_true")
args = parser.parse_args()
try:
    verify(args.point, args.check_age)
    if args.check_ingress:
        verify_ingress(args.point)
    if args.images:
        verify_images(args.point, args.images)
except (KeyError, OSError, ValueError, tarfile.TarError) as error:
    raise SystemExit(str(error)) from None
