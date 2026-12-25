import hashlib
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "library" / "catalog.json"


class TestRtcOfficialEditions(unittest.TestCase):
    def test_rtc11_and_rtc12_are_official_2022_editions(self):
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        docs = {d["id"]: d for d in (cat if isinstance(cat, list) else cat["documents"])}

        for doc_id, expected_order in [
            ("RTC-11-2022", "OMDLPA nr. 2222/2023"),
            ("RTC-12-2022", "OMDLPA nr. 2220/2023"),
        ]:
            self.assertIn(doc_id, docs)
            entry = docs[doc_id]
            self.assertIn("mdlpa.ro/uploads/articole/attachments/", entry["source_url"])
            self.assertNotIn("inundatii.ro", entry["source_url"])

            md_path = ROOT / "library" / entry["path"]
            raw = md_path.read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), entry["sha256"])
            self.assertNotIn(b"\r\n", raw, f"{doc_id} must use LF line endings")

            text = raw.decode("utf-8")
            head = "\n".join(text.splitlines()[:40])
            self.assertIn(expected_order, head)
            self.assertNotIn("Redactarea a II-a", head)
            self.assertNotIn("Redactare a II-a", head)
            self.assertNotIn("RTC 11 - 2023", head)
            self.assertNotIn("RTC 12 - 2023", head)
            self.assertRegex(head, r"SHA-256 DOCX oficial:\*\*\s+`[0-9a-f]{64}`")

    def test_official_docx_illustrations_are_preserved(self):
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        docs = {d["id"]: d for d in (cat if isinstance(cat, list) else cat["documents"])}
        expected_assets = {"RTC-11-2022": 42, "RTC-12-2022": 54}
        for doc_id, expected_count in expected_assets.items():
            entry = docs[doc_id]
            md_path = ROOT / "library" / entry["path"]
            text = md_path.read_text(encoding="utf-8")
            assets = entry.get("assets", [])
            self.assertEqual(len(assets), expected_count, f"{doc_id}: official DOCX drawings missing")
            links = re.findall(r"!\[[^]]*\]\(" + re.escape(doc_id) + r"/[^)]+\)", text)
            self.assertEqual(len(links), expected_count, f"{doc_id}: Markdown image links missing")
            for asset in assets:
                asset_path = ROOT / "library" / asset["path"]
                self.assertTrue(asset_path.is_file(), f"{doc_id}: missing asset {asset_path}")
                self.assertEqual(
                    hashlib.sha256(asset_path.read_bytes()).hexdigest(),
                    asset["sha256"],
                    f"{doc_id}: asset hash mismatch for {asset_path}",
                )
                self.assertTrue(asset.get("rights_evidence"), f"{doc_id}: missing rights evidence")


if __name__ == "__main__":
    unittest.main()
