"""Restore a Draw backup into a new private directory without overwriting files."""

import argparse
import gzip
import json
import os
from pathlib import Path
import re
import tarfile

NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,119}\.excalidraw")
LIMIT = 10**9
MAX_FILE = 32_000_000


def restore(archive, destination):
    if archive.is_symlink() or not archive.is_file():
        raise ValueError("Expected a regular backup file")
    created = []
    total = 0
    destination.mkdir(mode=0o700)
    try:
        with gzip.open(archive, "rb") as compressed:
            with tarfile.open(fileobj=compressed, mode="r|") as bundle:
                for entry in bundle:
                    if entry.isdir() and entry.name == ".":
                        continue
                    name = entry.name.removeprefix("./")
                    if not entry.isfile() or not NAME.fullmatch(name):
                        raise ValueError("Unexpected backup member")
                    total += entry.size
                    if not 0 < entry.size <= MAX_FILE or total > LIMIT:
                        raise ValueError("Drawing exceeds storage limits")
                    with bundle.extractfile(entry) as stream:
                        body = stream.read()
                    scene = json.loads(body)
                    if (
                        not isinstance(scene, dict)
                        or scene.get("type") != "excalidraw"
                        or not isinstance(scene.get("elements"), list)
                    ):
                        raise ValueError("Invalid drawing")
                    target = destination / name
                    with target.open("xb") as output:
                        created.append(target)
                        os.fchmod(output.fileno(), 0o600)
                        output.write(body)
            # Read through the gzip trailer even if tar finished at an end marker.
            while compressed.read(65536):
                pass
    except BaseException:
        for target in created:
            target.unlink(missing_ok=True)
        destination.rmdir()
        raise
    return len(created), total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        count, size = restore(args.archive, args.destination)
    except (OSError, EOFError, tarfile.TarError, ValueError, RecursionError):
        raise SystemExit(
            "Restore failed. Check the archive and use a new directory."
        ) from None
    print(f"Restored {count} drawings, {size} bytes.")
