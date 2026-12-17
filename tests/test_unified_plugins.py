import json
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_unified_plugins import (SHARED, PROFILES, SKILLS, render, sync, files,
                                   validate_remote, validate_marketplace, write_zip, build_all, GROK_STABLE, grok_candidate)
from build_plugin import sha
from check_public import render_index


class UnifiedPluginTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'source'
        self.root.mkdir()
        for path in [SHARED, *(p[0] for p in PROFILES.values()), GROK_STABLE, '.cursor-plugin']:
            shutil.copytree(ROOT / path, self.root / path)

    def test_six_generated_skills_are_current(self):
        self.assertEqual(sync(self.root), 6)
        self.assertEqual(len(render(self.root)), 6)

    def test_shared_policy_is_identical_in_all_three_platforms(self):
        common = self.root / SHARED
        rendered = render(self.root)
        for skill in SKILLS:
            body = (common / f'{skill}.md').read_bytes().strip()
            for target, _ in PROFILES.values():
                content = rendered[f'{target}/skills/arhcodex-{skill}/SKILL.md']
                self.assertEqual(content.count(body), 1)
        ui = (common / 'learning-ui.md').read_bytes().strip()
        for target, _ in PROFILES.values():
            self.assertEqual(rendered[f'{target}/skills/arhcodex-learning/SKILL.md'].count(ui), 1)

    def test_core_change_detected_then_regenerated_everywhere(self):
        old = render(self.root)
        f = self.root / SHARED / 'consult.md'
        f.write_bytes(f.read_bytes() + b'\nSynthetic policy drift test.\n')
        with self.assertRaisesRegex(AssertionError, 'Generated skill drift'):
            sync(self.root)
        self.assertEqual(sync(self.root, write=True), 6)
        self.assertEqual(sync(self.root), 6)
        new = render(self.root)
        self.assertEqual({p for p in old if old[p] != new[p]},
                         {f'{p[0]}/skills/arhcodex-consult/SKILL.md' for p in PROFILES.values()})

    def test_manual_generated_edit_fails_closed(self):
        path = self.root / 'plugins/grok-candidate/skills/arhcodex-learning/SKILL.md'
        path.write_bytes(path.read_bytes() + b'\nManual edit\n')
        with self.assertRaisesRegex(AssertionError, 'Generated skill drift'):
            sync(self.root)

    def test_unknown_shared_file_rejected(self):
        (self.root / SHARED / 'unexpected.md').write_text('unexpected')
        with self.assertRaisesRegex(AssertionError, 'Unexpected shared source inventory'):
            render(self.root)

    def test_platform_access_change_rejected(self):
        path = self.root / SHARED / 'profiles.json'
        value = json.loads(path.read_bytes())
        value['chatgpt']['access'] = 'mcp'
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(AssertionError, 'Adapter root/access drift'):
            render(self.root)

    def test_symlink_rejected(self):
        path = self.root / SHARED / 'consult.md'
        path.unlink()
        path.symlink_to(ROOT / SHARED / 'consult.md')
        with self.assertRaisesRegex(AssertionError, 'Symlink'):
            render(self.root)

    def test_remote_inventory_and_endpoint(self):
        for platform in ['claude', 'grok']:
            pkg = files(self.root / PROFILES[platform][0]) if platform == 'claude' else grok_candidate(self.root)[0]
            self.assertEqual(len(pkg), 8 if platform == 'grok' else 7)
            self.assertRegex(validate_remote(platform, pkg), r'^\d+\.\d+\.\d+$')
            modified = dict(pkg, **{'extra.txt': b'unreviewed'})
            with self.assertRaisesRegex(AssertionError, 'Unexpected .* package inventory'):
                validate_remote(platform, modified)
            config = '.mcp.json' if platform == 'claude' else 'mcp.json'
            value = json.loads(pkg[config])
            value['mcpServers']['arhcodex']['url'] = 'https://example.invalid/mcp'
            pkg[config] = json.dumps(value).encode()
            with self.assertRaisesRegex(AssertionError, 'Unexpected MCP transport or endpoint'):
                validate_remote(platform, pkg)

    def test_marketplace_version_parity(self):
        pkg = files(self.root / 'plugins/grok')
        version = validate_remote('grok', pkg)
        validate_marketplace(self.root, version)
        with self.assertRaisesRegex(AssertionError, 'Marketplace identity/source/version drift'):
            validate_marketplace(self.root, '0.0.0')

    def test_grok_candidate_does_not_change_installed_marketplace_payload(self):
        stable = files(self.root / GROK_STABLE)
        market = (self.root / '.cursor-plugin/marketplace.json').read_bytes()
        profile_path = self.root / SHARED / 'profiles.json'
        profile = json.loads(profile_path.read_bytes())
        stable_version = json.loads(stable['plugin.json'])['version']
        major, minor, patch = map(int, stable_version.split('.'))
        profile['grok']['candidate_version'] = f'{major}.{minor}.{patch+1}'
        profile_path.write_text(json.dumps(profile))
        core = self.root / SHARED / 'learning.md'
        core.write_bytes(core.read_bytes() + b'\nSynthetic candidate change.\n')
        sync(self.root, write=True)
        self.assertEqual(stable, files(self.root / GROK_STABLE))
        self.assertEqual(market, (self.root / '.cursor-plugin/marketplace.json').read_bytes())
        pkg, version, stable_version = grok_candidate(self.root)
        self.assertNotEqual(pkg['skills/arhcodex-learning/SKILL.md'], stable['skills/arhcodex-learning/SKILL.md'])
        self.assertEqual(json.loads(pkg['plugin.json'])['version'], version)
        self.assertEqual(json.loads(stable['plugin.json'])['version'], stable_version)
        self.assertGreater(tuple(map(int,version.split('.'))), tuple(map(int,stable_version.split('.'))))
        validate_marketplace(self.root, stable_version)

    def test_grok_overlay_version_and_promotion_guards(self):
        stable = files(self.root / GROK_STABLE)
        overlay = files(self.root / PROFILES['grok'][0])
        profile = json.loads((self.root / SHARED / 'profiles.json').read_bytes())['grok']
        version = json.loads(stable['plugin.json'])['version']
        with self.assertRaisesRegex(AssertionError, 'below stable floor'):
            grok_candidate(self.root, stable=stable, candidate=overlay, profile={**profile, 'candidate_version': '0.0.0'})
        with self.assertRaisesRegex(AssertionError, 'overlay inventory'):
            grok_candidate(self.root, stable=stable, candidate={**overlay, 'extra.txt': b'bad'}, profile=profile)
        identical = {path: stable[path] for path in overlay}
        equal_profile = {**profile, 'candidate_version': version}
        pkg, candidate_version, stable_version = grok_candidate(self.root, stable=stable, candidate=identical, profile=equal_profile)
        self.assertEqual(pkg, stable)
        self.assertEqual(candidate_version, stable_version)
        changed = dict(identical)
        changed['README.md'] += b'\nSynthetic change after promotion.\n'
        with self.assertRaisesRegex(AssertionError, 'Same Grok version'):
            grok_candidate(self.root, stable=stable, candidate=changed, profile=equal_profile)

    def test_remote_manifest_and_mcp_reject_unexpected_fields(self):
        for platform in ['claude', 'grok']:
            pkg = files(self.root / PROFILES[platform][0]) if platform == 'claude' else grok_candidate(self.root)[0]
            for path, key in [(('.claude-plugin/plugin.json' if platform == 'claude' else 'plugin.json'), 'hooks'), (('.mcp.json' if platform == 'claude' else 'mcp.json'), 'credentials')]:
                modified = dict(pkg)
                value = json.loads(modified[path])
                value[key] = {}
                modified[path] = json.dumps(value).encode()
                with self.assertRaisesRegex(AssertionError, 'Unexpected .* fields'):
                    validate_remote(platform, modified)

    def test_grok_native_manifest_drift(self):
        pkg = files(self.root / GROK_STABLE)
        native = json.loads(pkg['.grok-plugin/plugin.json'])
        native['mcpServers'] = './other.json'
        pkg['.grok-plugin/plugin.json'] = json.dumps(native).encode()
        with self.assertRaisesRegex(AssertionError, 'Grok native manifest drift'):
            validate_remote('grok', pkg)

    def test_remote_zip_deterministic_exact_bytes(self):
        for platform in ['claude', 'grok']:
            pkg = files(self.root / PROFILES[platform][0]) if platform == 'claude' else grok_candidate(self.root)[0]
            a = self.root.parent / f'{platform}-a.zip'
            b = self.root.parent / f'{platform}-b.zip'
            x, y = write_zip(a, pkg), write_zip(b, pkg)
            self.assertEqual(x['zip_sha256'], y['zip_sha256'])
            with zipfile.ZipFile(a) as z:
                self.assertEqual({n: z.read(n) for n in z.namelist()}, pkg)
            with self.assertRaisesRegex(AssertionError, 'Output already exists'):
                write_zip(a, pkg)

    def synthetic_commit(self):
        lib = self.root / 'library'
        (lib / 'documents').mkdir(parents=True)
        raw = '## PDF p. 1 / pagina tipărită 1\n\nText normativ sintetic.\n'.encode()
        (lib / 'documents/TEST-1.md').write_bytes(raw)
        doc = {'id': 'TEST-1', 'title': 'Test sintetic', 'category': 'Normative', 'domain': 'Test',
               'edition': 'Sintetic', 'legal_status': 'Test', 'legal_checked_at': '2026-12-08',
               'integrity': 'complet', 'path': 'documents/TEST-1.md', 'sha256': sha(raw),
               'source_url': 'https://example.com/synthetic', 'redistribution': 'approved',
               'rights_evidence': 'Synthetic fixture'}
        (lib / 'catalog.json').write_text(json.dumps({'schema_version': 1, 'documents': [doc]}))
        (lib / 'INDEX.md').write_text(render_index([doc]))
        (lib / 'ACCESS-CHECK.md').write_text('fără valoare normativă\n')
        def git(*args):
            return subprocess.check_output(['git', '-C', str(self.root), *args]).decode().strip()
        git('init', '-q')
        git('config', 'user.name', 'Test')
        git('config', 'user.email', 'test@example.invalid')
        git('add', '.')
        git('commit', '-qm', 'fixture')
        return git('rev-parse', 'HEAD')

    def test_all_three_packages_deterministic_from_fixed_commit(self):
        head = self.synthetic_commit()
        a, b = self.root.parent / 'all-a', self.root.parent / 'all-b'
        x, y = build_all(self.root, head, a), build_all(self.root, head, b)
        self.assertEqual(x, y)
        self.assertEqual(set(x['packages']), set(PROFILES))
        self.assertEqual(x['publication'], 'candidate_only')
        self.assertEqual(set(p.name for p in a.iterdir()), {'arhcodex-chatgpt.zip', 'arhcodex-claude.zip', 'arhcodex-grok.zip', 'report.json'})
        for platform in PROFILES:
            self.assertEqual((a / f'arhcodex-{platform}.zip').read_bytes(), (b / f'arhcodex-{platform}.zip').read_bytes())

    def test_failed_build_leaves_no_candidate_directory(self):
        head = self.synthetic_commit()
        # The existing ChatGPT builder rejects a dirty library even when the shared mirrors are valid.
        p = self.root / 'library/documents/TEST-1.md'
        p.write_bytes(p.read_bytes() + b'changed')
        out = self.root.parent / 'failed'
        with self.assertRaises(AssertionError):
            build_all(self.root, head, out)
        self.assertFalse(out.exists())
        self.assertFalse(list(self.root.parent.glob('.arhcodex-build-*')))

    def test_platform_boundaries_not_collapsed(self):
        rendered = render(self.root)
        chat = rendered['plugin-template/skills/arhcodex-consult/SKILL.md'].decode()
        self.assertIn('references/SNAPSHOT.json', chat)
        self.assertIn('fără GitHub conectat, credențiale, MCP sau API plătite', chat)
        for target in ['plugins/claude', 'plugins/grok-candidate']:
            skill = rendered[f'{target}/skills/arhcodex-consult/SKILL.md'].decode()
            self.assertIn('read_document', skill)
            self.assertIn('Nu deschide și nu analiza astfel de fișiere', skill)
        self.assertIn('În Grok Build folosește Canvas nativ', rendered['plugins/grok-candidate/skills/arhcodex-learning/SKILL.md'].decode())
        self.assertIn('Nu pretinde disponibilitatea', rendered['plugins/claude/skills/arhcodex-learning/SKILL.md'].decode())


if __name__ == '__main__':
    unittest.main()
