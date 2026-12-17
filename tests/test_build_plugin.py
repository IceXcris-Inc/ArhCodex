import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from build_plugin import build, exact_chunks, sha, REF
from check_public import render_index

class BuildPluginTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"repo"
        self.root.mkdir()
        shutil.copytree(ROOT/"plugin-template", self.root/"plugin-template")
        self.lib=self.root/"library"
        (self.lib/"documents").mkdir(parents=True)
        self.raw=("## PDF p. 1 / pagina tipărită 1\n\n"
                  "Text normativ sintetic pentru test.\n"*10).encode()
        (self.lib/"documents/TEST-1.md").write_bytes(self.raw)
        self.doc={"id":"TEST-1","title":"Test sintetic","category":"Normative",
                  "domain":"Test","edition":"Sintetic","legal_status":"Test",
                  "legal_checked_at":"2026-12-08","integrity":"complet",
                  "path":"documents/TEST-1.md","sha256":sha(self.raw),
                  "source_url":"https://example.com/synthetic","redistribution":"approved",
                  "rights_evidence":"Synthetic fixture"}
        self.write_catalog()
        (self.lib/"ACCESS-CHECK.md").write_text("fără valoare normativă\n")
        self.git("init","-q")
        self.git("config","user.name","Test")
        self.git("config","user.email","test@example.invalid")
        self.commit()

    def git(self,*args):
        return subprocess.check_output(["git","-C",str(self.root),*args]).decode().strip()

    def commit(self):
        self.git("add",".")
        self.git("commit","-qm","fixture")
        self.head=self.git("rev-parse","HEAD")

    def write_catalog(self):
        (self.lib/"catalog.json").write_text(json.dumps({"schema_version":1,"documents":[self.doc]}))
        (self.lib/"INDEX.md").write_text(render_index([self.doc]))

    def run_build(self,name="test.zip",**kwargs):
        return build(self.root,self.head,None,Path(self.temp.name)/name,**kwargs)

    def test_exact_unicode_crlf_and_long_line(self):
        raw=("șțâ\r\n"+"x"*30000+"\n## PDF p. 3\n final").encode()
        parts=list(exact_chunks(raw,30))
        self.assertEqual(raw,b"".join(x[2] for x in parts))
        self.assertEqual(parts[0][0],1)
        self.assertTrue(all(a[1]+1==b[0] for a,b in zip(parts,parts[1:])))

    def test_reproducible_zip_and_exact_document(self):
        a=self.run_build("a.zip")
        b=self.run_build("b.zip")
        self.assertEqual(a["zip_sha256"],b["zip_sha256"])
        with zipfile.ZipFile(Path(self.temp.name)/"a.zip") as z:
            self.assertEqual(z.read(REF+"library/documents/TEST-1.md"),self.raw)
            m=json.loads(z.read(REF+"SNAPSHOT.json"))
            self.assertEqual(m["snapshot_commit"],self.head)
            self.assertEqual(b"".join(z.read(REF+x["path"]) for x in m["chunks"]["TEST-1"]),self.raw)
            self.assertEqual(json.loads(z.read("plugin.json"))["name"],"arhcodex")
            self.assertNotIn(".app.json",z.namelist())

    def test_default_version_and_manifest_parity(self):
        canonical=json.loads((self.root/"plugin-template/plugin.json").read_bytes())
        report=build(self.root,self.head,None,Path(self.temp.name)/"default.zip")
        self.assertEqual(report["version"],canonical["version"])
        with zipfile.ZipFile(Path(self.temp.name)/"default.zip") as z:
            a=json.loads(z.read("plugin.json"));b=json.loads(z.read(".codex-plugin/plugin.json"))
            self.assertEqual(a["extensions"]["com.openai"]["interface"],b["interface"])
            self.assertEqual(a["version"],b["version"])

    def test_version_below_canonical_floor_rejected(self):
        current=tuple(map(int,json.loads((self.root/"plugin-template/plugin.json").read_text())["version"].split(".")))
        lower=(f"{current[0]-1}.99.99", "0.99.99") + ((f"{current[0]}.{current[1]-1}.99",) if current[1] else ())
        for version in lower:
            with self.subTest(version=version), self.assertRaisesRegex(AssertionError,"below canonical release floor"):
                build(self.root,self.head,version,Path(self.temp.name)/"lower.zip")
        self.assertFalse((Path(self.temp.name)/"lower.zip").exists())

    def test_semver_non_ascii_digits_rejected(self):
        for version in ("2.3.2٣", "2.3.2９", "2.3.٢", "2.3.02"):
            with self.subTest(version=version), self.assertRaisesRegex(AssertionError,"numeric SemVer"):
                build(self.root,self.head,version,Path(self.temp.name)/"invalid.zip")
        self.assertFalse((Path(self.temp.name)/"invalid.zip").exists())

    def test_higher_version_uses_numeric_semver(self):
        major,minor,patch=map(int,json.loads((self.root/"plugin-template/plugin.json").read_text())["version"].split("."))
        higher=f"{major}.{minor}.{patch+10}"
        report=build(self.root,self.head,higher,Path(self.temp.name)/"higher.zip")
        self.assertEqual(report["version"],higher)

    def test_duplicate_source_manifest_rejected(self):
        path=self.root/"plugin-template/.codex-plugin/plugin.json"
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text("{}");self.commit()
        with self.assertRaisesRegex(AssertionError,"Unexpected template inventory"):self.run_build()

    def test_unapproved_rejected(self):
        self.doc["redistribution"]="pending";self.write_catalog();self.commit()
        with self.assertRaisesRegex(AssertionError,"Redistribution not approved"):self.run_build()

    def test_dirty_source_rejected_even_with_updated_catalog(self):
        self.raw+=b" changed"
        (self.lib/"documents/TEST-1.md").write_bytes(self.raw)
        self.doc["sha256"]=sha(self.raw);self.write_catalog()
        with self.assertRaisesRegex(AssertionError,"Source blob differs"):self.run_build()

    def test_extra_library_file_rejected(self):
        (self.lib/"unreviewed.md").write_text("unexpected")
        with self.assertRaisesRegex(AssertionError,"Unregistered"):self.run_build()

    def test_dirty_template_rejected(self):
        p=self.root/"plugin-template/skills/arhcodex-consult/SKILL.md"
        p.write_text(p.read_text()+"\nChanged\n")
        with self.assertRaisesRegex(AssertionError,"Source blob differs"):self.run_build()

    def test_budget_failure_leaves_no_archive(self):
        with self.assertRaisesRegex(AssertionError,"exceeds configured budget"):self.run_build(max_zip_bytes=100)
        self.assertFalse((Path(self.temp.name)/"test.zip").exists())
        self.assertFalse((Path(self.temp.name)/"test.zip.partial").exists())

    def test_private_test_identity(self):
        self.run_build(identity="archilex-public-alpha")
        with zipfile.ZipFile(Path(self.temp.name)/"test.zip") as z:
            self.assertEqual(json.loads(z.read("plugin.json"))["name"],"archilex-public-alpha")
            self.assertEqual(json.loads(z.read(".codex-plugin/plugin.json"))["name"],"archilex-public-alpha")

if __name__=="__main__":unittest.main()
