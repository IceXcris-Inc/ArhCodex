import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_public import validate, render_index

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.lib = self.root / "library"
        self.lib.mkdir()
        (self.lib / "INDEX.md").write_text("", encoding="utf-8")
        (self.lib / "ACCESS-CHECK.md").write_text("synthetic", encoding="utf-8")

    def write(self, docs):
        (self.lib / "catalog.json").write_text(json.dumps({"schema_version": 1, "documents": docs}), encoding="utf-8")

    def sample(self):
        p = self.lib / "documents" / "TEST.md"
        p.parent.mkdir()
        p.write_text("synthetic", encoding="utf-8")
        return {"id":"TEST","title":"Synthetic fixture","category":"Test","domain":"Test","edition":"2026","legal_status":"test","legal_checked_at":"2026-12-08","integrity":"complet","path":"documents/TEST.md","sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"source_url":"https://example.org/test","redistribution":"approved","rights_evidence":"Synthetic fixture, not a normative document"}

    def test_empty(self):
        self.write([])
        self.assertEqual(validate(self.root), [])
        self.assertIn("publicate: 0", render_index([]))

    def test_approved(self):
        doc = self.sample()
        self.write([doc])
        self.assertEqual(validate(self.root), [doc])

    def test_unapproved(self):
        doc = self.sample()
        doc["redistribution"] = "pending"
        self.write([doc])
        with self.assertRaises(AssertionError):
            validate(self.root)

    def test_unregistered(self):
        self.sample()
        self.write([])
        with self.assertRaises(AssertionError):
            validate(self.root)

    def test_hash_mismatch(self):
        doc = self.sample()
        doc["sha256"] = "0"*64
        self.write([doc])
        with self.assertRaises(AssertionError):
            validate(self.root)

    def test_traversal(self):
        doc = self.sample()
        doc["path"] = "documents/../ACCESS-CHECK.md"
        self.write([doc])
        with self.assertRaises(AssertionError):
            validate(self.root)

    def test_partial(self):
        doc = self.sample()
        doc["integrity"] = "partial"
        self.write([doc])
        with self.assertRaises(AssertionError):
            validate(self.root)

if __name__ == "__main__":
    unittest.main()
