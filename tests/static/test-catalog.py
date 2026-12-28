"""Offline inventory checks. Use synthetic logs only."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "infra/inventory"))
import catalog
import apps


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.data, self.hosts = catalog.load()

    def test_application_environment(self):
        app = apps.read_app(apps.ROOT / "apps/excalidraw/app.yml")
        for guest, env in (
            ("draw", "production"), ("production", "production"),
            ("stage", "staging"), ("platform", "staging"),
        ):
            g = self.data["guests"][guest]
            candidate = app | dict(
                guest=guest, environment=env, host=self.data["disks"][g["disk"]]["node"],
                vmid=g["id"], volumes=g.get("mounts", {}),
                resources=dict(cores=g["cores"], ram_mib=g["ram"] * 1024, root_gib=g["root"]),
            )
            apps.check([candidate], self.data)
            other = "production" if env == "staging" else "staging"
            with self.assertRaises(ValueError):
                apps.check([candidate | {"environment": other}], self.data)

        self.data["guests"]["draw"].pop("app_environment", None)
        with self.assertRaises(ValueError):
            apps.check([app], self.data)

    def test_bad_reference(self):
        self.data["services"]["forgejo"]["needs"] = ["missing"]
        with self.assertRaises(ValueError):
            catalog.validate(self.data, self.hosts)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            catalog.yaml.load("a: 1\na: 2", Loader=catalog.UniqueLoader)

    def test_placement(self):
        catalog.validate(self.data, self.hosts)
        self.data["guests"]["stage"]["disk"] = "corsair"
        with self.assertRaises(ValueError):
            catalog.validate(self.data, self.hosts)

    def test_shared_guest(self):
        before = catalog.pages(self.data, self.hosts)["hardware"]
        self.data["services"]["extra"] = {"target": "platform", "access": "Unknown"}
        self.assertEqual(before, catalog.pages(self.data, self.hosts)["hardware"])

    def test_drift(self):
        node = "pve-mini"
        self.data["guests"] = {"media": self.data["guests"]["media"]}
        rows = [{"node": node, "type": "lxc", "vmid": 104, "status": "running", "maxdisk": 10 << 30}]
        cfg = {"memory": 1536, "cores": 1, "rootfs": "mini-sata:disk-0,size=10G",
               "net0": "name=eth0,ip=dhcp,bridge=vmbr0", "mp0": "mini-sata:disk-1,mp=/music,size=4G"}
        log = (f"=== identity ===\n{node}\n=== exit 0 ===\n"
               f"=== guests ===\n{json.dumps(rows)}\n=== exit 0 ===\n"
               f"=== lxc 104 config ===\n{json.dumps(cfg)}\n=== exit 0 ===\n")
        self.assertEqual([], list(catalog.drift(self.data, node, log)))
        usable = log.replace(str(10 << 30), str(10_000_000_000))
        self.assertEqual([], list(catalog.drift(self.data, node, usable)))
        self.assertEqual(["pve-mini lxc 104 root differs"],
                         list(catalog.drift(self.data, node, log.replace("10G", "12G"))))
        changed = log.replace("1536", "1024").replace("4G", "8G").replace("vmbr0", "vmbr1")
        self.assertEqual(["pve-mini lxc 104 " + k + " differs" for k in ("ram", "mounts", "network")],
                         list(catalog.drift(self.data, node, changed)))
        with self.assertRaises(ValueError):
            list(catalog.drift(self.data, node, log.replace("exit 0", "exit 1")))


if __name__ == "__main__":
    unittest.main()
