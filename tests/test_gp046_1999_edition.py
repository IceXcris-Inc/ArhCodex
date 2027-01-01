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

    def test_official_pdf_source_and_all_page_anchors_are_preserved(self):
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        docs = {d["id"]: d for d in (cat if isinstance(cat, list) else cat["documents"])}
        entry = docs["GP-046-1999"]
        self.assertEqual(
            entry["source_url"],
            "https://www.mdlpa.ro/userfiles/reglementari/Domeniul_XXVI/26_30_36_GP_046_1999.pdf",
        )
        self.assertNotIn("assets", entry, "original PDF must remain outside plugin bundles")
        text = (ROOT / "library" / entry["path"]).read_text(encoding="utf-8")
        pages = re.findall(r"(?m)^## PDF p\. (\d+)$", text)
        self.assertEqual(pages, [str(n) for n in range(1, 49)])

    def test_table_of_contents_page_2_is_transcribed_and_complete(self):
        text = (ROOT / "library" / "documents" / "GP-046-1999.md").read_text(encoding="utf-8")
        page = text.split("## PDF p. 2\n", 1)[1].split("## PDF p. 3\n", 1)[0]
        for expected in (
            "Terminologie:** pag. 6", "Proiectarea căii de rulare:** pag. 16",
            "Execuția liniilor de tramvai:** pag. 40", "Anexa 6.",
            "Rosturile de montaj pentru linii provizorii cu joante: pag. 71",
            "Recepția lucrărilor: pag. 55", "Tehnica securității muncii: pag. 57",
            "Tabel comparativ privind diferitele sisteme constructive ce pot fi folosite la calea de rulare a tramvaiului: pag. 59",
        ):
            self.assertIn(expected, page)
        self.assertEqual(len(re.findall(r"(?m)^  - ", page)), 30)

    def test_appendix_1_reference_list_page_31_is_complete_and_ordered(self):
        text = (ROOT / "library" / "documents" / "GP-046-1999.md").read_text(encoding="utf-8")
        page = text.split("## PDF p. 31\n", 1)[1].split("## PDF p. 32\n", 1)[0]
        numbers = [int(x) for x in re.findall(r"(?m)^- \*\*(\d+)\. (?:STAS|SR)", page)]
        self.assertEqual(numbers, list(range(23, 46)) + list(range(48, 87)))
        self.assertIn("inclusiv saltul de la 45 la 48", page)
        self.assertIn("STAS 10028/1-88", page)
        self.assertIn("SR 13353-1", page)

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
