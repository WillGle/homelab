"""Assert the post-relocation plan for one disposable LXC preserves its identity."""

import argparse
import json
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("plan", type=Path, help="Terraform show -json output from an isolated state")
parser.add_argument("vmid", type=int)
parser.add_argument("node", help="LXC's actual node when the plan ran")
args = parser.parse_args()

if not 9000 <= args.vmid <= 9999:
    parser.error("Use a reserved disposable VMID in the range 9000–9999")

plan = json.loads(args.plan.read_text())
changes = [item for item in plan.get("resource_changes", []) if item["mode"] == "managed"]
if (
    plan.get("errored")
    or plan.get("complete") is False
    or len(changes) != 1
    or changes[0]["type"] != "proxmox_virtual_environment_container"
):
    raise SystemExit("Expected a complete plan for exactly one disposable container")

change = changes[0]["change"]
if change["actions"] != ["no-op"]:
    raise SystemExit(f"Unexpected relocation plan actions: {change['actions']}")
for config in (change["before"], change["after"]):
    if (
        config["vm_id"] != args.vmid
        or str(config["id"]) != str(args.vmid)
        or config["node_name"] != args.node
    ):
        raise SystemExit("Container identity or expected node differs in the plan")

print(f"VMID {args.vmid} preserved on {args.node}, with no planned actions")
