# ArhCodex România 2.0 Web Library Implementation Plan

> Use superpowers:executing-plans, TDD and independent QA.

Goal: move the existing static website to archcodex.icexcris.com without interrupting GitHub Pages or changing the approved corpus.

Architecture: keep the current HTML/CSS/JS and catalog. Generate a deterministic public-only ZIP and an external integrity manifest. Deploy only the reviewed artifact, never the repository checkout.

Constraints: FREE-FIRST, PAYG OFF, one writer, separate merge/deploy/distribution approvals. No private originals, secrets, additional services or runtime dependencies. Hostinger policy and capacity must be verified before larger migration.

## F2.1 / F2.2
- [x] Test exact whole-ZIP allowlist, deterministic bytes, committed source and manifest parity; reject existing ZIP/manifest, output inside checkout, dangling output/manifest symlinks, source symlinks, traversal, unregistered or modified library files, modified site blobs and unapproved documents. Exclude tracked non-site files.
- [x] Implement scripts/build_web.py using existing check_public and standard library. Scan every allowed file for high-confidence raw credential signatures before writing either output; report paths only, never matched secrets. This finite check is not proof of absence of all secrets (encoded, compressed or unrecognized content and arbitrary passwords still require review).
- [ ] Produce the final ZIP plus SHA-256 manifest at the committed candidate revision. Local CI-equivalent checks passed (44 Python, 23 Node passed, 1 skipped).
- [ ] Independent review; explicit deploy approval; verify every uploaded byte against the manifest and confirm HTTP, MIME, links, search, mobile and rollback.
- [ ] Keep GitHub Pages and the existing MCP endpoint live until Hostinger exact manifest/corpus parity, functional and rendering checks, rollback verification, and separate owner approval for each change or retirement. A green build is not production parity.

## F2.3 / F2.4
- [x] Install the pinned build dependencies with `python3 -m pip install -r requirements-web.txt`. Run `python3 -m unittest discover -s tests` before building with `python3 scripts/build_web.py --output /tmp/site.zip` using a fresh output path.
- [x] Generate sibling HTML readers in the ZIP after committed source verification. Add Citește links in the bundled catalog only. Keep original Markdown links, search results and approved asset paths unchanged. Restrict archived HTML to inert formatting and verify rendered destinations.
- [x] Compare the local corpus with generated pages (102 documents, 439 archived and 38 Markdown tables, 307 images and 124 explicit body links). Check table rows, cell counts, formatting attributes, destinations, source bytes and repeatable ZIP and manifest hashes. These local checks leave visual and hosted acceptance open.
- [ ] Reuse existing CSS and accessible search; add document detail pages derived from catalog, with edition, legal status, source, integrity and approved assets.
- [ ] Keep Markdown source unchanged. GitHub Pages may render Markdown as HTML; static Hostinger may serve raw Markdown or download it. Before migration acceptance compare representative pages containing headings, tables, formulas, inline HTML, images, relative links and diacritics on both hosts, verify raw SHA-256 parity and MIME/encoding, and check accessible desktop/mobile rendering. If presentation parity is missing, keep Pages live and record HOLD; resolve it in the separately scoped document-detail phase. Test escaping, invalid paths, missing assets and keyboard/mobile use.

## F2.5 / F2.6 / F2.7
- [ ] Use reviewed artifact and existing hosting transfer mechanism; no secrets in Git.
- [ ] Review open MCP PR #11 before changing base URL. Keep old endpoint until exact corpus parity, MCP tests and separate activation approval.
- [ ] Update canonical website URLs and old-site navigation after approval. Keep old raw document URLs until all consumers are migrated.
- [ ] Verify public status announcement against existing PR #28, avoid duplication.

## F3
- [ ] Verify actual Hostinger capacity and permitted library use; pilot only approved public documents. Private evidence and backup remain separate.
- [ ] Do not delete Git history or originals. Test restoration and SHA-256 parity before any storage migration.

### Hostinger static dry run

After merge, restrict the production-arhcodex environment to main and require owner review before releasing credentials. Configure these five environment secrets only.

- `DEPLOY_HOST` — SSH hostname or IPv4 address
- `DEPLOY_PORT` — numeric SSH port
- `DEPLOY_USER` — `u681577196`
- `DEPLOY_SSH_KEY` — dedicated noninteractive private key
- `DEPLOY_KNOWN_HOSTS` — independently verified OpenSSH host key lines matching the host and port (use `[host]:port` for nonstandard ports)

Confirm quota, hosting policy, SSH/SFTP and Python 3 availability first. Only icexcris may dispatch or rerun from main. Supply the full lowercase 40-character SHA of a reviewed main commit with a successful push run of `.github/workflows/ci.yml` on main for that exact SHA. Rerun all jobs together because artifacts are attempt-specific. Review the artifact and manifest before approving staging.

Each approved dry run leaves a private `/home/u681577196/.arhcodex.*` directory, possibly incomplete on failure. Review and remove obsolete staging directories individually to reclaim quota. The workflow never publishes. The sole future live target is `/home/u681577196/domains/icexcris.com/public_html/archcodex`. Require independent review, a verified backup and rollback procedure, and separate explicit owner approval for that exact SHA and artifact digest before implementing or running a live promotion. Keep Pages and MCP unchanged pending the acceptance and separate distribution approvals above.
