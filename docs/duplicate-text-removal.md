# Duplicate packaged document text — removal investigation

Investigation for issue #18 (F5), measured at main
`269a48764fc2497216701901a8624790f0654359`, the revision the package-plugin
workflow builds and verifies. This document records measurements and options;
it changes no package structure. Any package change still requires the normal
candidate QA and separate distribution approval.

F5 wording: *investigate removing duplicate packaged document text only after
demonstrating full MCP consultation/figure access and exact offline fallback,
including package-size and legal scope gates.* The two demonstrations below
were completed first; the removal analysis and its gates follow.

## What is duplicated

`scripts/build_plugin.py` (the ChatGPT candidate) packages the approved
library twice under `skills/arhcodex-consult/references/`:

1. `library/documents/<ID>.md` — the full text of each approved document,
   byte-identical to the Git blob and to the file GitHub Pages serves.
2. `chunks/<ID>/NNN.md` — the same text split into line-boundary chunks of at
   most 26,000 bytes each.

Every chunk set reconstructs its full document exactly; the builder refuses to
produce a package otherwise (`Chunk reconstruction mismatch`). The Claude and
Grok candidates are remote-MCP-only and contain no corpus, so there is nothing
to deduplicate there.

The offline skill instructs the plugin to use both copies: chunks for tools
with small per-file read limits, the full document for canonical citation and
figure-path resolution.

## Measured package composition

ChatGPT candidate built at the revision above (build report: 1,315 documents,
657 graphics, 7,298 chunks):

| Content | Files | Uncompressed bytes | Compressed bytes |
| --- | ---: | ---: | ---: |
| `chunks/**` (duplicate full text) | 7,298 | 182,776,086 | 56,682,720 |
| `library/documents/*.md` (full text) | 1,315 | 182,776,086 | 50,643,961 |
| Figure assets | 657 | 78,355,177 | 71,944,414 |
| `navigation/*.md` | 1,315 | 8,252,692 | 2,692,503 |
| `CATALOG.md`, `SNAPSHOT.json`, `RUNTIME-CHECK.md` | 3 | 3,200,427 | 642,261 |
| `catalog.json`, `INDEX.md`, `ACCESS-CHECK.md` | 3 | 1,967,209 | 273,991 |
| Manifests, icons, two `SKILL.md` | 6 | 41,825 | 29,015 |
| **ZIP total** | **10,597** | **457,369,502** | **185,186,127** on disk |

The same 182,776,086 bytes of approved text are stored twice. Chunks compress
slightly worse than the full documents they duplicate: 7,298 small members
each carry deflate history-reset and member-header overhead.

Claude candidate: 51,188 bytes. Grok candidate: 12,769 bytes.

## Gate 1 — full MCP consultation and figure access

Demonstrated before the removal analysis, as F5 requires:

- `LIVE=1 node --test mcp/worker.test.mjs tests/test_site_search.cjs`:
  43/43 pass, 0 fail, 0 skip. The live test restores the real fetch, searches
  the public catalog, reads all 1,315 documents (exact text and SHA-256) and
  exercises figure access against
  `https://icexcris-inc.github.io/ArhCodex/library/`.
- Targeted live session through the same worker code (`mcp/worker.mjs`,
  server 0.2.0): `search_documents` ("contracte de achiziție", 2 hits,
  catalog SHA-256
  `18b5f8a8cdd5a810741adc492d2ec90f2d47416c4dc7ba19a0f00a25b401f28b`);
  `read_document` for `HG-1-2018` returning an exact 500-character fragment
  (document SHA-256
  `512cea8e07886a892605c02c99a722a914f91b5bfea3a058a1df9a7be00e0862`);
  `get_figure` listing 11 owner-approved figures with public URL and SHA-256
  and returning one figure by exact name (`282833_A1620.jpg`, SHA-256
  `d8fee2c123834473493de7185112d2045cec2db3d157839349dde03200b851db`);
  `get_document_status` returning edition `24.05.2024` and legal check date
  `2026-12-12`.

Observation, not acted on (deployment is owner-gated): the deployed worker
endpoint `https://arhcodex-mcp.xcris22.workers.dev/health` reports version
`0.1.0` with legacy protocols only, while the repository code is `0.2.0` with
the modern `2026-07-28` protocol plus legacy. The demonstrations above used
the repository code.

## Gate 2 — exact offline fallback

Verified from the built candidate, not from the source tree:

- Duplication proof: for all 1,315 documents, concatenating
  `chunks/<ID>/*.md` equals `library/documents/<ID>.md` byte-for-byte, and
  both equal the catalog `sha256`. 0 mismatches, 0 missing chunk sets.
- `SNAPSHOT.json`: all 7,298 chunk entries and all 1,975 source-library files
  verify against the packaged bytes; all 1,315 navigation entries resolve.
- `CATALOG.md` lists, for every document, both the full-text pointer and the
  exact-fragment pointer; every `navigation/<ID>.md` contains its chunk line
  map; `RUNTIME-CHECK.md` carries the synthetic access test.
- All 657 catalog figure assets are present at their catalog paths with
  matching SHA-256.
- Package-to-git: the builder verifies every packaged library byte against
  the Git blob hash at the snapshot commit, so the package is provably a
  subset of the approved revision.
- Package-to-live-Pages spot check: 5/5 byte-identical (`catalog.json`,
  `HG-1-2018.md`, `HG-1-2018/282833_A1620.jpg`, `NP-051-2012.md`,
  `LEGE-101-2016.md`); the live MCP test above covers all documents through
  the worker.

The offline fallback is exact today: every path the offline skill references
exists and matches the approved hashes.

## Gate 3 — package size

Measurement-only variants (same entries, same deflate settings, same order;
not committed and not valid packages — the builder's own gates would refuse
them):

| Variant | ZIP bytes | Delta vs as-is |
| --- | ---: | ---: |
| As built | 185,186,127 | — |
| Option A — chunks removed | 126,964,511 | −58,221,616 (−31.4%) |
| Option B — full documents removed | 134,242,234 | −50,943,893 (−27.5%) |

No confirmed package-size budget exists. `PLUGIN-RELEASE.md` requires
recording actual marketplace acceptance of the archive size; the candidate
has not been submitted, and `--max-zip-bytes` fails closed only when an
explicit budget is passed. Size alone does not currently force removal.

## Gate 4 — legal scope

- 1,315/1,315 documents: `redistribution: approved`, `integrity: complet` —
  the binding gates, enforced by the builder and by the worker's `accepted()`
  filter.
- 0 titles match SR EN ISO / SR EN / EN ISO patterns, consistent with the
  standing rule that full SR/EN/ISO standards are not published. The corpus
  is official Romanian legal and technical material.
- Figure assets: 657 entries; 364 carry explicit owner-approved distribution
  evidence under the worker's fail-closed evidence rules, 293 are blocked
  (pending/withdrawn/mixed wording) and are never exposed; 16 documents
  expose at least one approved figure.
- Document-level evidence text: 1,245/1,315 documents cite the owner-approval
  formula; the remaining 70 cite public-official sources (for example Legea
  8/1996 art. 9, MDLPA publications). All 1,315 remain
  `redistribution: approved`.

Removing either duplicate does not change legal scope: both copies contain
exactly the approved text, and the chunk copy adds no text beyond the
approved documents (byte-exact reconstruction, enforced at build time and
re-verified above). Scope is identical under either option.

## Functional role of each copy

- Chunks exist for host tools with small per-file read limits: each fragment
  is at most 26,000 bytes, line-boundary aligned, catalog-stable in name and
  hashed in `SNAPSHOT.json`.
- Full documents exist as the canonical single-file text: stable exact-offset
  citation semantics (matching MCP `read_document`'s UTF-16 offsets), the
  anchor for figure paths (`library/documents/<ID>/<file>`), and the source
  `SNAPSHOT.json` verifies against.

The duplication is functional, not accidental: the two copies serve different
documented offline access modes.

## Options and change plans

Option A — remove chunks, keep full documents (measured −31.4%).

- `scripts/build_plugin.py`: drop chunk generation and the reconstruction
  check; drop `chunks/` from the package; keep CATALOG/SNAPSHOT/navigation
  generation minus chunk data.
- Tests: update the ChatGPT expectations in `tests/test_build_plugin.py` and
  `tests/test_unified_plugins.py`.
- Generated skill text: `plugins/shared/offline-consult.md` step 4 (fragment
  reading) and the generated mirrors; `CATALOG.md` loses the
  "Fragmente exacte" pointer.
- Cost: fragment access for read-limited tools disappears; whole documents
  (up to 4,000,000 bytes) must be read in full.

Option B — remove full documents, keep chunks (measured −27.5%).

- Same files, inverse: `library/documents/*.md` drops out; chunks remain
  canonical.
- Figure assets still ship under `library/documents/<ID>/`, so figure URLs
  and paths are unaffected, but the offline skill wording that resolves figure
  paths relative to the full-document directory must change.
- `CATALOG.md` loses the "Text integral" pointer; canonical text becomes the
  chunk set (reconstruction still byte-exact).
- Cost: single-file canonical text offline disappears; exact-offset citation
  parity with MCP weakens (chunk boundaries are line-based); offline
  figure-path wording must be reworked.

Option C — keep both copies (status quo). No change; the duplication remains
integrity-guarded by the builder.

## Recommendation and decision condition

Keep both copies (Option C) until one of these becomes true:

1. A confirmed package-size budget is exceeded — record actual marketplace
   acceptance per `PLUGIN-RELEASE.md`, then pass `--max-zip-bytes` and act; or
2. The owner explicitly approves a removal option.

Reasons: no confirmed budget exists today; removal degrades a documented
offline access path; legal scope is unchanged either way; and the package
structure is part of the approved artifact design, so changing it requires the
normal candidate QA and separate distribution approval. If action becomes
necessary, Option A is the cheaper removal: it saves more bytes and preserves
canonical full-document text and figure anchoring unchanged.

## Reproduction

From a clean checkout of the exact revision:

```sh
python3 scripts/check_public.py
python3 -m unittest discover -s tests
node --test mcp/worker.test.mjs tests/test_site_search.cjs
LIVE=1 node --test mcp/worker.test.mjs tests/test_site_search.cjs  # needs public Pages reachable
python3 scripts/build_unified_plugins.py --check --output-dir /tmp/arhcodex-candidates
```

The composition, duplication, consistency and legal-scope numbers above were
measured directly from `arhcodex-chatgpt.zip` and `library/catalog.json` at
the revision named above; variant sizes were measured by rebuilding the same
ZIP entries with the same deflate settings, excluding the named paths.