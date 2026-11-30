"""Reject infrastructure actions from a full copied-state reconciliation plan."""

import argparse
import json
from pathlib import Path


def check(plan, expected_imports):
    if plan.get("errored") or plan.get("complete") is not True:
        raise ValueError("Expected a complete, non-errored JSON plan.")
    imports = {}
    addresses = set()
    for item in plan["resource_changes"]:
        if item["mode"] != "managed":
            continue
        address, change = item["address"], item["change"]
        if address in addresses:
            raise ValueError(f"Duplicate or deposed resource: {address}")
        addresses.add(address)
        if change["actions"] != ["no-op"]:
            raise ValueError(f"Unexpected action at {address}: {change['actions']}")
        if item.get("previous_address") or item.get("deposed"):
            raise ValueError(f"Unexpected state move or deposed instance: {address}")
        if "importing" in change:
            imports[address] = change["importing"].get("id")
    if not addresses:
        raise ValueError("Expected at least one managed resource in the reviewed root.")
    if imports != expected_imports:
        raise ValueError("Declarative imports differ from the requested address and ID set.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--import", action="append", default=[], dest="imports", metavar="ADDRESS=ID")
    args = parser.parse_args()
    try:
        imports = dict(value.split("=", 1) for value in args.imports)
        if len(imports) != len(args.imports) or any(not address or not vmid for address, vmid in imports.items()):
            raise ValueError("Supply unique nonempty addresses and import IDs.")
        check(json.loads(args.plan.read_text()), imports)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(2, f"Reconciliation rejected: {exc}\n")
    print(f"Plan check passed with no infrastructure actions and {len(imports)} expected imports.")


if __name__ == "__main__":
    main()
