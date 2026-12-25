"""Build only the validated public site, never upload or deploy it."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import re
import zipfile

from act_page import reading_page
from check_public import ROOT, BASE_FILES, validate, render_index, require

SITE = {
    "index.html", "catalog.html", "access.html", "methodology.html",
    "plugin.html", "privacy.html", "references.html", "support.html", "terms.html",
    "README.md", "METHODOLOGY.md", "PRIVACY.md", "REFERENCES.md",
    "SUPPORT.md", "TERMS.md", "references.json",
    "assets/brand.svg", "assets/mark.svg", "assets/site.css", "assets/site.js",
    "assets/act.css", "assets/act.js",
}

URL = "https://icexcris-inc.github.io/ArhCodex/"
INDEXED = ("", "catalog.html", "references.html", "methodology.html", "plugin.html")

# High-confidence credential signatures only; scan bytes without logging matches.
# ponytail: not an exhaustive secret detector (encoded or compressed content,
# arbitrary passwords and new token formats require separate review).
CREDENTIAL = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
    rb"|(?<![A-Za-z0-9_])(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}"
    rb"|(?:AKIA|ASIA)[A-Z0-9]{16}|sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,})(?![A-Za-z0-9_-])"
)

# Fields, names and folders that exist only in private working material.
# shortcut: finds copied private records and manifests, not reworded text; editorial approval stays necessary.
PRIVATE = re.compile(
    rb"^(?:ultima_verificare|cuvinte_cheie|integritate):"
    rb'|"(?:distribution|publication)_authorized"|"independent_qa"'
    rb"|ArhCodex-Admin|(?:publication-reviews|import-reviews|Publication-Candidates)/", re.M)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def add_readers(files, docs):
    catalog = files["catalog.html"]
    ids = {doc["id"] for doc in docs}
    for doc in docs:
        source = "library/" + doc["path"]
        page = f"acte/{doc['id']}/"
        files[page + "index.html"] = reading_page(doc, files[source], ids)
        original = f'<a href="{source}">Text</a>'.encode()
        require(catalog.count(original) == 1, f"Missing catalog entry: {source}")
        catalog = catalog.replace(original, f'<a href="{page}">Citește</a> · '.encode() + original)
    files["catalog.html"] = catalog
    pages = [*INDEXED, *(f"acte/{doc['id']}/" for doc in docs)]
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{URL}{page}</loc></url>\n" for page in pages) + "</urlset>\n").encode()
    for name, data in files.items():
        if name == "catalog.html" or name.startswith("acte/"):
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
    for name, data in files.items():
        require(PRIVATE.search(name.encode() + b"\n" + data) is None, f"Private working material in public file: {name}")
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
