"""Fail closed: only explicitly approved, hash-bound public Markdown is allowed."""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"id", "title", "category", "domain", "edition", "legal_status", "legal_checked_at", "integrity", "path", "sha256", "source_url", "redistribution", "rights_evidence"}

def validate(root):
    lib = root / "library"
    catalog = json.loads((lib / "catalog.json").read_text(encoding="utf-8"))
    assert catalog["schema_version"] == 1
    assert isinstance(catalog["documents"], list)
    expected, ids = set(), set()
    for doc in catalog["documents"]:
        assert isinstance(doc, dict) and FIELDS <= doc.keys()
        assert all(isinstance(doc[k], str) and doc[k].strip() for k in FIELDS)
        assert doc["id"] not in ids and re.fullmatch(r"[A-Za-z0-9-]+", doc["id"])
        ids.add(doc["id"])
        assert doc["redistribution"] == "approved"
        assert doc["integrity"] == "complet"
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", doc["legal_checked_at"])
        assert urlparse(doc["source_url"]).scheme == "https"
        rel = doc["path"]
        assert re.fullmatch(r"documents/[A-Za-z0-9_./-]+\.md", rel) and ".." not in rel.split("/")
        assert rel not in expected
        p = lib / rel
        assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(lib.resolve())
        assert hashlib.sha256(p.read_bytes()).hexdigest() == doc["sha256"]
        expected.add(rel)
    actual = {p.relative_to(lib).as_posix() for p in lib.rglob("*") if p.is_file()}
    assert actual == expected | {"INDEX.md", "catalog.json", "ACCESS-CHECK.md"}, "Unregistered file in public library"
    return catalog["documents"]

def render_index(docs):
    def safe(s):
        return s.replace("|", "&#124;").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")
    rows = ["# Catalogul ArhCodex", "", f"Documente normative publicate: {len(docs)}", "", "| ID | Titlu | Categorie | Ediție | Statut juridic | Integritate | Document |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for doc in sorted(docs, key=lambda x: x["id"]):
        rows.append("| " + " | ".join(safe(doc[k]) for k in ("id","title","category","edition","legal_status","integrity")) + f" | [Deschide]({doc['path']}) |")
    rows += ["", "## Verificare tehnică", "", "[Document sintetic de acces](ACCESS-CHECK.md), fără valoare normativă.", ""]
    return "\n".join(rows)

if __name__ == "__main__":
    import sys
    docs = validate(ROOT)
    index = ROOT / "library" / "INDEX.md"
    content = render_index(docs)
    if "--write-index" in sys.argv:
        index.write_text(content, encoding="utf-8")
    else:
        assert index.read_text(encoding="utf-8") == content, "Index out of sync"
    print(f"PASS: {len(docs)} approved documents; synchronized catalog")
