"""Test isolated Draw recovery without reading the operator's drawing files."""

import io
from pathlib import Path
import stat
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps/excalidraw"))
import restore

SCENE = b'{"type":"excalidraw","elements":[]}'
FILE = "./sample.excalidraw"


class Recovery(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.archive = Path(work.name) / "point.tar.gz"
        self.out = Path(work.name) / "new"

    def bundle(self, entries):
        with tarfile.open(self.archive, "w:gz") as tar:
            root = tarfile.TarInfo(".")
            root.type = tarfile.DIRTYPE
            tar.addfile(root)
            for name, data in entries:
                entry = tarfile.TarInfo(name)
                if data is None:
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = "../other"
                    tar.addfile(entry)
                else:
                    entry.size = len(data)
                    tar.addfile(entry, io.BytesIO(data))

    def test_exact_recovery(self):
        self.bundle([(FILE, SCENE)])
        self.assertEqual(restore.restore(self.archive, self.out), (1, len(SCENE)))
        with self.assertRaises(FileExistsError):
            restore.restore(self.archive, self.out)
        target = self.out / FILE
        self.assertEqual(target.read_bytes(), SCENE)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o700)

    def test_empty(self):
        self.bundle([])
        self.assertEqual(restore.restore(self.archive, self.out), (0, 0))

    def test_invalid(self):
        for bad in [
            ("../escape.excalidraw", SCENE),
            (FILE, SCENE),
            ("bad.excalidraw", None),
            ("bad.excalidraw", b"{}"),
        ]:
            self.bundle([(FILE, SCENE), bad])
            with self.assertRaises((ValueError, FileExistsError)):
                restore.restore(self.archive, self.out)
            self.assertFalse(self.out.exists())

    def test_size_and_trailer(self):
        self.bundle([(FILE, SCENE)])
        for setting in ("LIMIT", "MAX_FILE"):
            with patch.object(restore, setting, len(SCENE) - 1), self.assertRaises(
                ValueError
            ):
                restore.restore(self.archive, self.out)
            self.assertFalse(self.out.exists())
        self.archive.write_bytes(self.archive.read_bytes()[:-4])
        with self.assertRaises(EOFError):
            restore.restore(self.archive, self.out)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
