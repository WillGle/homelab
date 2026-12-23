"""Check Draw exposes only the public editor and rejects file uploads."""

from pathlib import Path
import re
import unittest

import yaml

DRAW = Path(__file__).resolve().parents[2] / "apps/excalidraw"


class NoStorage(unittest.TestCase):
    def test_app_route(self):
        app = yaml.safe_load((DRAW / "app.yml").read_text())
        self.assertEqual(
            app["routes"],
            [
                {
                    "domain": "draw.gleworks.io.vn",
                    "path": "/",
                    "access": "public",
                    "port": 8080,
                }
            ],
        )
        self.assertEqual(app["volumes"], {"/srv/draw": 1})
        self.assertEqual(app["secrets"], [])

    def test_caddy(self):
        text = (DRAW / "Caddyfile").read_text()
        block = re.search(r"handle /files/\*\s*\{([^}]*)\}", text, re.S)
        self.assertIsNotNone(block)
        self.assertIn("respond 404", block.group(1))
        self.assertNotIn("reverse_proxy", block.group(1))
        self.assertIn("reverse_proxy 127.0.0.1:13111", text)
        self.assertNotIn("13112", text)
        self.assertNotIn("8081", text)

    def test_relay(self):
        text = (DRAW / "draw-relay.service").read_text()
        self.assertIn("-R 127.0.0.1:13111:127.0.0.1:8080", text)
        self.assertNotIn("13112", text)
        self.assertNotIn("8081", text)
        self.assertEqual(text.count("-R "), 1)

    def test_no_file_service(self):
        self.assertFalse((DRAW / "files.py").exists())
        self.assertFalse((DRAW / "draw-files.service").exists())
        self.assertTrue((DRAW / "restore.py").is_file())
        self.assertTrue((DRAW / "backup.sh").is_file())


if __name__ == "__main__":
    unittest.main()
