"""Keep rollout checks independent from customer state."""

from pathlib import Path
import sys
import unittest

from jinja2 import StrictUndefined, Template
import yaml

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / "infra/rollout"), str(root / "infra/inventory")]
import subprocess
from unittest.mock import patch
import watch
import guard
import apps
import cloudflare_check
import registry_coverage
import restore_preflight
import check_images
import tarfile
from io import BytesIO
import hashlib
import tempfile
import json


class Safety(unittest.TestCase):
    def test_recovery_manifest_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "backups"
            name = "openbranch-prod-20261223T000000Z"
            point = folder / name
            point.mkdir(parents=True)
            (folder / "current").symlink_to(name)
            manifest = point / "SHA256SUMS"
            manifest.write_bytes(b"first")
            with patch.object(restore_preflight, "BASE", base), patch.object(
                restore_preflight, "remote"
            ) as remote:
                digest = hashlib.sha256(b"first").hexdigest()
                remote.return_value = (
                    f"Ryzen CT 107 remains stopped. Verified {name} {digest}"
                )
                restore_preflight.check()
                manifest.write_bytes(b"second")
                with self.assertRaises(RuntimeError):
                    restore_preflight.check()
                manifest.unlink()
                manifest.symlink_to(base / "outside")
                with self.assertRaises(ValueError):
                    restore_preflight.check()

    def test_rollout_guide(self):
        guide = (root / "infra/rollout/README.md").read_text()
        self.assertTrue(guide.startswith("# Kepler change checks"))
        for step in ("guard.py", "verify_scheduled.py", "## Rollback"):
            self.assertIn(step, guide)

    def test_recovery_layers(self):
        def descriptor(raw):
            return {
                "digest": "sha256:" + hashlib.sha256(raw).hexdigest(),
                "size": len(raw),
            }

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.tar.gz"
            for fault in ("none", "missing", "corrupt", "wrong size", "duplicate"):
                layer = descriptor(b"layer")
                if fault == "wrong size":
                    layer["size"] += 1
                config = descriptor(b"config")
                manifest = json.dumps(
                    {"schemaVersion": 2, "config": config, "layers": [layer]}
                ).encode()
                image = descriptor(manifest)
                records = [(image, manifest), (config, b"config")]
                if fault != "missing":
                    records.append(
                        (layer, b"wrong" if fault == "corrupt" else b"layer")
                    )
                if fault == "duplicate":
                    records.append((layer, b"layer"))
                with tarfile.open(path, "w:gz") as bundle:
                    for desc, raw in records:
                        item = tarfile.TarInfo("blobs/sha256/" + desc["digest"][7:])
                        item.size = len(raw)
                        bundle.addfile(item, BytesIO(raw))
                with self.subTest(fault=fault):
                    if fault == "none":
                        self.assertEqual(
                            check_images.verify_layers(path, image["digest"]), 1
                        )
                    else:
                        with self.assertRaises(ValueError):
                            check_images.verify_layers(path, image["digest"])

    def test_registry_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            blobs = root / "blobs/sha256"
            blobs.mkdir(parents=True)
            (root / "oci-layout").write_text("{}")

            def add(doc):
                raw = json.dumps(doc).encode()
                sha = hashlib.sha256(raw).hexdigest()
                (blobs / sha).write_bytes(raw)
                return {"digest": "sha256:" + sha}

            config = "sha256:" + "a" * 64
            image = add({"config": {"digest": config}})
            untagged = add({"config": {"digest": "sha256:" + "b" * 64}})
            index = add({"manifests": [image]})
            index["annotations"] = {"org.opencontainers.image.ref.name": "fixture"}
            (root / "index.json").write_text(
                json.dumps({"manifests": [index, untagged]})
            )
            ids = {"web": image["digest"], "worker": config, "db": untagged["digest"]}
            self.assertEqual(
                registry_coverage.coverage(ids, root),
                {
                    "tags": 1,
                    "web": "manifest",
                    "worker": "config only",
                    "db": "unmatched",
                },
            )
            (blobs / image["digest"][7:]).write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "checksum"):
                registry_coverage.coverage(ids, root)

    @patch("builtins.print")
    def test_cloudflare_inventory(self, output):
        domain = "draw.gleworks.io.vn"
        tunnel = "12345678-1234-1234-1234-123456789abc"

        def zone(name):
            return [{"name": name, "id": "a" * 32, "account": {"id": "b" * 32}}]

        answers = {
            "gleworks.io.vn": zone("gleworks.io.vn"),
            "openbranch.link": zone("openbranch.link"),
            domain
            + " DNS": [
                {
                    "name": domain,
                    "proxied": True,
                    "content": tunnel + ".cfargotunnel.com",
                }
            ],
            "openbranch.link DNS": [{"name": "openbranch.link", "proxied": True}],
            "Access organization": {"name": "test"},
            "Access identity providers": [{"name": "test"}],
            "Access apps": [],
            "Tunnels": [{"id": tunnel}],
            "Draw tunnel configuration": {
                "config": {
                    "ingress": [{"hostname": domain, "service": "http://127.0.0.1:80"}]
                }
            },
        }

        def get(label, path):
            return answers[label]

        self.assertTrue(cloudflare_check.check(get))
        for label in answers:
            with patch.dict(answers, {label: None}):
                self.assertFalse(cloudflare_check.check(get))
        for label, value in [
            (
                "Access apps",
                [{"domain": domain + "/files/*", "type": "self_hosted", "id": tunnel}],
            ),
            ("Access apps", [{"domain": domain, "type": "self_hosted", "id": tunnel}]),
            (
                "Access apps",
                [{"domain": domain + "/other", "type": "self_hosted", "id": tunnel}],
            ),
            ("Tunnels", []),
            ("Draw tunnel configuration", {"config": {"ingress": []}}),
        ]:
            with patch.dict(answers, {label: value}):
                self.assertFalse(cloudflare_check.check(get))
        self.assertNotIn(tunnel, str(output.call_args_list))

    def test_probe_protocols(self):
        base = root / "infra/ansible/playbooks"
        template = Template(
            (base / "templates/monitoring/blackbox.yml.j2").read_text(),
            undefined=StrictUndefined,
        )
        for site, protocol in (("watchman-ryzen", "ip4"), ("ca-monitoring", "ip6")):
            plays = yaml.safe_load((base / f"configure-{site}.yml").read_text())
            tasks = [
                task
                for play in plays
                for task in play["tasks"]
                if task.get("ansible.builtin.template", {}).get("src")
                == "monitoring/blackbox.yml.j2"
            ]
            self.assertEqual(len(tasks), 1)
            modules = yaml.safe_load(template.render(tasks[0]["vars"]))["modules"]
            self.assertEqual(set(modules), {"openbranch_read", "gleworks_home"})
            for module in modules.values():
                http = module["http"]
                self.assertEqual(http["preferred_ip_protocol"], protocol)
                self.assertIs(http["ip_protocol_fallback"], False)
                self.assertIs(http["fail_if_not_ssl"], True)
                self.assertEqual(http["valid_status_codes"], [200])

    def test_plan(self):
        key = "ssh-ed25519 fixture"
        action = {
            "actions": ["create"],
            "after": {
                "node_name": "pve-hp-ryzen",
                "vm_id": 120,
                "unprivileged": True,
                "started": True,
                "start_on_boot": True,
                "operating_system": [
                    {
                        "template_file_id": "local:vztmpl/debian-12-standard_12.12-1_amd64.tar.zst",
                        "type": "debian",
                    }
                ],
                "initialization": [
                    {
                        "hostname": "kepler-bao",
                        "dns": [],
                        "ip_config": [
                            {"ipv4": [{"address": "dhcp", "gateway": None}], "ipv6": []}
                        ],
                        "user_account": [{"keys": [key], "password": None}],
                    }
                ],
                "cpu": [{"cores": 1}],
                "memory": [{"dedicated": 1024, "swap": 0}],
                "disk": [{"datastore_id": "local-lvm", "size": 8}],
                "network_interface": [
                    {"bridge": "vmbr0", "name": "eth0", "vlan_id": 0, "enabled": True}
                ],
                "mount_point": [],
                "device_passthrough": [],
                "features": [
                    {"fuse": False, "keyctl": True, "mount": None, "nesting": True}
                ],
            },
        }
        item = {
            "address": 'proxmox_virtual_environment_container.platform["bao"]',
            "change": action,
        }
        doc = {"resource_changes": [item]}
        guard.plan(doc, "bao", key)
        with self.assertRaises(ValueError):
            guard.plan(doc, "bao", "ssh-ed25519 other")
        for field in (
            "initialization",
            "operating_system",
            "cpu",
            "memory",
            "disk",
            "network_interface",
            "mount_point",
            "device_passthrough",
            "features",
        ):
            original = action["after"][field]
            action["after"][field] = original + [{}]
            with self.assertRaises(ValueError):
                guard.plan(doc, "bao", key)
            action["after"][field] = original
        for change in (["delete"], ["delete", "create"], ["update"], ["read"]):
            action["actions"] = change
            with self.assertRaises(ValueError):
                guard.plan(doc, "bao", key)
        action["actions"] = ["create"]
        action["after"]["vm_id"] = 108
        with self.assertRaises(ValueError):
            guard.plan(doc, "bao", key)

    def test_resume_delay(self):
        self.assertEqual(watch.resume_delay(100, 102), 28)
        self.assertEqual(watch.resume_delay(100, 133), 0)
        with self.assertRaises(ValueError):
            watch.resume_delay(100, 99)

    def test_failed_probe(self):
        error = subprocess.CalledProcessError(
            1, "probe", '{"good":true,"status":503,"body":"discard"}'
        )
        with patch.object(watch, "remote", side_effect=error):
            self.assertEqual(
                watch.sample(guard.NODES[2]), dict(good=False, exit_code=1, status=503)
            )

    def test_handoff_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal"
            path.write_text(
                '{"timestamp":1}\nWaiting for the current collector to exit\n{"timestamp":31}\n'
            )
            self.assertEqual(
                guard.read_samples(path), [{"timestamp": 1}, {"timestamp": 31}]
            )
            path.write_text('{"timestamp":1}\nunknown\n')
            with self.assertRaises(json.JSONDecodeError):
                guard.read_samples(path)

    def test_progress_after_interruptions(self):
        rows = [
            dict(timestamp=i, **{n: dict(good=True) for n in guard.NODES})
            for i in (0, 30, 90, 120, 150)
        ]
        self.assertEqual(guard.progress(rows, 151, 0)["continuous_since"], 90)
        self.assertEqual(guard.progress(rows, 151, 91)["observed_seconds"], 30)
        rows[-2][guard.NODES[2]]["good"] = False
        self.assertEqual(guard.progress(rows, 151, 0)["earliest_24h"], 86550)
        for samples, now in ((rows[:-1], 151), (rows, 216), (rows + rows, 151)):
            with self.assertRaises(ValueError):
                guard.progress(samples, now, 0)

    def test_observation(self):
        rows = [
            dict(timestamp=i, **{n: dict(good=True, seconds=0.2) for n in guard.NODES})
            for i in range(0, 901, 30)
        ]
        guard.window(rows, 900, 901)
        with self.assertRaises(ValueError):
            guard.window(rows, 900, 901, since=1)
        guard.window(rows, 600, 901, since=125)
        with self.assertRaises(ValueError):
            guard.window(rows[:6] + rows[7:], 600, 901, since=125)
        for sample in (rows[1:], rows[:8] + rows[9:], []):
            with self.assertRaises(ValueError):
                guard.window(sample, 900, 901)
        rows[-1]["pve-mini"]["good"] = False
        with self.assertRaises(ValueError):
            guard.window(rows, 900, 901)

    def test_secret_references(self):
        app = dict(environment="staging", name="demo", secrets=["bao:staging/demo/db"])
        compose = {
            "services": {"web": {"secrets": [{"source": "db"}]}},
            "secrets": {"db": {"file": "/run/secrets/db"}},
        }
        apps.check_secrets(app, compose)
        for bad in ([], app["secrets"] * 2, ["bao:staging/demo/missing"]):
            with self.assertRaises(ValueError):
                apps.check_secrets(app | {"secrets": bad}, compose)
        with self.assertRaises(ValueError):
            apps.check_secrets(app, compose | {"secrets": {}})
        with self.assertRaises(ValueError):
            apps.check_secrets(app, compose | {"services": {}})

    def test_app(self):
        data, _ = apps.load()
        app = apps.read_app(root / "apps/excalidraw/app.yml")
        apps.check([app], data)
        with self.assertRaises(ValueError):
            apps.check([app], data, "staging")
        for bad in (
            dict(vmid=108),
            dict(guest="unknown"),
            dict(secrets=["cleartext"]),
            dict(environment="staging"),
            dict(image="latest"),
            dict(volumes={}),
        ):
            with self.assertRaises((KeyError, ValueError)):
                apps.check([app | bad], data)
        with self.assertRaises(ValueError):
            apps.check([app, app | {"name": "duplicate"}], data)


if __name__ == "__main__":
    unittest.main()
