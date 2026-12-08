import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from check_public import validate, sha256
from sync_approved import build_candidate

class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pub = self.root/"public"
        lib = self.pub/"library"
        lib.mkdir(parents=True)
        for name, content in {"INDEX.md":"","ACCESS-CHECK.md":"synthetic","catalog.json":'{"schema_version":1,"documents":[]}'}.items():
            (lib/name).write_text(content)
        self.src = self.root/"private"
        self.src.mkdir()
        (self.src/"fixture.md").write_text("private synthetic fixture")
        def git(*args):
            return subprocess.check_output(["git","-C",str(self.src),*args],stderr=subprocess.DEVNULL).decode().strip()
        git("init","-q")
        git("add","fixture.md")
        git("-c","user.name=Test","-c","user.email=test@example.invalid","commit","-qm","fixture")
        self.commit = git("rev-parse","HEAD")
        self.review = self.root/"review"
        self.review.mkdir()
        (self.review/"reviewed.md").write_text("public synthetic fixture")
        self.manifest = self.review/"manifest.json"
        doc = {"id":"TEST","title":"Synthetic fixture","category":"Test","domain":"Test","edition":"2026","legal_status":"test","legal_checked_at":"2026-12-08","integrity":"complet","path":"documents/TEST.md","sha256":sha256((self.review/"reviewed.md").read_bytes()),"source_url":"https://example.org/test","redistribution":"approved","rights_evidence":"Synthetic fixture, not a normative document"}
        self.entry = {"source":{"commit":self.commit,"path":"fixture.md","sha256":sha256((self.src/"fixture.md").read_bytes())},"approval":{"decision":"approved","reviewed_by":"test","reviewed_at":"2026-12-08","scope":"public_distribution"},"document":doc,"files":{"documents/TEST.md":"reviewed.md"},"previous_sha256":None}
    def run_sync(self):
        self.manifest.write_text(json.dumps({"schema_version":1,"entries":[self.entry]}))
        return build_candidate(self.pub,self.src,self.manifest,self.root/"candidate")
    def test_candidate(self):
        docs = self.run_sync()
        self.assertEqual(len(docs),1)
        self.assertEqual(validate(self.pub),[])
        self.assertEqual((self.root/"candidate"/"documents"/"TEST.md").read_text(),"public synthetic fixture")
        self.assertFalse((self.root/"candidate"/"manifest.json").exists())
    def test_stale_source(self):
        self.entry["source"]["sha256"]="0"*64
        with self.assertRaises(AssertionError):self.run_sync()
        self.assertFalse((self.root/"candidate").exists())
    def test_missing_review(self):
        self.entry["approval"]["decision"]="pending"
        with self.assertRaises(AssertionError):self.run_sync()
    def test_changed_payload(self):
        (self.review/"reviewed.md").write_text("changed")
        with self.assertRaises(AssertionError):self.run_sync()
    def test_private_link(self):
        p=self.review/"reviewed.md"
        p.write_text("[private](https://github.com/IceXcris-Inc/ArchiLex-RO)")
        self.entry["document"]["sha256"]=sha256(p.read_bytes())
        with self.assertRaises(AssertionError):self.run_sync()
    def test_missing_dependency(self):
        p=self.review/"reviewed.md"
        p.write_text("![figure](TEST/figure.png)")
        self.entry["document"]["sha256"]=sha256(p.read_bytes())
        with self.assertRaises(AssertionError):self.run_sync()
    def test_approved_asset(self):
        p=self.review/"reviewed.md"
        p.write_text("![figure](TEST/figure.png)")
        self.entry["document"]["sha256"]=sha256(p.read_bytes())
        (self.review/"figure.png").write_bytes(b"synthetic asset")
        rel="documents/TEST/figure.png"
        self.entry["document"]["assets"]=[{"path":rel,"sha256":sha256(b"synthetic asset"),"rights_evidence":"Synthetic fixture"}]
        self.entry["files"][rel]="figure.png"
        self.assertEqual(len(self.run_sync()),1)
        self.assertEqual((self.root/"candidate"/rel).read_bytes(),b"synthetic asset")
    def test_unapproved_extra_file(self):
        self.entry["files"]["documents/secret.md"]="reviewed.md"
        with self.assertRaises(AssertionError):self.run_sync()

if __name__ == "__main__":unittest.main()
