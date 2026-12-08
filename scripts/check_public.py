"""Structural gate for the public library. Editorial and legal review remain human decisions."""
import hashlib
import json
from datetime import date
from pathlib import Path
import re
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"id", "title", "category", "domain", "edition", "legal_status", "legal_checked_at", "integrity", "path", "sha256", "source_url", "redistribution", "rights_evidence"}
ASSET_FIELDS = {"path", "sha256", "rights_evidence"}
BASE_FILES = {"INDEX.md", "catalog.json", "ACCESS-CHECK.md"}
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")
HASH_RE = re.compile(r"[a-f0-9]{64}")

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def https_url(value):
    if not isinstance(value, str) or re.search(r"[\x00-\x20\x7f\\]", value):
        return False
    try:
        p = urlsplit(value)
        return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password and p.port in (None, 443)
    except ValueError:
        return False

def checked_file(lib, rel, expected_hash):
    require(HASH_RE.fullmatch(expected_hash), f"Invalid hash: {rel}")
    path = lib / rel
    require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(lib.resolve()), f"Invalid file: {rel}")
    for parent in path.parents:
        if parent == lib:
            break
        require(not parent.is_symlink(), f"Symlink directory: {rel}")
    data = path.read_bytes()
    require(sha256(data) == expected_hash, f"Hash mismatch: {rel}")
    return data

def check_markdown(text, rel, allowed):
    require("icexcris-inc/archilex-ro" not in text.lower(), f"Private repository reference: {rel}")
    require(not re.search(r"<\s*/?\s*(script|iframe|object|embed|form|img|a|link|style)\b", text, re.I), f"Active or unreviewable HTML: {rel}")
    require(not re.search(r"^\s*\[[^\]]+\]:\s*\S", text, re.M), f"Use explicit inline links: {rel}")
    # Reject active attributes on otherwise permitted formatting tags.
    require(not re.search(r"<\s*[A-Za-z][^>]*\s(?:on[a-z]+|srcdoc|style)\s*=", text, re.I), f"Active HTML attribute: {rel}")
    for image, destination in re.findall(r"(!?)\[[^\]]*\]\(([^)]+)\)", text):
        parts = destination.strip().split()
        require(bool(parts), f"Empty link: {rel}")
        target = parts[0].strip("<>")
        if target.startswith("#"):
            require(not image, f"Invalid image anchor: {rel}")
            continue
        if https_url(target):
            require(not image, f"External image not approved: {rel}: {target}")
            continue
        p = urlsplit(target)
        require(not p.scheme and not p.netloc and not p.query and not target.startswith("/"), f"Invalid link: {rel}: {target}")
        decoded = unquote(p.path)
        require(".." not in decoded.split("/") and "\\" not in decoded, f"Traversal link: {rel}")
        resolved = (Path(rel).parent / decoded).as_posix()
        require(resolved in allowed, f"Unregistered dependency: {rel}: {target}")

def validate(root):
    lib = root / "library"
    require(lib.is_dir() and not lib.is_symlink(), "Invalid library root")
    catalog = json.loads((lib / "catalog.json").read_text(encoding="utf-8"))
    require(set(catalog) == {"schema_version", "documents"} and catalog["schema_version"] == 1, "Invalid catalog schema")
    require(isinstance(catalog["documents"], list), "Invalid documents list")
    expected, ids = set(), set()
    for doc in catalog["documents"]:
        require(isinstance(doc, dict) and FIELDS <= doc.keys() <= FIELDS | {"assets"}, "Unexpected document fields")
        require(all(isinstance(doc[k], str) and doc[k].strip() for k in FIELDS), "Empty document field")
        ident = doc["id"]
        require(ID_RE.fullmatch(ident) and ident not in ids, f"Invalid or duplicate ID: {ident}")
        ids.add(ident)
        require(doc["redistribution"] == "approved", f"Redistribution not approved: {ident}")
        require(doc["integrity"] == "complet", f"Integrity not complete: {ident}")
        require(re.fullmatch(r"\d{4}-\d{2}-\d{2}", doc["legal_checked_at"]), f"Invalid legal date: {ident}")
        date.fromisoformat(doc["legal_checked_at"])
        require(https_url(doc["source_url"]), f"Invalid official source: {ident}")
        rel = doc["path"]
        require(rel == f"documents/{ident}.md", f"Noncanonical document path: {rel}")
        require(rel not in expected, f"Duplicate file: {rel}")
        content = checked_file(lib, rel, doc["sha256"]).decode("utf-8")
        expected.add(rel)
        assets = doc.get("assets", [])
        require(isinstance(assets, list), f"Invalid asset list: {ident}")
        allowed = {rel}
        for asset in assets:
            require(isinstance(asset, dict) and set(asset) == ASSET_FIELDS and all(isinstance(v, str) and v.strip() for v in asset.values()), "Invalid asset fields")
            p = asset["path"]
            require(re.fullmatch(r"documents/" + re.escape(ident) + r"/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(?:png|jpe?g|pdf)", p), f"Invalid asset path: {p}")
            require(p not in expected, f"Duplicate asset: {p}")
            checked_file(lib, p, asset["sha256"])
            allowed.add(p)
            expected.add(p)
        check_markdown(content, rel, allowed)
    actual = set()
    for p in lib.rglob("*"):
        require(not p.is_symlink(), f"Symlink in library: {p.relative_to(lib)}")
        if p.is_file():
            actual.add(p.relative_to(lib).as_posix())
    require(actual == expected | BASE_FILES, "Unregistered or missing file in public library")
    return catalog["documents"]

def render_index(docs):
    def safe(s):
        return s.replace("|", "&#124;").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;").replace("[","&#91;").replace("]","&#93;")
    rows = ["# Catalogul ArhCodex", "", f"Documente normative publicate: {len(docs)}", "", "| ID | Titlu | Categorie | Ediție | Statut juridic | Integritate | Document |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for doc in sorted(docs, key=lambda x: x["id"]):
        rows.append("| " + " | ".join(safe(doc[k]) for k in ("id","title","category","edition","legal_status","integrity")) + f" | [Deschide]({doc['path']}) |")
    rows += ["", "## Referințe oficiale", "", "[Catalogul separat de referințe](../REFERENCES.md). Referințele externe nu fac parte din corpusul normativ.", "", "## Verificare tehnică", "", "[Document sintetic de acces](ACCESS-CHECK.md), fără valoare normativă.", ""]
    return "\n".join(rows)

if __name__ == "__main__":
    import sys
    docs = validate(ROOT)
    index = ROOT / "library" / "INDEX.md"
    content = render_index(docs)
    if "--write-index" in sys.argv:
        index.write_text(content, encoding="utf-8")
    else:
        require(index.read_text(encoding="utf-8") == content, "Index out of sync")
    print(f"PASS: {len(docs)} approved documents; synchronized catalog")
