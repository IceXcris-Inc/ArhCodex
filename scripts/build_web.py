"""Build only the validated public site, never upload or deploy it."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import re
import zipfile

from html import escape
from markdown_it import MarkdownIt
from check_public import FormattingHTML, https_url, ROOT, BASE_FILES, validate, render_index, require

SITE = {
    "index.html", "catalog.html", "access.html", "methodology.html",
    "privacy.html", "references.html", "support.html", "terms.html",
    "README.md", "METHODOLOGY.md", "PRIVACY.md", "REFERENCES.md",
    "SUPPORT.md", "TERMS.md", "references.json",
    "assets/brand.svg", "assets/mark.svg", "assets/site.css", "assets/site.js",
}

# High-confidence credential signatures only; scan bytes without logging matches.
# ponytail: not an exhaustive secret detector (encoded or compressed content,
# arbitrary passwords and new token formats require separate review).
CREDENTIAL = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
    rb"|(?<![A-Za-z0-9_])(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}"
    rb"|(?:AKIA|ASIA)[A-Z0-9]{16}|sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,})(?![A-Za-z0-9_-])"
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

# Only emit canonical inert tags, even if the validator and browser disagree
# about where an HTML token ends. Keep entities and escape every other '<'.
TAG = re.compile(
    r'</?(?:' + '|'.join(sorted(FormattingHTML.TAGS)) + r') */?>'
    r'|<t[dh](?: (?:rowspan|colspan)="[1-9][0-9]*")+>'
    r'|<span class="arhcodex-list-label">|<col width="[1-9][0-9]{0,3}" */?>|<'
)

def formatting(tokens, index, options, env):
    return TAG.sub(lambda m: "&lt;" if m[0] == "<" else m[0], tokens[index].content)

def reading_page(doc, data):
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    md.renderer.rules["html_block"] = md.renderer.rules["html_inline"] = formatting
    assets = {a["path"].removeprefix("documents/") for a in doc.get("assets", [])}
    tokens = md.parse(data.decode("utf-8"))
    for block in tokens:
        for token in block.children or []:
            if token.type == "image":
                require(token.attrGet("src") in assets, f"Unexpected image in {doc['id']}")
            elif token.type == "link_open":
                href = token.attrGet("href")
                require(https_url(href) or href.startswith("#") or href in assets,
                        f"Unexpected link in {doc['id']}")
    body = md.renderer.render(tokens, md.options, {})
    d = {k: escape(v) for k, v in doc.items() if isinstance(v, str)}
    return f"""<!doctype html>
<html lang="ro"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'">
<title>{d['id']} – {d['title']}</title>
<style>
body{{max-width:76ch;margin:auto;padding:1rem;font:1.1rem/1.6 system-ui;overflow-wrap:anywhere}}
img{{max-width:100%;height:auto}} table,pre{{display:block;overflow:auto;border-collapse:collapse}}
td,th{{border:1px solid #888;padding:.35rem;vertical-align:top}}
</style></head><body>
<nav><a href="../../catalog.html">Catalog</a> · <a href="{d['id']}.md">Markdown original</a> · <a href="{d['source_url']}">Sursa oficială</a></nav>
<p>{d['id']} · Ediție: {d['edition']} · Statut juridic: {d['legal_status']} ({d['legal_checked_at']}) · Integritate: {d['integrity']}</p>
<main>{body}</main></body></html>
""".encode()

def add_readers(files, docs):
    catalog = files["catalog.html"]
    for doc in docs:
        source = "library/" + doc["path"]
        page = source[:-3] + ".html"
        files[page] = reading_page(doc, files[source])
        original = f'<a href="{source}">Text</a>'.encode()
        require(catalog.count(original) == 1, f"Missing catalog entry: {source}")
        catalog = catalog.replace(original, f'<a href="{page}">Citește</a> · '.encode() + original)
    files["catalog.html"] = catalog
    for name, data in files.items():
        if name == "catalog.html" or name.startswith("library/") and name.endswith(".html"):
            require(CREDENTIAL.search(data) is None, f"Credential signature in public file: {name}")


def build(output):
    require(not output.is_symlink(), "Output symlink is forbidden")
    output = output.resolve()
    manifest = output.with_suffix(".manifest.json")
    require(output.suffix == ".zip" and not output.is_relative_to(ROOT),
            "Use a ZIP outside the source checkout")
    require(not output.exists() and not manifest.exists() and not manifest.is_symlink(),
            "Output already exists")
    docs = validate(ROOT)
    require((ROOT/"library/INDEX.md").read_text(encoding="utf-8") == render_index(docs),
            "Public index out of sync")
    for script in ("build_pages.py", "build_catalog_page.py", "build_references.py"):
        subprocess.run(["python3", str(ROOT/"scripts"/script), "--check"], check=True)
    names = SITE | {"library/"+p for p in BASE_FILES}
    for doc in docs:
        names.update("library/"+item["path"] for item in (doc, *doc.get("assets", [])))
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "-C", str(ROOT), "ls-tree", "-r", "-z", commit])
    tracked = {}
    for entry in tree.split(b"\0"):
        if entry:
            meta, name = entry.split(b"\t", 1)
            mode, kind, oid = meta.decode().split()
            if kind == "blob" and mode in {"100644", "100755"}:
                tracked[name.decode()] = oid
    files = {}
    for name in sorted(names):
        path = ROOT/name
        require(path.is_file() and path.resolve().is_relative_to(ROOT)
                and all(not p.is_symlink() for p in (path, *path.parents) if p != ROOT.parent),
                f"Invalid site file: {name}")
        data = path.read_bytes()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(tracked.get(name) == blob, f"Source differs from committed revision: {name}")
        require(CREDENTIAL.search(data) is None, f"Credential signature in public file: {name}")
        files[name] = data
    add_readers(files, docs)
    files = dict(sorted(files.items()))
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    with manifest.open("x", encoding="utf-8") as f:
        json.dump({"source_commit": commit, "zip_sha256": sha(output.read_bytes()), "documents": len(docs),
                   "files": {name: sha(data) for name, data in files.items()}}, f, indent=2)
        f.write("\n")
    print(f"PASS: {len(docs)} approved documents, {len(files)} site files; "
          "credential signature scan clear (limited, not exhaustive)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    build(parser.parse_args().output)
