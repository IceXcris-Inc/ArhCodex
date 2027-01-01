# ArhCodex România: reproducible plugin release

The public GitHub library is the sole source of this skills-only plugin.
The private administrative repository and original PDFs are never inputs.
The template contains only two skills, one canonical public listing manifest
and the PNG rasterizations of the existing public brand mark. The builder
generates both plugin manifest formats from that single metadata source.

After an approved library change merges to main, the package-plugin
workflow validates the complete catalog and its Git blobs, then builds
a ZIP and JSON evidence. A manual workflow_dispatch on main can also
regenerate the candidate. The workflow never installs the plugin,
submits it for review or publishes to Plugin Directory. No API key,
MCP server or paid runtime is required. Standard hosted public-repository
CI is used, not a private paid runner.

Download the artifact named arhcodex-plugin-candidate. The build report
contains the exact source commit, document and graphic counts, catalog
and ZIP hashes. The candidate version defaults to the canonical plugin template; a manual
workflow dispatch can specify an explicit candidate version at or above the canonical
release floor. The canonical version is 2.3.2, above the private test release
2.3.1 observed on 2026-12-13. Check the actual
installed/released version before any update, then build with a strictly
higher approved version. A build does not authorize an update or downgrade.
The ZIP is a candidate until portal validation and approval.
Legal check dates remain those in the catalog; the snapshot date is not
a fresh legal review.

Local generation from a clean checkout of the exact approved revision:
```sh
python3 scripts/check_public.py
python3 -m unittest discover -s tests -v
python3 scripts/build_plugin.py --output /tmp/ArhCodex-Romania.zip
```

For the existing private test installation only, pass
`--identity archilex-public-alpha` and a higher version. This changes
only the manifest identity, not the corpus. The Marketplace archive
always uses `arhcodex`. When replacing a saved private plugin, inspect
the release ID and explicitly delete obsolete corpus files that are no
longer in the new archive. Do not copy private Admin files into it.

If a confirmed package-size budget is exceeded, pass --max-zip-bytes
to fail closed. Do not silently drop normative text or approved graphics.
The review portal may impose different limits. A ZIP build or a successful
private runtime test is not a public review approval.

## Duplicate packaged text

The ChatGPT candidate intentionally ships each approved document twice:
once as the full text and once as exact chunk fragments for tools with
small per-file read limits. The duplication is integrity-guarded at build
time. [docs/duplicate-text-removal.md](docs/duplicate-text-removal.md)
records the measured package composition, the MCP and offline-fallback
demonstrations, the package-size and legal-scope gates, the measured
savings of each removal option and the recommendation to keep both copies
until a confirmed size budget or an explicit owner decision forces a
change. Changing the package structure requires the normal candidate QA
and separate distribution approval.

## Acceptance before publication

Use [RELEASE-ACCEPTANCE.md](RELEASE-ACCEPTANCE.md) for runtime, editorial and portal gates. Record actual acceptance of the archive size; the build itself is not evidence that the platform accepts it. Developer verification and public directory approval are separate. CI artifacts are temporary; preserve a reviewed release archive only after approval.
