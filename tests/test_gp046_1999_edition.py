import hashlib
import json
import re
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "library" / "catalog.json"


class TestGp0461999Edition(unittest.TestCase):
    def test_gp046_1999_identity_and_source_provenance(self):
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        docs = {d["id"]: d for d in (cat if isinstance(cat, list) else cat["documents"])}

        self.assertIn("GP-046-1999", docs)
        self.assertNotIn("GP-046-1998", docs, "GP-046-1998 must not alias the GP 046-99 (1999) PDF")

        entry = docs["GP-046-1999"]
        self.assertEqual(
            entry["source_url"],
            "https://www.mdlpa.ro/userfiles/reglementari/Domeniul_XXVI/26_30_36_GP_046_1999.pdf",
        )
        md_path = ROOT / "library" / entry["path"]
        raw = md_path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), entry["sha256"])
        self.assertNotIn(b"\r\n", raw, "GP-046-1999.md must use LF line endings")

        text = raw.decode("utf-8")
        head = "\n".join(text.splitlines()[:35])
        self.assertIn("INDICATIV GP 046 - 99", head)
        self.assertIn("GHID DE PROIECTARE ȘI EXECUȚIE", head)
        self.assertNotIn("GHIO DE PROIECTARE $1 EXE UTIE", head)
        self.assertIn("ae3d03f9a4fe0c7c7f481c8b99148b3b966899aaa8f29d66fd96b1df5d80de4a", head)

    def test_official_pdf_facsimile_and_all_page_anchors_are_preserved(self):
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        docs = {d["id"]: d for d in (cat if isinstance(cat, list) else cat["documents"])}
        entry = docs["GP-046-1999"]
        assets = entry.get("assets", [])
        self.assertEqual(len(assets), 1)
        asset = assets[0]
        self.assertEqual(asset["path"], "documents/GP-046-1999/source.pdf")
        pdf_path = ROOT / "library" / asset["path"]
        self.assertTrue(pdf_path.is_file())
        self.assertEqual(hashlib.sha256(pdf_path.read_bytes()).hexdigest(), asset["sha256"])
        self.assertEqual(asset["sha256"], "ae3d03f9a4fe0c7c7f481c8b99148b3b966899aaa8f29d66fd96b1df5d80de4a")
        text = (ROOT / "library" / entry["path"]).read_text(encoding="utf-8")
        pages = re.findall(r"(?m)^## PDF p\. (\d+)$", text)
        self.assertEqual(pages, [str(n) for n in range(1, 49)])
        self.assertIn("[Deschide documentul original, 48 pagini](GP-046-1999/source.pdf)", text)

    def test_ocr_review_warning_is_explicit(self):
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        docs = {d["id"]: d for d in (cat if isinstance(cat, list) else cat["documents"])}
        entry = docs["GP-046-1999"]
        self.assertIn("OCR", entry["edition"])
        self.assertIn("nu a fost verificată vizual", entry["legal_status"])
        text = (ROOT / "library" / entry["path"]).read_text(encoding="utf-8")
        self.assertIn("Atenționare OCR", text)
        self.assertIn("PDF-ul oficial", text)
        self.assertFalse(re.search(r"(?m)^\s*\|.*\|\s*$", text), "OCR pipe art must not be parsed as a Markdown table")


if __name__ == "__main__":
    unittest.main()
