# ArhCodex România 2.0 Web Library Implementation Plan

> Use superpowers:executing-plans, TDD and independent QA.

Goal: move the existing static website to archcodex.icexcris.com without interrupting GitHub Pages or changing the approved corpus.

Architecture: keep the current HTML/CSS/JS and catalog. Generate a deterministic public-only ZIP and an external integrity manifest. Deploy only the reviewed artifact, never the repository checkout.

Constraints: FREE-FIRST, PAYG OFF, one writer, separate merge/deploy/distribution approvals. No private originals, secrets, additional dependencies or services. Hostinger policy and capacity must be verified before larger migration.

## F2.1 / F2.2
- [x] Add failing tests for the allowlisted site bundle, deterministic bytes and refusal of unregistered or modified library files.
- [x] Implement scripts/build_web.py using existing check_public and standard library.
- [ ] Produce the final ZIP plus SHA-256 manifest at the committed candidate revision. Local CI-equivalent checks passed (44 Python, 23 Node passed, 1 skipped).
- [ ] Independent review; explicit deploy approval; verify every uploaded byte against the manifest and confirm HTTP, MIME, links, search, mobile and rollback.
- [ ] Preserve GitHub Pages while new site is tested.

## F2.3 / F2.4
- [ ] Reuse existing CSS and accessible search; add document detail pages derived from catalog, with edition, legal status, source, integrity and approved assets.
- [ ] Keep Markdown source unchanged. Test escaping, invalid paths, missing assets and keyboard/mobile use.

## F2.5 / F2.6 / F2.7
- [ ] Use reviewed artifact and existing hosting transfer mechanism; no secrets in Git.
- [ ] Review open MCP PR #11 before changing base URL. Keep old endpoint until exact corpus parity, MCP tests and separate activation approval.
- [ ] Update canonical website URLs and old-site navigation after approval. Keep old raw document URLs until all consumers are migrated.
- [ ] Verify public status announcement against existing PR #28, avoid duplication.

## F3
- [ ] Verify actual Hostinger capacity and permitted library use; pilot only approved public documents. Private evidence and backup remain separate.
- [ ] Do not delete Git history or originals. Test restoration and SHA-256 parity before any storage migration.
