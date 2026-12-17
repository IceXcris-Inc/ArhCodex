"""Verify a build_web bundle in a fresh private staging directory."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import sys
import zipfile


MAX_MEMBERS = 2048
MAX_MEMBER_BYTES = 16 * 1024**2
MAX_TOTAL_BYTES = 256 * 1024**2
CHUNK = 128 * 1024


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(CHUNK), b""):
            result.update(chunk)
    return result.hexdigest()


def verify(stage, commit, manifest_hash):
    manifest = stage / "site.manifest.json"
    archive = stage / "site.zip"
    if digest(manifest) != manifest_hash:
        raise ValueError("Manifest transfer mismatch")
    data = json.loads(manifest.read_bytes())
    if data["source_commit"] != commit or digest(archive) != data["zip_sha256"]:
        raise ValueError("Wrong revision or ZIP digest")
    files = data["files"]
    root = stage / "site"
    with zipfile.ZipFile(archive) as bundle:
        entries = bundle.infolist()
        if len(entries) > MAX_MEMBERS:
            raise ValueError("ZIP member count exceeds limit")
        if any(entry.file_size > MAX_MEMBER_BYTES for entry in entries):
            raise ValueError("ZIP member size exceeds limit")
        if sum(entry.file_size for entry in entries) > MAX_TOTAL_BYTES:
            raise ValueError("ZIP total size exceeds limit")
        if not files or sorted(bundle.namelist()) != sorted(files):
            raise ValueError("Missing, extra or duplicate ZIP entries")
        for entry in entries:
            name = entry.filename
            if (entry.orig_filename != name or "\\" in name
                    or any(part in ("", ".", "..") for part in name.split("/"))
                    or not stat.S_ISREG(entry.external_attr >> 16)):
                raise ValueError("Unsafe ZIP entry")
        root.mkdir(mode=0o700)
        for name, expected in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(name) as source, path.open("xb") as output:
                shutil.copyfileobj(source, output, CHUNK)
            if digest(path) != expected:
                raise ValueError("Extracted file mismatch")
    print(f"Verified {len(files)} staged files")


if __name__ == "__main__":
    verify(Path.cwd(), *sys.argv[1:])
