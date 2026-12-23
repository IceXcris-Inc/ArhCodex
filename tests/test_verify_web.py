import os
import subprocess
import textwrap
from unittest.mock import patch
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from scripts.verify_web import digest, verify


class StageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.stage = Path(tmp.name)
        self.archive = self.stage / "site.zip"

    def bundle(self, name="assets/page", mode=0o100644):
        with zipfile.ZipFile(self.archive, "w") as archive:
            entry = zipfile.ZipInfo(name)
            entry.external_attr = mode << 16
            archive.writestr(entry, b"page")
        return {name: hashlib.sha256(b"page").hexdigest()}

    def check(self, files, **changes):
        manifest = self.stage / "site.manifest.json"
        data = dict(files=files, source_commit="rev", zip_sha256=digest(self.archive))
        data.update(changes)
        manifest.write_text(json.dumps(data))
        verify(self.stage, "rev", digest(manifest))

    def test_valid(self):
        self.check(self.bundle())
        self.assertEqual((self.stage / "site/assets/page").read_bytes(), b"page")

    def test_invalid_archive_with_matching_digest(self):
        self.archive.write_bytes(b"invalid")
        with self.assertRaises(zipfile.BadZipFile):
            self.check({"page": "bad"})

    def test_unsafe_members(self):
        for name in ("../escape", "/absolute", "a/../../escape", r"..\escape"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Unsafe"):
                self.check(self.bundle(name))
        self.assertFalse((self.stage / "escape").exists())
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.check(self.bundle("link", 0o120777))

    def test_mismatch(self):
        files = self.bundle()
        for changes in (dict(source_commit="other"), dict(zip_sha256="bad")):
            with self.assertRaises(ValueError):
                self.check(files, **changes)
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.check({"other": "bad"})
        with self.assertRaisesRegex(ValueError, "Extracted"):
            self.check({"assets/page": "bad"})

    def test_duplicate(self):
        files = self.bundle()
        with zipfile.ZipFile(self.archive, "a") as archive:
            with self.assertWarns(UserWarning):
                archive.writestr("assets/page", b"page")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.check(files)
        self.assertFalse((self.stage / "site").exists())

    def test_limits_before_extraction(self):
        files = self.bundle()
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr("second", b"page")
        files["second"] = files["assets/page"]
        for limit, value, reason in (("MAX_MEMBERS", 1, "count"),
                                     ("MAX_MEMBER_BYTES", 3, "member size"),
                                     ("MAX_TOTAL_BYTES", 7, "total size")):
            with self.subTest(limit=limit), patch("scripts.verify_web." + limit, value):
                with self.assertRaisesRegex(ValueError, reason):
                    self.check(files)
                self.assertFalse((self.stage / "site").exists())

    def test_manifest_digest(self):
        (self.stage / "site.manifest.json").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "Manifest transfer"):
            verify(self.stage, "rev", "0" * 64)


class WorkflowTests(unittest.TestCase):
    workflow = (Path(__file__).resolve().parents[1] /
                ".github/workflows/hostinger.yml").read_text()

    def step(self, name):
        body = self.workflow.split("- name: " + name, 1)[1].split("        run: |", 1)[1]
        return textwrap.dedent(body.split("\n      - ", 1)[0])

    def test_no_sparse_checkout_on_shared_workspace(self):
        self.assertNotIn("sparse-checkout", self.workflow)

    def test_authorization(self):
        guard = ("if: github.repository == 'IceXcris-Inc/ArhCodex' && "
                 "github.actor == 'icexcris' && github.triggering_actor == 'icexcris' "
                 "&& github.ref == 'refs/heads/main'")
        self.assertEqual(self.workflow.count(guard), 2)
        script = r"""
gh() {
  case "$2" in
    */compare/*) echo "$COMPARE" ;;
    */actions/workflows/ci.yml) echo "$WORKFLOW" ;;
    */actions/workflows/42/runs\?*) echo "$RUNS" ;;
    *) return 1 ;;
  esac
}
""" + self.step("Require main ancestry and trusted CI")
        sha = "a" * 40
        path = ".github/workflows/ci.yml"
        run = dict(workflow_id=42, path=path, head_sha=sha, event="push",
                   head_branch="main", status="completed", conclusion="success")

        def allowed(base=sha, workflow_path=path, **changes):
            env = dict(os.environ, GITHUB_REPOSITORY="IceXcris-Inc/ArhCodex", REVISION=sha,
                       COMPARE=json.dumps({"merge_base_commit": {"sha": base}}),
                       WORKFLOW=json.dumps(dict(id=42, path=workflow_path)),
                       RUNS=json.dumps(dict(workflow_runs=[dict(run, **changes)])))
            return subprocess.run(["bash", "-c", script], env=env, capture_output=True).returncode == 0

        self.assertTrue(allowed())
        for key, value in dict(base="other", workflow_path="other", workflow_id=43,
                               path="other", head_sha="b" * 40, event="pull_request",
                               head_branch="topic", status="queued", conclusion="failure").items():
            with self.subTest(key=key):
                self.assertFalse(allowed(**{key: value}))

    def test_manifest_before_transfer(self):
        name = "Check manifest against build output"
        self.assertLess(self.workflow.index(name), self.workflow.index("stage=$(ssh"))
        self.assertIn("manifest_sha256: ${{ steps.manifest.outputs.sha256 }}", self.workflow)
        self.assertEqual(self.workflow.count("EXPECTED: ${{ needs.build.outputs.manifest_sha256 }}"), 2)
        self.assertIn("'$REVISION' '$EXPECTED'", self.workflow)
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "bundle"
            bundle.mkdir()
            manifest = bundle / "site.manifest.json"
            manifest.write_bytes(b"original")
            env = dict(os.environ, RUNNER_TEMP=tmp, EXPECTED=digest(manifest))
            command = ["bash", "-c", self.step(name)]
            subprocess.run(command, env=env, check=True)
            manifest.write_bytes(b"changed")
            self.assertNotEqual(subprocess.run(command, env=env).returncode, 0)
