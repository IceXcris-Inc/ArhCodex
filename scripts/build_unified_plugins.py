#!/usr/bin/env python3
"""Deterministic candidate-only builds from one policy core, with existing native adapters."""
import argparse
import json
from pathlib import Path
import re
import tempfile
import zipfile

from build_plugin import build, git, sha, verify_git_files, require, ROOT

SHARED = 'plugins/shared'
PROFILES = {'chatgpt': ('plugin-template', 'offline'), 'claude': ('plugins/claude', 'mcp'), 'grok': ('plugins/grok-candidate', 'mcp')}
CORE_FILES = {'profiles.json', 'consult.md', 'learning.md', 'learning-ui.md', 'offline-consult.md', 'offline-learning.md', 'mcp-consult.md', 'mcp-learning.md'}
SKILLS = ('consult', 'learning')
GROK_STABLE = 'plugins/grok'
GROK_CANDIDATE_FILES = {'README.md'} | {f'skills/arhcodex-{s}/SKILL.md' for s in SKILLS}
REMOTE = 'https://arhcodex-mcp.xcris22.workers.dev/mcp'
REMOTE_INVENTORY = {
    'claude': {'.claude-plugin/plugin.json', '.claude-plugin/icon.png', '.mcp.json', 'LICENSE', 'README.md'},
    'grok': {'.grok-plugin/plugin.json', 'plugin.json', 'mcp.json', 'LICENSE', 'README.md', 'assets/logo.svg'},
}


def files(root):
    require(root.is_dir() and not root.is_symlink(), f'Invalid source directory: {root}')
    require(all(not p.is_symlink() for p in root.rglob('*')), f'Symlink in {root}')
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def render(root):
    source = files(root / SHARED)
    require(set(source) == CORE_FILES, 'Unexpected shared source inventory')
    profiles = json.loads(source['profiles.json'])
    require(set(profiles) == set(PROFILES), 'Unexpected platform profiles')
    result = {}
    for platform, (target, access) in PROFILES.items():
        profile = profiles[platform]
        expected = {'root', 'access', 'headers', 'native'} | ({'candidate_version'} if platform == 'grok' else set())
        require(set(profile) == expected, 'Unexpected adapter fields')
        require(profile['root'] == target and profile['access'] == access, 'Adapter root/access drift')
        require(set(profile['headers']) == set(SKILLS), 'Missing skill header')
        for skill in SKILLS:
            header = profile['headers'][skill].strip()
            require(header.startswith('---\nname: arhcodex-' + skill + '\n') and '\n## ' not in header, 'Invalid skill header')
            parts = [header, source[f'{access}-{skill}.md'].decode().strip(), source[f'{skill}.md'].decode().strip()]
            if skill == 'learning':
                parts += [profile['native'].strip(), source['learning-ui.md'].decode().strip()]
            name = f'{target}/skills/arhcodex-{skill}/SKILL.md'
            result[name] = ('\n\n'.join(parts) + '\n').encode()
    return result


def sync(root, write=False):
    rendered = render(root)
    mismatches = []
    for path, data in rendered.items():
        target = root / path
        require(all(not (root / Path(*Path(path).parts[:i])).is_symlink() for i in range(1, len(Path(path).parts) + 1)), f'Symlink in output: {path}')
        if not target.is_file() or target.read_bytes() != data:
            mismatches.append(path)
            if write:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
    require(write or not mismatches, 'Generated skill drift: ' + ', '.join(mismatches))
    return len(rendered)


def grok_native_manifest(manifest):
    return {**{k: v for k, v in manifest.items() if k != '$schema'}, 'mcpServers': './mcp.json'}


def validate_remote(platform, pkg):
    expected = REMOTE_INVENTORY[platform] | {f'skills/arhcodex-{s}/SKILL.md' for s in SKILLS}
    require(set(pkg) == expected, f'Unexpected {platform} package inventory')
    manifest_path = '.claude-plugin/plugin.json' if platform == 'claude' else 'plugin.json'
    config_path = '.mcp.json' if platform == 'claude' else 'mcp.json'
    manifest = json.loads(pkg[manifest_path])
    require(manifest['name'] == 'arhcodex' and re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', manifest['version']), 'Invalid identity/version')
    allowed_manifest = ({'$schema', 'name', 'version', 'description', 'author', 'homepage', 'repository', 'license', 'keywords'} if platform == 'grok' else {'name', 'displayName', 'version', 'description', 'author', 'homepage', 'repository', 'license', 'keywords', 'documentationUrl', 'supportUrl', 'privacyPolicyUrl', 'termsOfServiceUrl', 'classification'})
    require(set(manifest) == allowed_manifest, f'Unexpected {platform} manifest fields')
    config = json.loads(pkg[config_path])
    expected_config = {'mcpServers'} | ({'$schema'} if platform == 'grok' else set())
    require(set(config) == expected_config, f'Unexpected {platform} MCP fields')
    server = config['mcpServers']
    require(set(server) == {'arhcodex'}, 'Unexpected MCP server')
    transport = 'http' if platform == 'claude' else 'streamable-http'
    require(server['arhcodex'] == {'type': transport, 'url': REMOTE}, 'Unexpected MCP transport or endpoint')
    if platform == 'grok':
        require(json.loads(pkg['.grok-plugin/plugin.json']) == grok_native_manifest(manifest), 'Grok native manifest drift')
        require(config['$schema'] == 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json', 'Grok MCP schema drift')
        require(manifest['$schema'] == 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json', 'Grok manifest schema drift')
    return manifest['version']


def grok_candidate(root, *, stable=None, candidate=None, profile=None):
    # The build passes exactly the byte maps that were verified against Git.
    if stable is None:
        stable = files(root / GROK_STABLE)
    stable_version = validate_remote('grok', stable)
    if candidate is None:
        candidate = files(root / PROFILES['grok'][0])
    require(set(candidate) == GROK_CANDIDATE_FILES, 'Unexpected Grok candidate overlay inventory')
    if profile is None:
        profile = json.loads((root / SHARED / 'profiles.json').read_bytes())['grok']
    version = profile['candidate_version']
    require(isinstance(version, str) and re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version), 'Invalid Grok candidate version')
    require(tuple(map(int, version.split('.'))) >= tuple(map(int, stable_version.split('.'))), 'Grok candidate below stable floor')
    pkg = {**stable, **candidate}
    manifest = json.loads(pkg['plugin.json'])
    manifest['version'] = version
    if version != stable_version:
        pkg['plugin.json'] = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode()
        pkg['.grok-plugin/plugin.json'] = (json.dumps(grok_native_manifest(manifest), ensure_ascii=False, indent=2) + '\n').encode()
    else:
        require(pkg == stable, 'Same Grok version must have identical package bytes; bump candidate version')
    return pkg, validate_remote('grok', pkg), stable_version


def validate_marketplace(root, grok_version):
    m = json.loads((root / '.cursor-plugin/marketplace.json').read_bytes())
    require(len(m['plugins']) == 1, 'Unexpected marketplace entries')
    entry = m['plugins'][0]
    require(entry['name'] == 'arhcodex' and entry['source'] == 'plugins/grok' and entry['version'] == grok_version, 'Marketplace identity/source/version drift')


def write_zip(output, pkg):
    require(not output.exists(), 'Output already exists')
    output.parent.mkdir(parents=True, exist_ok=True)
    partial = output.with_suffix('.zip.partial')
    require(not partial.exists(), 'Partial output already exists')
    try:
        with zipfile.ZipFile(partial, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for path, data in sorted(pkg.items()):
                info = zipfile.ZipInfo(path, (2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        with zipfile.ZipFile(partial) as z:
            require(z.testzip() is None and len(z.namelist()) == len(pkg) and set(z.namelist()) == set(pkg), 'Invalid ZIP inventory')
            require(all(z.read(p) == b for p, b in pkg.items()), 'ZIP byte mismatch')
        partial.rename(output)
    finally:
        if partial.exists():
            partial.unlink()
    return {'files': len(pkg), 'zip_bytes': output.stat().st_size, 'zip_sha256': sha(output.read_bytes())}


def build_all(root, commit, output):
    root, output = root.resolve(), output.resolve()
    require(re.fullmatch(r'[a-f0-9]{40}', commit), 'Source must be a full Git commit')
    require(git(root, 'rev-parse', '--verify', commit + '^{commit}').decode().strip() == commit, 'Source revision missing')
    require(not output.exists() and not output.is_relative_to(root), 'Use a new output directory outside source checkout')
    sync(root)
    shared = files(root / SHARED)
    verify_git_files(root, commit, SHARED, shared)
    target = PROFILES['claude'][0]
    pkg = files(root / target)
    verify_git_files(root, commit, target, pkg)
    remote = {'claude': (pkg, validate_remote('claude', pkg))}
    stable = files(root / GROK_STABLE)
    overlay = files(root / PROFILES['grok'][0])
    verify_git_files(root, commit, GROK_STABLE, stable)
    verify_git_files(root, commit, PROFILES['grok'][0], overlay)
    profile = json.loads(shared['profiles.json'])['grok']
    pkg, version, stable_version = grok_candidate(root, stable=stable, candidate=overlay, profile=profile)
    remote['grok'] = (pkg, version)
    validate_marketplace(root, stable_version)
    verify_git_files(root, commit, '.cursor-plugin', files(root / '.cursor-plugin'))
    output.parent.mkdir(parents=True, exist_ok=True)
    # All-or-nothing publication of the local candidate directory; no partial ZIP set.
    with tempfile.TemporaryDirectory(prefix='.arhcodex-build-', dir=output.parent) as temp:
        staging = Path(temp) / 'candidate'
        staging.mkdir()
        report = {'source_commit': commit, 'publication': 'candidate_only', 'grok_marketplace_stable_version': stable_version, 'packages': {}}
        report['packages']['chatgpt'] = build(root, commit, None, staging / 'arhcodex-chatgpt.zip')
        for platform, (pkg, version) in remote.items():
            report['packages'][platform] = {'version': version, **write_zip(staging / f'arhcodex-{platform}.zip', pkg)}
        (staging / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        require(not output.exists(), 'Output already exists')
        staging.rename(output)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--commit')
    p.add_argument('--output-dir', type=Path)
    p.add_argument('--write', action='store_true', help='Regenerate the six committed skill mirrors')
    p.add_argument('--check', action='store_true', help='Verify generated mirrors (default)')
    a = p.parse_args()
    require(not (a.write and (a.check or a.output_dir)), 'Use write separately from check/build')
    root = a.root.resolve()
    if a.output_dir:
        commit = a.commit or git(root, 'rev-parse', 'HEAD').decode().strip()
        print(json.dumps(build_all(root, commit, a.output_dir), ensure_ascii=False, indent=2))
    else:
        print(f'{sync(root, a.write)} generated skills verified' if not a.write else f'{sync(root, True)} generated skills written')


if __name__ == '__main__':
    main()
