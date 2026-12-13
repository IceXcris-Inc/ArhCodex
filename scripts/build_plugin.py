#!/usr/bin/env python3
"""Deterministic, local-only build of the skills-only public ArhCodex plugin."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import zipfile

from check_public import ROOT, BASE_FILES, validate, render_index, require

REF = "skills/arhcodex-consult/references/"
TEMPLATE = {
    "plugin.json",
    "assets/logo.png", "assets/icon.png",
    "skills/arhcodex-consult/SKILL.md", "skills/arhcodex-learning/SKILL.md",
}
PUBLIC_IDENTITY = "arhcodex"
TEST_IDENTITY = "archilex-public-alpha"
def sha(data):
    return hashlib.sha256(data).hexdigest()
def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])
def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

def verify_git_files(root, commit, prefix, files):
    tree = {}
    for entry in git(root, "ls-tree", "-r", "-z", commit, "--", prefix).split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        require(kind == "blob" and mode in {"100644","100755"}, "Unexpected Git object")
        tree[name.decode().removeprefix(prefix+"/")] = oid
    require(set(tree) == set(files), f"{prefix} differs from fixed Git revision")
    for path, data in files.items():
        require(blob_sha(data) == tree[path], f"Source blob differs: {prefix}/{path}")

def verified_library(root, commit):
    require(re.fullmatch(r"[a-f0-9]{40}", commit), "Source must be a full Git commit")
    require(git(root, "rev-parse", "--verify", commit + "^{commit}").decode().strip() == commit, "Source revision missing")
    docs = validate(root)
    lib = root / "library"
    require((lib / "INDEX.md").read_text(encoding="utf-8") == render_index(docs), "Public index out of sync")
    require(bool(docs), "No approved normative documents")
    files = {p.relative_to(lib).as_posix():p.read_bytes() for p in lib.rglob("*") if p.is_file()}
    verify_git_files(root, commit, "library", files)
    for path, data in files.items():
        require(not path.lower().endswith(".pdf"), f"Original PDF not supported in plugin bundle: {path}")
        if path.endswith((".md", ".json")):
            require(b"icexcris-inc/archilex-ro" not in data.lower(), f"Private reference: {path}")
    checked_date = git(root, "show", "-s", "--format=%cs", commit).decode().strip()
    date.fromisoformat(checked_date)
    return docs, files, checked_date

def exact_chunks(raw, max_bytes=26000):
    """Preserve every source byte; prefer breaks at page or article headings."""
    lines = raw.decode("utf-8").splitlines(keepends=True)
    require(bool(lines), "Empty document")
    require(b"".join(l.encode() for l in lines) == raw, "Non-reversible source decoding")
    preferred = [i for i,l in enumerate(lines) if i and re.match(r"^## PDF p\. |^### Pagina tipărită |^Articolul\s+\d+", l)]
    start = 0
    while start < len(lines):
        end, size = start, 0
        while end < len(lines):
            n = len(lines[end].encode())
            if end > start and size+n > max_bytes:
                break
            size += n
            end += 1
        if end < len(lines):
            breaks = [i for i in preferred if start+5 <= i <= end]
            if breaks:
                end = breaks[-1]
        yield start+1, end, "".join(lines[start:end]).encode()
        start = end

def build(root, commit, version, output, identity=PUBLIC_IDENTITY, max_zip_bytes=None):
    root, output = root.resolve(), output.resolve()
    require(identity in {PUBLIC_IDENTITY, TEST_IDENTITY}, "Unknown plugin identity")
    require(not output.exists() and not output.is_relative_to(root), "Use a new ZIP outside the source checkout")
    docs, library, checked_date = verified_library(root, commit)
    template = root/"plugin-template"
    require(all(not p.is_symlink() for p in template.rglob("*")), "Symlink in template")
    pkg = {p.relative_to(template).as_posix():p.read_bytes() for p in template.rglob("*") if p.is_file()}
    require(set(pkg) == TEMPLATE, "Unexpected template inventory")
    verify_git_files(root, commit, "plugin-template", pkg)
    for path, minimum in [("assets/logo.png",256), ("assets/icon.png",48)]:
        data = pkg[path]
        require(data.startswith(b"\x89PNG\r\n\x1a\n") and len(data)<=5*1024*1024, "Invalid icon")
        w,h = struct.unpack(">II", data[16:24])
        require(w==h and w>=minimum, "Invalid icon dimensions")
    primary=json.loads(pkg["plugin.json"])
    canonical_version = primary["version"]
    version = canonical_version if version is None else version
    def semver(value):
        require(isinstance(value, str) and re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", value), "Use numeric SemVer x.y.z")
        return tuple(map(int, value.split(".")))
    require(semver(version) >= semver(canonical_version), "Candidate version below canonical release floor")
    ext=primary["extensions"]["com.openai"]
    ui=ext["interface"]
    require(primary["name"]==PUBLIC_IDENTITY and "apps" not in primary and "apps" not in ext, "Invalid template identity or app binding")
    require(len(ui["displayName"])<=30 and len(ui["shortDescription"])<=30, "Listing text too long")
    require(all(ui[k].startswith("https://") for k in ("websiteURL","supportURL","privacyPolicyURL","termsOfServiceURL")), "Invalid listing URL")
    require(all(ui[k].removeprefix("./") in TEMPLATE for k in ("logo","composerIcon")), "Missing icon")
    primary["name"],primary["version"]=identity,version
    ext["publication"]["release_notes"] = f"Corpus public ArhCodex: {len(docs)} acte, revizia {commit}, ediția {checked_date}. Consultare și învățare din biblioteca inclusă; fără conexiune GitHub obligatorie."
    pkg["plugin.json"]=json_bytes(primary)
    pkg[".codex-plugin/plugin.json"]=json_bytes({
        "interface":ui, "name":identity, "version":version, "description":primary["description"],
        "author":primary["author"], "keywords":[], "homepage":primary["homepage"],
        "repository":primary["repository"], "skills":"./skills",
    })
    pkg.update({REF+"library/"+p:b for p,b in library.items()})
    graphic_count=sum(len(d.get("assets",[])) for d in docs)
    chunk_map, navigation = {}, {}
    idx=["# ArhCodex: catalogul inclus",f"Revizia publică: `{commit}`. Ediție: {checked_date}. {len(docs)} acte, {graphic_count} active grafice.",
         "Catalogul este o copie a corpusului public verificat, nu o verificare juridică în timp real. Consultă library/catalog.json și SNAPSHOT.json.", ""]
    for d in docs:
        ident=d["id"]
        raw=library[d["path"]]
        records=[]; nav=[f"# {ident}: repertoar de navigare",f"Ediția: {d['edition']}",f"SHA-256: `{d['sha256']}`","Index derivat; citește textul efectiv și fragmentele adiacente când o cerință continuă.",""]
        for i,(first,last,part) in enumerate(exact_chunks(raw),1):
            path=f"chunks/{ident}/{i:03}.md";pkg[REF+path]=part
            records.append({"path":path,"first_line":first,"last_line":last,"sha256":sha(part),"bytes":len(part)})
            nav.append(f"## {path} | linii {first}–{last}")
            for j,line in enumerate(part.decode().splitlines(),first):
                if re.match(r"^(?:#{1,6}\s+|Articolul\s+\d+|Capitolul\s+|Secțiunea\s+|\d+(?:\.\d+){1,6}\.?\s+)",line,re.I):
                    nav.append(f"- L{j}: {line[:160]}")
            nav.append("")
        require(b"".join(pkg[REF+x["path"]] for x in records)==raw,"Chunk reconstruction mismatch")
        chunk_map[ident]=records;navigation[ident]=f"navigation/{ident}.md"
        pkg[REF+navigation[ident]]="\n".join(nav).encode()
        idx.extend([f"## {ident}: {d['title']}",f"- Domeniu: {d['domain']}",f"- Ediție: {d['edition']}",f"- Statut documentar: {d['legal_status']} (verificat la {d['legal_checked_at']})",f"- Navigare: `{navigation[ident]}`",f"- Text integral: `library/{d['path']}`",f"- Sursă oficială: {d['source_url']}",f"- Fișier public fix: https://raw.githubusercontent.com/IceXcris-Inc/ArhCodex/{commit}/library/{d['path']}",f"- Fragmente exacte: {len(records)}; active grafice: {len(d.get('assets',[]))}.",""])
    meta={"schema_version":1,"snapshot_commit":commit,"snapshot_date":checked_date,"catalog_sha256":sha(library["catalog.json"]),"document_count":len(docs),"graphic_count":graphic_count,"source_library_files":[{"path":"library/"+p,"sha256":sha(b),"bytes":len(b)} for p,b in sorted(library.items())],"chunks":chunk_map,"navigation":navigation,"notes":"Exact public bytes, fixed revision; no live legal verification."}
    pkg[REF+"SNAPSHOT.json"]=json_bytes(meta)
    pkg[REF+"CATALOG.md"]=("\n".join(idx)+"\n").encode()
    marker=f"ACDX-SNAPSHOT-{len(docs)}-{commit[:8].upper()}-{meta['catalog_sha256'][:4].upper()}"
    pkg[REF+"RUNTIME-CHECK.md"]=f"# ArhCodex runtime check\n\nSynthetic non-normative access test.\n\nCode: {marker}\n".encode()
    require(all(b"icexcris-inc/archilex-ro" not in b.lower() for p,b in pkg.items() if p.endswith((".md",".json"))),"Private reference in package")
    output.parent.mkdir(parents=True,exist_ok=True)
    partial=output.with_suffix(output.suffix+".partial")
    require(not partial.exists(),"Partial output already exists")
    try:
        with zipfile.ZipFile(partial,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for path,data in sorted(pkg.items()):
                info=zipfile.ZipInfo(path,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=0o100644<<16
                z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        with zipfile.ZipFile(partial) as z:
            require(z.testzip() is None and len(z.namelist())==len(pkg) and set(z.namelist())==set(pkg),"Invalid ZIP inventory")
            require(all(z.read(p)==b for p,b in pkg.items()),"ZIP byte mismatch")
        size=partial.stat().st_size
        require(max_zip_bytes is None or size<=max_zip_bytes,f"ZIP {size} bytes exceeds configured budget {max_zip_bytes}; no document or graphic omitted")
        partial.rename(output)
    finally:
        if partial.exists():partial.unlink()
    return {"version":version,"identity":identity,"public_commit":commit,"snapshot_date":checked_date,"documents":len(docs),"graphics":graphic_count,"chunks":sum(map(len,chunk_map.values())),"library_files_verified":len(library),"package_files":len(pkg),"zip_bytes":size,"zip_sha256":sha(output.read_bytes()),"catalog_sha256":meta["catalog_sha256"],"generator_sha256":sha(Path(__file__).read_bytes()),"publication":"candidate_only"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--commit")
    parser.add_argument("--version",help="Explicit candidate version; default is the canonical template version")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--identity",choices=[PUBLIC_IDENTITY,TEST_IDENTITY],default=PUBLIC_IDENTITY)
    parser.add_argument("--max-zip-bytes",type=int)
    args=parser.parse_args()
    commit=args.commit or git(args.root,"rev-parse","HEAD").decode().strip()
    report=build(args.root,commit,args.version,args.output,args.identity,args.max_zip_bytes)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
