import re
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
import hashlib
import shutil

ROOT = Path(__file__).resolve().parents[1]
# Independent expected inventory: the public web contract, not build_web.SITE.
PUBLIC_SITE = {
    "index.html", "catalog.html", "access.html", "methodology.html",
    "privacy.html", "references.html", "support.html", "terms.html",
    "README.md", "METHODOLOGY.md", "PRIVACY.md", "REFERENCES.md",
    "SUPPORT.md", "TERMS.md", "references.json",
    "assets/brand.svg", "assets/mark.svg", "assets/site.css", "assets/site.js",
}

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
            self.assertEqual(a.with_suffix(".manifest.json").read_bytes(),
                             b.with_suffix(".manifest.json").read_bytes())
            with zipfile.ZipFile(a) as z:
                names = set(z.namelist())
                self.assertEqual(len(z.namelist()), len(names))
                self.assertIn("index.html", names)
                self.assertIn("catalog.html", names)
                self.assertIn("assets/site.js", names)
                self.assertFalse(any(n.startswith((".git", "mcp/", "scripts/", "tests/", "plugin-template/", "docs/")) for n in names))
                catalog = json.loads(z.read("library/catalog.json"))
                expected = {"library/catalog.json", "library/INDEX.md", "library/ACCESS-CHECK.md"}
                readers = set()
                listing = z.read("catalog.html")
                for d in catalog["documents"]:
                    self.assertEqual(d["redistribution"], "approved")
                    source = "library/" + d["path"]
                    page = source[:-3] + ".html"
                    readers.add(page)
                    expected.add(page)
                    self.assertIn(f'href="{page}"'.encode(), listing)
                    self.assertIn(f'href="{source}"'.encode(), listing)
                    raw = z.read(source).decode()
                    html = z.read(page).decode()
                    self.assertIn('lang="ro"', html)
                    self.assertIn(f'href="{d["id"]}.md"', html)
                    body = html.split("<main>", 1)[1].split("</main>")[0]
                    pipes = re.findall(r"^ *\| *:?-{3,}.*\|", raw, re.M)
                    self.assertEqual(body.count("<table"), raw.count("<table") + len(pipes), page)
                    rows = re.findall(r"^ *(\|.*\|) *$", raw, re.M)
                    self.assertEqual(body.count("<tr>"), raw.count("<tr>") + len(rows) - len(pipes), page)
                    cells = sum(len(re.findall(r"(?<!\\)\|", row)) - 1
                                for row in rows if not re.match(r"\| *:?-{3,}", row))
                    self.assertEqual(body.count("<td") + len(re.findall(r"<th\b", body)),
                                     raw.count("<td") + cells, page)
                    for tag in ("sup", "sub", "pre"):
                        self.assertEqual(raw.count(f"<{tag}>"), body.count(f"<{tag}>"), page)
                    for tag in ("td", "col", "span"):
                        pattern = rf"<{tag} (?!style=)[^>]+>"
                        self.assertEqual(re.findall(pattern, raw), re.findall(pattern, body), page)
                    for marker, attr in (("!", "src"), ("", "href")):
                        urls = [url for prefix, url in re.findall(r"(!?)\[[^\]\n]*\]\(([^)]+)\)", raw)
                                if prefix == marker]
                        self.assertEqual(urls, re.findall(rf' {attr}="([^"]+)"', body), page)
                        for url in urls:
                            if not url.startswith("https://"):
                                self.assertIn("library/documents/" + url, names)
                    for item in [d, *d.get("assets", [])]:
                        path = "library/" + item["path"]
                        expected.add(path)
                        self.assertEqual(hashlib.sha256(z.read(path)).hexdigest(), item["sha256"])
                self.assertEqual(names, PUBLIC_SITE | expected)
                manifest = json.loads(a.with_suffix(".manifest.json").read_text())
                self.assertEqual(set(manifest["files"]), names)
                self.assertEqual(manifest["source_commit"], subprocess.check_output(
                    ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip())
                for n in names:
                    self.assertEqual(manifest["files"][n], hashlib.sha256(z.read(n)).hexdigest())
                    if n not in readers and n != "catalog.html":
                        self.assertEqual(z.read(n), (ROOT / n).read_bytes())
                self.assertEqual(manifest["zip_sha256"], hashlib.sha256(a.read_bytes()).hexdigest())

    def test_existing_output_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"site.zip"
            p.write_bytes(b"keep")
            self.assertNotEqual(self.build(p).returncode, 0)
            self.assertEqual(p.read_bytes(), b"keep")


class WebBundleSafetyTests(unittest.TestCase):
    """Real builder, validator and Git objects against a small isolated public fixture."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.root = self.temp / "repo"
        self.root.mkdir()
        (self.root / "scripts").mkdir()
        for name in ("build_web.py", "check_public.py", "build_pages.py",
                     "build_catalog_page.py", "build_references.py"):
            shutil.copyfile(ROOT / "scripts" / name, self.root / "scripts" / name)
        for name in PUBLIC_SITE:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if name.endswith(".md"):
                path.write_text("# Synthetic public page\n", encoding="utf-8")
            elif name == "references.json":
                path.write_text(json.dumps({"schema_version": 1, "checked_at": "2026-12-15",
                                            "references": []}), encoding="utf-8")
            else:
                path.write_text("synthetic public asset\n", encoding="utf-8")
        self.lib = self.root / "library"
        (self.lib / "documents").mkdir(parents=True)
        self.doc_path = self.lib / "documents" / "TEST-1.md"
        self.doc_path.write_text("# Synthetic normative text\n", encoding="utf-8")
        self.doc = {"id": "TEST-1", "title": "Synthetic", "category": "Test",
                    "domain": "Test", "edition": "Synthetic", "legal_status": "Test",
                    "legal_checked_at": "2026-12-15", "integrity": "complet",
                    "path": "documents/TEST-1.md", "sha256": self.digest(self.doc_path),
                    "source_url": "https://example.invalid/synthetic",
                    "redistribution": "approved", "rights_evidence": "Synthetic fixture"}
        self.catalog()
        (self.lib / "INDEX.md").write_text("# Synthetic index\n", encoding="utf-8")
        (self.lib / "ACCESS-CHECK.md").write_text("# Synthetic access\n", encoding="utf-8")
        for script, args in (("check_public.py", ["--write-index"]),
                             ("build_pages.py", []), ("build_catalog_page.py", []),
                             ("build_references.py", [])):
            subprocess.run([sys.executable, str(self.root / "scripts" / script), *args],
                           check=True, capture_output=True)
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic test")
        self.git("config", "user.email", "test@example.invalid")
        self.commit()

    @staticmethod
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def catalog(self):
        (self.lib / "catalog.json").write_text(
            json.dumps({"schema_version": 1, "documents": [self.doc]}), encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "synthetic fixture")

    def build(self, output=None):
        output = output or self.temp / "site.zip"
        return subprocess.run([sys.executable, str(self.root / "scripts" / "build_web.py"),
                               "--output", str(output)], capture_output=True, text=True)

    def rejected(self, message, output=None):
        output = output or self.temp / "site.zip"
        result = self.build(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertFalse(output.exists())
        return result

    def test_reader_escapes_metadata_and_rejects_active_markup(self):
        self.doc["title"] = 'Știință </title><script>alert(1)</script>'
        self.catalog()
        for script, args in (("check_public.py", ["--write-index"]), ("build_catalog_page.py", [])):
            subprocess.run([sys.executable, str(self.root / "scripts" / script), *args],
                           check=True, capture_output=True)
        self.commit()
        output = self.temp / "escaped.zip"
        result = self.build(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(output) as archive:
            page = archive.read("library/documents/TEST-1.html").decode()
            self.assertIn("Știință &lt;/title&gt;&lt;script&gt;", page)
            self.assertNotIn("<script>", page)
        self.doc_path.write_text('<div onclick="alert(1)">text</div>')
        self.doc["sha256"] = self.digest(self.doc_path)
        self.catalog()
        self.rejected("Active or unsupported HTML attribute")

    def test_existing_manifest_not_overwritten(self):
        manifest = self.temp / "site.manifest.json"
        manifest.write_bytes(b"keep")
        self.rejected("Output already exists")
        self.assertEqual(manifest.read_bytes(), b"keep")

    def test_checkout_output_rejected(self):
        self.rejected("outside the source checkout", self.root / "site.zip")

    def test_dangling_output_symlink_rejected_before_writing(self):
        output = self.temp / "site.zip"
        target = self.temp / "unintended.zip"
        output.symlink_to(target)
        self.rejected("Output", output)
        self.assertFalse(target.exists())
        self.assertTrue(output.is_symlink())

    def test_dangling_manifest_symlink_leaves_no_zip(self):
        manifest = self.temp / "site.manifest.json"
        target = self.temp / "unintended.json"
        manifest.symlink_to(target)
        self.rejected("Output")
        self.assertFalse(target.exists())
        self.assertTrue(manifest.is_symlink())

    def test_traversal_catalog_rejected(self):
        self.doc["path"] = "../README.md"
        self.catalog()
        self.rejected("Noncanonical document path")

    def test_source_symlink_rejected(self):
        path = self.root / "index.html"
        path.unlink()
        path.symlink_to(self.root / "catalog.html")
        self.rejected("Invalid site file")

    def test_unregistered_library_file_rejected(self):
        (self.lib / "unexpected.md").write_text("unregistered", encoding="utf-8")
        self.rejected("Unregistered or missing file")

    def test_modified_library_file_rejected(self):
        self.doc_path.write_text("modified", encoding="utf-8")
        self.rejected("Hash mismatch")

    def test_modified_site_blob_rejected(self):
        (self.root / "index.html").write_text("modified", encoding="utf-8")
        self.rejected("Source differs from committed revision")

    def test_unapproved_document_rejected(self):
        self.doc["redistribution"] = "pending"
        self.catalog()
        self.rejected("Redistribution not approved")

    def test_nonallowlisted_tracked_files_are_excluded(self):
        (self.root / "unregistered.txt").write_text("not public", encoding="utf-8")
        self.commit()
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(self.temp / "site.zip") as archive:
            self.assertEqual(set(archive.namelist()), PUBLIC_SITE | {
                "library/catalog.json", "library/INDEX.md", "library/ACCESS-CHECK.md",
                "library/documents/TEST-1.md", "library/documents/TEST-1.html"})
            self.assertNotIn("unregistered.txt", archive.namelist())

    def test_credential_signature_in_committed_allowed_file_rejected(self):
        # Synthetic strings only; split the prefix to avoid confusing repository scanners.
        for marker in (("gh" + "p_" + "X" * 36).encode(),
                       ("-----BEGIN " + "PRIVATE KEY-----").encode(),
                       ("AK" + "IA" + "X" * 16).encode()):
            with self.subTest(marker_length=len(marker)):
                (self.root / "index.html").write_bytes(b"<!-- " + marker + b" -->")
                self.commit()
                output = self.temp / f"secret-{len(marker)}.zip"
                result = self.rejected("Credential signature", output)
                self.assertNotIn(marker.decode(), result.stderr + result.stdout)
                self.assertFalse(output.with_suffix(".manifest.json").exists())
