# AGENTS.md

Guidance for agents working in `TheHPXProject/hpx-docs`, the repository GitHub Pages publishes as https://docs.hpx.dev (`CNAME`; legacy build from the root of `master`).

## Where the files come from

Almost everything here is written by HPX's CI on GitHub Actions. "Documentation Build" (`.github/workflows/documentation-build.yml`) builds the documentation, and "Documentation Deploy" (`.github/workflows/documentation-push.yml`, also called `docs_push`) runs `cmake/HPX_UpdateGitDocs.cmake` (in the HPX repository) with the build's files. It writes:

| path | written for |
|---|---|
| `branches/<branch>/` | builds of `master`, and of `release-X.Y.X` while a release is prepared |
| `tags/<tag>/` | tags: release candidates (`vX.Y.Z-rcN`) and releases (`vX.Y.Z`) |
| `latest/` | final release tags only (`vX.Y.Z`): a second copy of the newest release |

Each holds `html/`, `singlehtml/`, `pdf/` and `report/` (the module dependency report, from the "Depreport" workflow).

Until [#8329](https://github.com/TheHPXProject/hpx/pull/8329), the deployment always wrote `branches/master`. A release branch's build replaced the master documentation, and tags were never built, so `tags/<tag>` and `latest` were not written (`latest` was copied by hand). It also pushed with `--force`, so a commit pushed here between its clone and its push was lost. #8329 deploys each build where it belongs, and rebases and retries instead of forcing. Until it is merged, check after the next docs push that your commit is still there.

Kept by hand, and not touched by the CI:

- `404.html`: forwards the addresses of moved versions (see below).
- `tools/`: the scripts named below.
- `AGENTS.md`: this file.
- `README.rst`, `index.html` (the redirect to `latest/html/`), `CNAME`, `.nojekyll`, `LICENSE_1_0.TXT`, and `.circleci/` (from the time CircleCI deployed the documentation: keeps it from building this repository).

## Size limits

A published GitHub Pages site may be at most 1 GB. `tools/site_sizes.py` prints the size of the site and of each version, read from GitHub without a clone; run it before adding anything big.

- One version as built today is about 280 MB: html 236, singlehtml 29, pdf 10, report 3.
- Most of the html is the sidebar: the Sphinx book theme writes the whole table of contents into every page, about 176 KB of a typical page.

The repository's history is much larger than the site (11 GB in December 2026), because every docs push adds a commit. Work with a shallow, blob-less, sparse clone:

```bash
git clone --depth 1 --filter=blob:none --no-checkout git@github.com:TheHPXProject/hpx-docs.git
git -C hpx-docs sparse-checkout set --no-cone /404.html /AGENTS.md /tools/
git -C hpx-docs checkout master
```

Shrinking the history means replacing it with a single new commit, which is a force-push: never do that without the repository owner's explicit word for that push.

## What the site holds

- **Permanent:** `latest/`, `branches/master/`, and `tags/<newest release>/`.
- **During a release cycle:** `branches/release-X.Y.X/` and the `tags/vX.Y.Z-rcN/` directories of that release.

Every older release has a repository of its own: `TheHPXProject/hpx-docs-v<version>` (for example `hpx-docs-v1.11.1`), published at `https://thehpxproject.github.io/hpx-docs-v<version>/`. These repositories are archived (read-only) and still serve their pages. Subdomains for them can be added later: a `CNAME` file in each repository and a DNS record (done by somebody else). GitHub then redirects the `github.io` addresses there by itself.

Moved in December 2026 (from `tags/`): 1.2.0, 1.2.1, 1.3.0, 1.4.0, 1.4.1, 1.5.0, 1.5.1, 1.6.0, 1.7.0, 1.7.1, 1.8.0, 1.8.1, v1.9.0, v1.9.1, v1.10.0, v1.11.0, v1.11.1.

Removed then without a replacement: `tags/stable` and `branches/gh-pages-new-repo` (1.4.0-era builds), `branches/release_docs` (1.9.1 era), and `tags/hpsf_2026` (a copy of v1.11.1).

## Forwarding (`404.html`)

GitHub Pages serves `404.html` for every address that doesn't exist. Its script looks up `/tags/<name>/...` and `/branches/<name>/...` in the map `moved` and replaces the address with the same page at the target: the rest of the path, the query and the anchor are kept. A target is the address of a version's site, or a path on this site (`/tags/v2.0.0` for `tags/v2.0.0-rc1`).

- Release candidates forward to their release.
- `release-X.Y.X` branches forward to the last release of their series.
- `branches/release` forwards to 1.7.0.

An address that isn't in the map shows "page not found". The map only matters for directories that no longer exist here, so an entry can be added before its directory is removed.

## After a release

When `vX.Y.Z` has been released, the CI has written `tags/vX.Y.Z/` and `latest/` (with #8329; before it, copy them by hand). Then move the previous release:

1. `tools/site_sizes.py`: note the size.
2. `tools/move_versions.sh <previous tag>`, from a clone of this repository. It creates, fills and checks `hpx-docs-v<previous>`, turns on Pages, checks that the site is served, and archives the repository. It removes nothing.
3. In `404.html`, add to `moved`:
   - the previous release's tag;
   - its release candidates;
   - its `release-*` branch;
   - the new release's release candidates and `release-*` branch, forwarded to `/tags/vX.Y.Z`.
   Push, wait for the Pages build, and check a few old addresses in a browser.
4. Remove `tags/<previous>/`, its release candidates, and the release candidates and `release-*` branch of the new release (`git rm -r`). Commit, push, and check that the commit survived the next docs push.
5. `tools/site_sizes.py` again.

## Making new builds smaller

`tools/shrink_nav.py` (with `tools/hpx_nav.js.in`) is a prototype, tried on v1.11.1 in December 2026: the html went from 136 to 39 MB.

- **What it does:** it writes the sidebar's table of contents once per version into `_static/hpx_nav.js`, and each page loads it from there. The script marks the current page's entries as Sphinx did.
- **Safety:** it checks every page before writing, and it writes a copy, not in place.
- **Limits:** it handles the markup of the book theme used up to v1.11.1 (`<nav class="bd-links" id="bd-docs-nav">`); `latest` uses a newer theme version with different markup.

The lasting fix belongs in the HPX docs build: a Sphinx extension that writes the table of contents once and a template override that loads it.

## Rules

- **Pushing:**
  - Commits are signed off (`git commit -s`).
  - Push over SSH.
  - Fetch and rebase onto `master` first: the CI pushes at any time.
- **Don't edit the generated directories by hand:** the next docs push of that branch or tag replaces them.
- **Before removing a directory,** make sure its address is forwarded (or is meant to be dropped), and that the forwarded site serves it.
