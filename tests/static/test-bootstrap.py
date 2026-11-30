"""Synthetic profiles exercise the provisioning gate without accessing any disks."""

from contextlib import redirect_stdout
import copy
import importlib.util
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("provision", ROOT / "infra/bootstrap/provision.py")
provision = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(provision)

PROFILE = {
    "target": {"site": "vn", "node": "pve-fixture",
               "hardware_id": "4d36e96e-e325-11ce-bfc1-08002be10318",
               "disk_key": "ID_WWN", "disk_id": "0x5000000000000001", "disk_bus": "ata",
               "nic_mac": "02:00:00:00:00:01"},
    "network": {"fqdn": "pve-fixture.example.invalid", "cidr": "192.0.2.10/24",
                "gateway": "192.0.2.1", "dns": "192.0.2.53"},
    "locale": {"country": "vn", "keyboard": "en-us", "timezone": "Asia/Ho_Chi_Minh",
               "mailto": "ops@example.invalid"},
}
INVENTORY = {
    "plank_provisioning": {"hosts": ["pve-fixture"]},
    "site_vn": {"children": ["vn_candidates"]}, "vn_candidates": {"hosts": ["pve-fixture"]},
    "_meta": {"hostvars": {"pve-fixture": {
        "hardware_role": "production", "hardware_lifecycle": "candidate",
        "hardware_failure_domain": "vn", "hardware_placement": [],
    }}},
}
PEERS = [{"node": "pve-other", "address": "192.0.2.11",
          "hardware_id": "4d36e96e-e325-11ce-bfc1-08002be10319"}]


class BootstrapTest(unittest.TestCase):
    def test_render_uses_literal_filters(self):
        provision.validate(PROFILE, INVENTORY, PEERS)
        answer = tomllib.loads(provision.answer(PROFILE, "fixture-hash", "fixture-key"))
        self.assertEqual(answer["disk-setup"]["filter"], {"ID_WWN": PROFILE["target"]["disk_id"]})
        self.assertEqual(answer["network"]["filter"], {"ID_NET_NAME_MAC": "enx020000000001"})
        self.assertEqual(answer["first-boot"]["source"], "from-iso")

    def test_unsafe_profile_fields(self):
        for section, field, value in [
            ("target", "disk_key", "DEVNAME"), ("target", "disk_id", "*"),
            ("target", "disk_bus", "usb"), ("target", "site", "ca"),
            ("target", "hardware_id", "00000000-0000-0000-0000-000000000000"),
            ("network", "gateway", "198.51.100.1"), ("network", "dns", ""),
            ("network", "fqdn", "other.example.invalid"), ("network", "cidr", "192.0.2.10"),
        ]:
            with self.subTest(field=field):
                profile = copy.deepcopy(PROFILE)
                profile[section][field] = value
                with self.assertRaises(ValueError):
                    provision.validate(profile, INVENTORY, PEERS)

    def test_duplicate_identity_is_rejected(self):
        for update in [{"node": "pve-fixture"}, {"address": "192.0.2.10"},
                       {"hardware_id": PROFILE["target"]["hardware_id"]}]:
            with self.subTest(update=update), self.assertRaises(ValueError):
                provision.validate(PROFILE, INVENTORY, [PEERS[0] | update])

    def test_canada_static_ipv6_accepts_a_link_local_gateway(self):
        profile = copy.deepcopy(PROFILE)
        inventory = copy.deepcopy(INVENTORY)
        inventory["site_ca"] = inventory.pop("site_vn")
        inventory["_meta"]["hostvars"]["pve-fixture"].update(
            hardware_role="observability-dr", hardware_failure_domain="ca")
        profile["target"]["site"] = "ca"
        profile["network"].update(cidr="2001:db8::100/64", gateway="fe80::1", dns="2001:db8::53")
        provision.validate(profile, inventory, PEERS)

    def test_missing_and_ambiguous_native_filter_matches(self):
        script = ROOT / "infra/bootstrap/match-devices.pl"
        disk = {"ID_WWN": PROFILE["target"]["disk_id"], "DEVNAME": "/dev/nvme0n1"}
        nic = {"ID_NET_NAME_MAC": "enx020000000001"}
        for disks, nics, succeeds in [
            ({"0": disk}, {"eth0": nic}, True),
            ({}, {"eth0": nic}, False),
            ({"0": disk, "1": disk | {"DEVNAME": "/dev/nvme1n1"}}, {"eth0": nic}, False),
            ({"0": disk}, {}, False),
            ({"0": disk}, {"eth0": nic, "eth1": nic}, False),
        ]:
            with self.subTest(disks=disks, nics=nics):
                result = subprocess.run(
                    ["perl", "-MJSON::PP", "-0777", script, "ID_WWN", disk["ID_WWN"], nic["ID_NET_NAME_MAC"]],
                    input=json.dumps({"disks": disks, "nics": nics}), text=True, capture_output=True, check=False)
                self.assertEqual(result.returncode == 0, succeeds)

    def test_reconciliation_rejects_updates_and_replacements(self):
        spec = importlib.util.spec_from_file_location(
            "reconcile", ROOT / "tests/reliability/check-reconciliation.py")
        reconcile = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reconcile)
        address = "proxmox_virtual_environment_container.fixture"
        change = {"actions": ["no-op"], "importing": {"id": "pve-fixture/9001"}}
        plan = {"complete": True, "resource_changes": [{"address": address, "mode": "managed", "change": change}]}
        reconcile.check(plan, {address: "pve-fixture/9001"})
        with self.assertRaises(ValueError):
            reconcile.check(plan, {})
        for actions in (["update"], ["create"], ["delete"], ["delete", "create"]):
            change["actions"] = actions
            with self.subTest(actions=actions), self.assertRaises(ValueError):
                reconcile.check(plan, {address: "pve-fixture/9001"})

    def test_protected_kit_rejects_plaintext_and_unmanaged_files(self):
        sys.path.insert(0, str(ROOT / "infra/bootstrap"))
        try:
            spec = importlib.util.spec_from_file_location(
                "validate_kit", ROOT / "infra/bootstrap/validate-kit.py")
            kit = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(kit)
        finally:
            sys.path.pop(0)

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            manifest = {}
            for component in kit.COMPONENTS:
                if component in kit.MISSING_STATE:
                    manifest[component] = {"status": "not-created"}
                    continue
                file = directory / component
                prefix = b"age-encryption.org/v1\n" if component in kit.ENCRYPTED else b""
                file.write_bytes(prefix + b"synthetic record")
                file.chmod(0o600)
                manifest[component] = {"file": component, "sha256": provision.sha256(file)}
            kit.ISO_SHA256 = manifest["proxmox_iso"]["sha256"]
            manifest_file = directory / "manifest.json"
            manifest_file.write_text(json.dumps(manifest))
            manifest_file.chmod(0o600)
            with redirect_stdout(StringIO()):
                kit.verify(directory)
            extra = directory / "unmanaged"
            extra.touch()
            with self.assertRaisesRegex(ValueError, "unmanaged files"):
                kit.verify(directory)
            extra.unlink()
            artifact = directory / "hardware_profiles"
            artifact.write_bytes(b"plaintext private profile")
            manifest["hardware_profiles"]["sha256"] = provision.sha256(artifact)
            manifest_file.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "binary age envelope"):
                kit.verify(directory)

    def test_deployed_node_is_rejected(self):
        inventory = copy.deepcopy(INVENTORY)
        inventory["_meta"]["hostvars"]["pve-fixture"]["hardware_lifecycle"] = "deployed"
        with self.assertRaises(ValueError):
            provision.validate(PROFILE, inventory, PEERS)


if __name__ == "__main__":
    unittest.main()
