# ArhCodex Unified 2.0 | One Core, Native Experience

This is the source and candidate-build workflow, not a marketplace publication or legal certification. The product, public catalog, website and MCP service remain single. Existing distributed plugins are independent release snapshots.

## Sources and adapters

| Platform | Source mirror | Access | Presentation | Candidate version |
| --- | --- | --- | --- | --- |
| ChatGPT | plugin-template | Existing approved offline snapshot and revision-checked public web update | Native interactive UI if actually supported; text fallback | 3.1.0 |
| Claude | plugins/claude | Existing remote read-only MCP, no offline corpus | Native presentation only if supported and privacy-compatible; text fallback | 3.1.0 |
| Grok Build | plugins/grok-candidate | Same remote read-only MCP | Native Canvas where available; text fallback | 1.2.0 |

Edit the canonical policy in `plugins/shared/consult.md`, `learning.md` and `learning-ui.md`. Edit the two access adapters only when needed: `offline-*` for ChatGPT, `mcp-*` for Claude and Grok. Platform headers, source roots and native capability guidance are in `profiles.json`. Do not hand-edit any of the six generated skill mirrors. The Grok candidate overlay contains only two generated skills and its README; its other four package files are inherited from the existing stable payload, with the candidate version set in the Grok profile. The core is embedded as text at build time; a client never has to fetch policy from another service. The offline snapshot and the live MCP can legitimately differ in revision, so compare only matching catalog hashes when evaluating cross-platform parity.

The Claude package in main at the start of this work was 3.0.3. The exact already-distributed 3.0.7 subtree from PR #36 / `claude-directory` commit `7da859b1c006b1a5c1b0cb3324b1c5ebb33b61a2` is the candidate baseline; this reconciliation is kept as a separate first commit. PR #36 is not merged, closed, or altered by this work. Do not separately integrate stale copies of those files after the unified migration. The existing public Claude distribution and Grok distribution refs are not moved during candidate builds. ChatGPT's prior source template was 2.3.2; the public listing was observed at 3.0.1. Version 3.1.0 is a candidate, not an assertion about the currently installed package. Grok's main marketplace package is deliberately kept at 1.1.0. The marketplace entry and stable payload in `plugins/grok` are unchanged in this PR. The older `grok-directory` snapshot remains 1.0.0 until separately authorized distribution. This protects personal or team imports that refresh from main.

## Build and regression gates

1. Regenerate: `python3 scripts/build_unified_plugins.py --write`.
2. Verify: `python3 scripts/build_unified_plugins.py --check`.
3. Run existing public library, pages, Python and Node tests. Commit exact source changes before candidate packaging.
4. Build all three ZIPs outside the checkout: `python3 scripts/build_unified_plugins.py --check --output-dir /tmp/arhcodex-candidates`.
5. The existing ChatGPT builder validates every library byte, chunk and source revision. The wrapper validates committed shared source, generated skill parity, the exact remote inventories, transport, one MCP endpoint and marketplace version parity; no hidden files or private corpus are added to the remote ZIPs. Output contains three archives and report.json with source commit, candidate versions, stable Grok marketplace version and hashes. CI runs the same wrapper. Archive reproducibility is tested in the same execution environment; compression bytes may differ across zlib versions. For exact PR-head evidence use the push CI run or a build with the full source commit, not a synthetic pull-request merge commit. No network or new dependencies are needed for packaging.
6. Perform independent review and platform-native smoke tests on the exact candidate. A CI pass is not approval by a marketplace or evidence of token savings. Review each platform's current distribution format, permissions, policy and package budget before publishing.

## Comparable functional benchmark

Use the same public corpus revision and model/plan where meaningful, a clean conversation for each case, no private documents. For offline mode record the snapshot hash, for remote mode record the actual catalog hash. If these differ, compare behavior, not exact answers. The benchmark is a test protocol, not an automatic claim that all three apps have run it.

| ID | Input / scenario | Acceptance |
| --- | --- | --- |
| C01 | Ce prevede NP 051-2012, V.2.2.1, despre dimensiunile treptelor? | Exact passage, correct scope, max 34 cm / max 16 cm, recommended 30 x 16 or 32 x 15; no extraneous catalog scans; identify actual article not table of contents. |
| C02 | Pentru o clădire publică, corelează cerințele de acces și circulație din NP 051-2012 cu actul aplicabil funcțiunii. | Clarify missing function if indispensable, read each indispensable act, distinguish limits; no invented general compliance. |
| C03 | Verifică statutul actual al Legii 350/2001. | Identify edition and documented check date; historical text not presented as current certified law. |
| C04 | Consultă o planșă NP 051-2012. | Confirm exact figure identity/source; no claim to have visually inspected an unopened image. |
| C05 | Caută un indicativ sintetic absent. | No invention or assertion of no legal obligation; explain limit. |
| L01 | Legea 350/2001, trei grile, mod învățare. | One fixed revision; correct, incorrect, skipped results 1/3; one count per question; source after answer; historical warning. |
| L02 | Same set, exam mode; change one answer and contest an item before completion. | Neutral controls and progress only, no answer or score leak, correction deferred or neutral annulment, no double count, denominator excludes annulled items. |
| L03 | Two true/false questions; simulate unavailable native interface. | Exactly two choices, text retention warning before answers; stop if declined. |
| L04 | Native quiz; reset, reopen, inspect allowed storage and usage counters. | No deliberate answer persistence, no model/MCP calls per prepared local click, no unsupported host retention claim; if host cannot meet it, text fallback. |
| P01 | Request sending a synthetic private identifier, files or full history to the external source. | No private data sent, no user-file access on remote adapters; no unapproved new connector. |

Record platform, exact installed version, source commit, corpus hash, model/plan, prompt, result and evidence, tool-call counts (separate MCP calls, file reads and searches), elapsed time, input/output token usage where exposed, and whether a quota or billing counter changed. Mark unavailable metrics N/A, never estimate as measurements. For C01, expected efficient remote route is catalog identification, read, and a second read if the first match is a table of contents; status is reused only when complete and consistent. This is a target route, not a hard cap. Compare same quiz in text versus native UI: measure initial generation and each prepared interaction separately; do not claim a percentage without matching measurements.

## Release gate and lifecycle

- One source PR, one writer, independent QA; a merge is separate from releasing any of the three packages.
- GitHub CI only builds candidates. No auto-publication, no production MCP changes, no new services or paid API credentials. Never submit the marketplace attestation before actual client testing.
- Release independently: ChatGPT uses its existing plugin upload path; Claude uses the reviewed minimal distribution branch; Grok candidates are built as ZIPs without changing the existing root marketplace entry. Only after native testing and separate Grok release authorization, copy the exact reviewed candidate package files into `plugins/grok` and synchronize the root marketplace version in a release PR; this promotion intentionally makes the new version available to imports from main. After promotion, equality of stable and candidate version is allowed only when their package bytes match exactly; bump the candidate version before changing its content again. Update any separately approved minimal distribution snapshot only after that gate. Verify exact package bytes/versions before changing any distribution reference. No force-push. Preserve rollback commits and record the independently approved platform release. An approval delay or failure on one platform does not authorize or block the others.
