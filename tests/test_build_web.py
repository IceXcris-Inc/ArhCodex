import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
import hashlib

ROOT = Path(__file__).resolve().parents[1]

class WebBundleTests(unittest.TestCase):
    def build(self, out):
        return subprocess.run([sys.executable, str(ROOT / "scripts/build_web.py"), "--output", str(out)], capture_output=True, text=True)

    def test_public_bundle_exact_and_repeatable(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/"a.zip", Path(tmp)/"b.zip"
            for p in (a, b):
                result = self.build(p)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as z:
                names = set(z.namelist())
                self.assertIn("index.html", names)
                self.assertIn("catalog.html", names)
                self.assertIn("assets/site.js", names)
                self.assertFalse(any(n.startswith((".git", "mcp/", "scripts/", "tests/", "plugin-template/", "docs/")) for n in names))
                catalog = json.loads(z.read("library/catalog.json"))
                expected = {"library/catalog.json", "library/INDEX.md", "library/ACCESS-CHECK.md"}
                for d in catalog["documents"]:
                    self.assertEqual(d["redistribution"], "approved")
                    for item in [d, *d.get("assets", [])]:
                        path = "library/" + item["path"]
                        expected.add(path)
                        self.assertEqual(hashlib.sha256(z.read(path)).hexdigest(), item["sha256"])
                self.assertEqual({n for n in names if n.startswith("library/")}, expected)
                manifest = json.loads(a.with_suffix(".manifest.json").read_text())
                self.assertEqual(set(manifest["files"]), names)
                for n in names:
                    self.assertEqual(manifest["files"][n], hashlib.sha256(z.read(n)).hexdigest())
                self.assertEqual(manifest["zip_sha256"], hashlib.sha256(a.read_bytes()).hexdigest())

    def test_existing_output_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"site.zip"
            p.write_bytes(b"keep")
            self.assertNotEqual(self.build(p).returncode, 0)
            self.assertEqual(p.read_bytes(), b"keep")
