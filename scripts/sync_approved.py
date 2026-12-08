"""Build a public candidate from separately reviewed, hash-bound export files.

No network, no credentials, no commits, no push. The approval manifest and
reviewed payload must remain outside the public checkout.
"""
import argparse
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from check_public import ROOT, FIELDS, HASH_RE, ID_RE, require, sha256, validate, render_index

def local_file(root, relative):
    require(isinstance(relative, str) and re.fullmatch(r"[A-Za-z0-9_./-]+", relative), "Invalid bundle path")
    require(not relative.startswith("/") and ".." not in relative.split("/"), "Bundle traversal")
    path = root / relative
    require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), "Missing or unsafe reviewed file")
    for parent in path.parents:
        if parent == root:
            break
        require(not parent.is_symlink(), "Symlink in reviewed bundle")
    return path

def source_bytes(repo, commit, path):
    require(re.fullmatch(r"[a-f0-9]{40}", commit), "Source must be a fixed commit SHA")
    require(re.fullmatch(r"[A-Za-z0-9_./-]+\.md", path) and not path.startswith("/") and ".." not in path.split("/"), "Invalid source path")
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"], check=True, capture_output=True).stdout

def build_candidate(public_root, source_repo, manifest_path, output):
    public_root = public_root.resolve()
    source_repo = source_repo.resolve()
    manifest_path = manifest_path.resolve()
    output = output.resolve()
    require(not manifest_path.is_relative_to(public_root), "Private approval manifest must stay outside public checkout")
    require(not source_repo.is_relative_to(public_root), "Private checkout must stay outside public checkout")
    require(not output.exists() and not output.is_relative_to(public_root) and not output.is_relative_to(source_repo), "Use a new, separate candidate directory")
    existing = {d["id"]: d for d in validate(public_root)}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(set(manifest) == {"schema_version", "entries"} and manifest["schema_version"] == 1 and isinstance(manifest["entries"], list), "Invalid private manifest")
    seen = set()
    with tempfile.TemporaryDirectory(prefix="arhcodex-candidate-", dir=output.parent) as temp:
        stage = Path(temp)
        shutil.copytree(public_root / "library", stage / "library")
        for entry in manifest["entries"]:
            require(set(entry) == {"source", "approval", "document", "files", "previous_sha256"}, "Invalid approval entry")
            src, approval, doc = entry["source"], entry["approval"], entry["document"]
            require(set(src) == {"commit", "path", "sha256"} and HASH_RE.fullmatch(src["sha256"]), "Invalid source provenance")
            require(sha256(source_bytes(source_repo, src["commit"], src["path"])) == src["sha256"], "Source revision/hash mismatch")
            require(set(approval) == {"decision", "reviewed_by", "reviewed_at", "scope"} and approval["decision"] == "approved" and approval["scope"] == "public_distribution" and all(isinstance(v,str) and v.strip() for v in approval.values()), "Missing explicit public distribution review")
            require(re.fullmatch(r"\d{4}-\d{2}-\d{2}", approval["reviewed_at"]), "Invalid review date")
            require(FIELDS <= doc.keys() <= FIELDS | {"assets"}, "Invalid public metadata fields")
            ident = doc["id"]
            require(ID_RE.fullmatch(ident) and ident not in seen, "Invalid or duplicate review entry")
            seen.add(ident)
            require(doc["redistribution"] == "approved" and doc["integrity"] == "complet", "Document not eligible")
            paths = {doc["path"]: doc["sha256"]}
            require(doc["path"] == f"documents/{ident}.md", "Noncanonical document path")
            for asset in doc.get("assets", []):
                path = asset["path"]
                require(re.fullmatch(r"documents/" + re.escape(ident) + r"/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(?:png|jpe?g|pdf)", path) and path not in paths, "Invalid reviewed asset")
                paths[path] = asset["sha256"]
            require(isinstance(entry["files"], dict) and set(entry["files"]) == set(paths), "Unreviewed or missing export file")
            old = existing.get(ident)
            require((old is None and entry["previous_sha256"] is None) or (old is not None and (old == doc or entry["previous_sha256"] == old["sha256"])), "Replacement requires explicit current public hash")
            if old:
                for asset in old.get("assets", []):
                    if asset["path"] not in paths:
                        (stage / "library" / asset["path"]).unlink()
            for rel, expected_hash in paths.items():
                data = local_file(manifest_path.parent, entry["files"][rel]).read_bytes()
                require(HASH_RE.fullmatch(expected_hash) and sha256(data) == expected_hash, "Reviewed payload hash mismatch")
                dest = stage / "library" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            existing[ident] = copy.deepcopy(doc)
        docs = sorted(existing.values(), key=lambda d: d["id"])
        (stage / "library" / "catalog.json").write_text(json.dumps({"schema_version":1,"documents":docs}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        (stage / "library" / "INDEX.md").write_text(render_index(docs), encoding="utf-8")
        require(validate(stage) == docs, "Candidate validation failed")
        # No private manifest, source checkout or review notes are copied.
        shutil.copytree(stage / "library", output)
    return docs

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New directory containing only the reviewed public library")
    args = parser.parse_args()
    docs = build_candidate(ROOT, args.source_repo, args.manifest, args.output)
    print(f"PASS: candidate with {len(docs)} reviewed documents. No commit or publication performed.")
