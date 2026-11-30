"""Verify a private bootstrap kit's component coverage and recorded digests."""

import json
import os
from pathlib import Path
import re
import sys

from provision import ISO_SHA256, ProvisioningError, protected, require, sha256


COMPONENTS = {
    "source", "proxmox_iso", "assistant", "hardware_profiles", "ansible_collections",
    "terraform_providers_and_locks", "terraform_vn_state", "terraform_ca_state",
    "terraform_edge_state", "recovery_procedures", "openbranch_recovery",
    "gateway_and_edge_recovery", "independent_credential_instructions",
}
ENCRYPTED = {
    "hardware_profiles", "terraform_vn_state", "terraform_ca_state",
    "terraform_edge_state", "openbranch_recovery", "gateway_and_edge_recovery",
}
MISSING_STATE = {"terraform_ca_state", "terraform_edge_state"}


def verify(directory):
    directory = protected(directory, 0o700, directory=True)
    manifest_path = directory / "manifest.json"
    require(not manifest_path.is_symlink(), "The kit manifest must be a regular file.")
    manifest = json.loads(protected(manifest_path, 0o600).read_text())
    require(isinstance(manifest, dict) and set(manifest) == COMPONENTS,
            "Kit manifest is missing a required component or contains an unknown one.")
    artifacts = set()
    for name, entry in manifest.items():
        if name in MISSING_STATE and entry == {"status": "not-created"}:
            continue
        require(isinstance(entry, dict) and set(entry) == {"file", "sha256"},
                f"Invalid manifest entry for {name}.")
        filename, digest = entry["file"], entry["sha256"]
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", filename)
                and filename not in artifacts | {"manifest.json"}
                and re.fullmatch(r"[a-f0-9]{64}", digest), f"Invalid artifact reference for {name}.")
        artifacts.add(filename)
        artifact = directory / filename
        require(not artifact.is_symlink(), f"Symlink rejected for {name}.")
        artifact = protected(artifact, 0o600)
        if name in ENCRYPTED:
            with artifact.open("rb") as stream:
                require(stream.readline(64) == b"age-encryption.org/v1\n",
                        f"Expected a binary age envelope for {name}.")
        require(sha256(artifact) == digest, f"Digest mismatch for {name}.")
        if name == "proxmox_iso":
            require(digest == ISO_SHA256, "Kit ISO differs from the pinned release.")
    require({entry.name for entry in directory.iterdir()} == artifacts | {"manifest.json"},
            "The kit directory contains unmanaged files.")
    absent = sorted(name for name in MISSING_STATE if manifest[name] == {"status": "not-created"})
    print(f"Validated {len(artifacts)} kit artifacts.")
    if absent:
        print("Declared never-created state boundaries: " + ", ".join(absent))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        require(len(sys.argv) == 2, "Supply the protected kit directory.")
        verify(Path(sys.argv[1]))
    except ProvisioningError as exc:
        raise SystemExit(str(exc)) from None
    except (OSError, AttributeError, TypeError, ValueError):
        raise SystemExit("Could not read the protected kit or manifest.") from None
