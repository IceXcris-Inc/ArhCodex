# Rules for all contributors

This repository is **public**. It publishes a library of Romanian legislation and technical regulations through GitHub Pages. Read `README.md` and `CONTRIBUTING.md` first.

## Never

- Never put private working material here: drafts, review evidence, approval manifests, internal notes or credentials. This includes branches, pull requests, issues and commit messages.
- Never publish a document before its text and every asset are approved (`CONTRIBUTING.md`). Official legal texts may be published. Full SR, EN and ISO standards may not.
- Never run this repository's workflows on self-hosted runners. Outside code must not reach the organization's machines.
- Never weaken a check to make CI green.

## Changes

- One subject for each branch. Squash merge into `main` after review and a green `ci`.
- A merge to `main` publishes the site: `pages.yml` runs the full `ci` workflow first, then builds and deploys. GitHub Pages is the only host.
- `library/catalog.json` is the source of the catalog. After a change, regenerate `library/INDEX.md`, `catalog.html` and the pages with the scripts. Do not edit generated files by hand.
- `build_web.py` refuses files that contain credential signatures or fields from private working material. It cannot recognize reworded text, so read the full diff before each push.

## Checks

```sh
python3 -m pip install -r requirements-web.txt
python3 scripts/check_public.py
python3 scripts/build_pages.py --check
python3 scripts/build_catalog_page.py --check
python3 scripts/build_references.py --check
python3 -m unittest discover -s tests -v
node --test mcp/worker.test.mjs tests/test_site_search.cjs
```
