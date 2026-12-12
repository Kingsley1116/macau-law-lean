"""Check the offline text package without needing the full local archive."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pack_reader import bundle


class ReaderArchive(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.source = self.folder / "git.zip"
        self.dest = self.folder / "reader.zip"
        self.part = self.folder / "0.js"
        self.part.write_bytes(b'window.receive(0,"YWJj");\n')
        self.manifest = {
            "partial": False,
            "sha256": {"site/basic.js": hashlib.sha256(b"basic").hexdigest()},
            "text_chunks": [hashlib.sha256(b"YWJj").hexdigest()],
        }

    def build(self, basic=b"basic", browser=None):
        with ZipFile(self.source, "w") as z:
            data = json.dumps(self.manifest, sort_keys=True)
            z.writestr("r/results/release.json", data)
            z.writestr("r/site/release.js", browser or f"window.RELEASE={data};\n")
            z.writestr("r/site/index.html", '<html lang="zh-Hant-MO"></html>')
            z.writestr("r/site/basic.js", basic)
        bundle(self.source, self.dest, "r/", self.folder)

    def test_only_listed_text_and_project_files(self):
        (self.folder / "1.js").write_text("unlisted")
        (self.folder / "pdf").mkdir()
        (self.folder / "pdf/a.pdf").write_bytes(b"%PDF")
        self.build()
        with ZipFile(self.dest) as z:
            self.assertEqual(
                [n for n in z.namelist() if "/local/" in n],
                ["r/site/local/0.js"],
            )
            self.assertEqual(z.read("r/site/local/0.js"), self.part.read_bytes())
            self.assertIn(b"data-text-only", z.read("r/site/index.html"))
            self.assertIsNone(z.testzip())

    def test_changed_payload_or_script_wrapper(self):
        for entry in [
            b'window.receive(0,"YWJk");\n',
            b'window.receive(1,"YWJj");\n',
            b'window.receive(0,"YWJj");\nextra',
        ]:
            with self.subTest(entry=entry):
                self.part.write_bytes(entry)
                with self.assertRaisesRegex(ValueError, "Text checksum mismatch"):
                    self.build()

    def test_missing_text(self):
        self.part.unlink()
        with self.assertRaises(FileNotFoundError):
            self.build()

    def test_inconsistent_git_release(self):
        with self.assertRaisesRegex(ValueError, "Browser release"):
            self.build(browser="window.RELEASE={};\n")
        with self.assertRaisesRegex(ValueError, "Release checksum"):
            self.build(basic=b"wrong")
        self.manifest["partial"] = True
        with self.assertRaisesRegex(ValueError, "complete catalogue"):
            self.build()
