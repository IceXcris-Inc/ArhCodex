"""Structural gate for the public library. Editorial and legal review remain human decisions."""
import hashlib
import json
from datetime import date
from html.parser import HTMLParser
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

class FormattingHTML(HTMLParser):
    """Allow only inert formatting; parse attributes rather than scanning tag text."""
    TAGS = {"br", "sup", "sub", "table", "thead", "tbody", "tfoot", "tr", "td", "th", "colgroup", "col",
            "p", "strong", "em", "b", "i", "ul", "ol", "li", "blockquote", "code", "pre", "hr",
            "div", "span", "h2", "h3", "h4"}

    def __init__(self, rel):
        super().__init__(convert_charrefs=False)
        self.rel = rel

    def handle_starttag(self, tag, attrs):
        require(tag in self.TAGS, f"Active or unreviewable HTML: {self.rel}: {tag}")
        names = set()
        for name, value in attrs:
            numeric_span = (tag in {"td", "th"} and name in {"rowspan", "colspan"}
                            and value is not None and re.fullmatch(r"[1-9][0-9]*", value))
            list_label = tag == "span" and name == "class" and value == "arhcodex-list-label"
            # Preserve approved archived table column widths; no style or URL attributes.
            column_width = (tag == "col" and name == "width" and value is not None
                            and re.fullmatch(r"[1-9][0-9]{0,3}", value))
            require(name not in names and (numeric_span or list_label or column_width),
                    f"Active or unsupported HTML attribute: {self.rel}: {tag}.{name}")
            names.add(name)

    def handle_endtag(self, tag):
        require(tag in self.TAGS, f"Active or unreviewable HTML: {self.rel}: {tag}")

    def handle_decl(self, decl):
        raise AssertionError(f"Unsupported HTML declaration: {self.rel}")

    def handle_pi(self, data):
        raise AssertionError(f"Unsupported HTML instruction: {self.rel}")


def inline_links(text, rel):
    """Recognize nested inline labels and balanced destinations conservatively."""
    stack = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "[":
            stack.append(i)
        elif ch == "]" and stack:
            opening = stack.pop()
            if i + 1 < len(text) and text[i + 1] == "(":
                j, depth = i + 2, 1
                while j < len(text) and depth:
                    if text[j] == "\\":
                        j += 2
                        continue
                    if text[j] == "(":
                        depth += 1
                    elif text[j] == ")":
                        depth -= 1
                    j += 1
                require(depth == 0, f"Unclosed link: {rel}")
                image = opening > 0 and text[opening - 1] == "!"
                yield image, text[i + 2:j - 1]
                i = j
                continue
        i += 1


def check_markdown(text, rel, allowed):
    require("icexcris-inc/archilex-ro" not in text.lower(), f"Private repository reference: {rel}")
    # Reject reference definitions including escaped labels and block containers.
    require(not re.search(r"(?m)^[ \t]*(?:(?:>[ \t]*|(?:[-+*]|[0-9]{1,9}[.)])[ \t]+))*\[(?:\\[^\r\n]|[^\[\]\\]){1,999}\]:", text), f"Use explicit inline links: {rel}")
    # HTMLParser and browser HTML comment recovery differ; no declarations are needed.
    require(not re.search(r"<!|<\?", text), f"Unsupported HTML declaration: {rel}")
    # Escaped structural tags would be shown to readers as raw code.
    require(not re.search(r"&lt;/?(?:div|span|table|tr|td)>", text), f"Escaped HTML markup: {rel}")
    parser = FormattingHTML(rel)
    parser.feed(text)
    parser.close()
    for image, destination in inline_links(text, rel):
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
