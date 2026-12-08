# ArhCodex România: reproducible plugin release

The public GitHub library is the sole source of this skills-only plugin.
The private administrative repository and original PDFs are never inputs.
The template contains only two skills, the public listing manifests and
the PNG rasterizations of the existing public brand mark.

After an approved library change merges to main, the package-plugin
workflow validates the complete catalog and its Git blobs, then builds
a ZIP and JSON evidence. A manual workflow_dispatch on main can also
regenerate the candidate. The workflow never installs the plugin,
submits it for review or publishes to Plugin Directory. No API key,
MCP server or paid runtime is required. Standard hosted public-repository
CI is used, not a private paid runner.

Download the artifact named arhcodex-plugin-candidate. The build report
contains the exact source commit, document and graphic counts, catalog
and ZIP hashes. The version is 2.2.<workflow run number>. Use a newer
series if the released version already exceeds it; never downgrade a
saved plugin. The ZIP is a candidate until portal validation and approval.
Legal check dates remain those in the catalog; the snapshot date is not
a fresh legal review.

Local generation from a clean checkout of the exact approved revision:
```sh
python3 scripts/check_public.py
python3 -m unittest discover -s tests -v
python3 scripts/build_plugin.py --version 2.2.0 --output /tmp/ArhCodex-Romania-2.2.0.zip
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

## Acceptance before publication

Use [RELEASE-ACCEPTANCE.md](RELEASE-ACCEPTANCE.md) for runtime, editorial and portal gates. Record actual acceptance of the archive size; the build itself is not evidence that the platform accepts it. Developer verification and public directory approval are separate. CI artifacts are temporary; preserve a reviewed release archive only after approval.
