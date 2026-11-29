"""Enforce the Terraform resource boundary in ADR-008."""

import json
from pathlib import Path
import subprocess

import hcl2


ROOT = Path(__file__).resolve().parents[2]
EDGE = Path("infra/terraform/stacks/edge")
ALLOWED = {
    "cloudflare_dns_record",
    "cloudflare_zero_trust_tunnel_cloudflared",
    "cloudflare_zero_trust_tunnel_cloudflared_config",
}


def check():
    visible = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
         "--", "*.tf", "*.tf.json"],
        cwd=ROOT,
    )
    errors = []
    count = 0
    for name in sorted(set(visible.decode().split("\0")) - {""}):
        relative = Path(name)
        path = ROOT / relative
        if path.is_symlink():
            errors.append(f"{name} must be a regular Terraform source file")
            continue
        if not path.is_file():
            continue
        in_edge = relative.is_relative_to(EDGE)
        with path.open() as stream:
            if path.suffix == ".json":
                config = json.load(stream)
                resources = [config.get("resource", {})]
            else:
                config = hcl2.load(stream)
                resources = config.get("resource", [])
        if in_edge and any(key in config for key in ("module", "action")):
            errors.append(f"{name} uses modules or actions outside the edge resource allowlist")
        for group in resources:
            for resource_type, instances in group.items():
                if not in_edge and not resource_type.startswith("cloudflare_"):
                    continue
                count += len(instances)
                if not in_edge or resource_type not in ALLOWED:
                    errors.append(f"{name} declares {resource_type} outside the edge allowlist")
                    continue
                if any("provisioner" in body for body in instances.values()):
                    errors.append(f"{name} uses a provisioner on {resource_type}")
    if errors:
        raise SystemExit("Cloudflare Free-only policy failed:\n" + "\n".join(errors))
    print(f"Cloudflare Free-only Terraform boundary validated ({count} Cloudflare resources).")


check()
