#!/bin/bash
# Copyright (c) 2026 Hartmut Kaiser
#
# SPDX-License-Identifier: BSL-1.0
# Distributed under the Boost Software License, Version 1.0. (See accompanying
# file LICENSE_1_0.txt or copy at http://www.boost.org/LICENSE_1_0.txt)
#
# usage: tools/move_versions.sh <tag>...
#
# Moves the documentation of each tag (tags/<tag> in this repository) into a
# repository of its own, TheHPXProject/hpx-docs-v<version>, published with
# GitHub Pages at https://thehpxproject.github.io/hpx-docs-v<version>/: the
# files unchanged (checked against this repository object by object), an
# index.html that leads to html/, a README, the license and .nojekyll. Then
# turns on Pages, waits for the build, checks that html/index.html is served,
# and archives the repository. Stops at the first failure.
#
# Nothing is removed here: add the forwards to 404.html and remove the moved
# directories afterwards (see AGENTS.md).
#
# Run it from a clone of this repository (a shallow, blob-less, sparse one is
# enough, the directories of the tags are checked out as needed), with gh
# logged in with the right to create repositories in TheHPXProject and git
# able to push over SSH (SSH_AUTH_SOCK). The new repositories are built in
# $HPX_DOCS_WORK (default: ../hpx-docs-versions next to the clone), the log
# is $HPX_DOCS_WORK/move.log.
set -u
docs=$(git -C "$(dirname "$0")" rev-parse --show-toplevel) || exit 1
work=${HPX_DOCS_WORK:-$(dirname "${docs}")/hpx-docs-versions}
mkdir -p "${work}" || exit 1
log() { echo "$(date '+%F %T') $*" | tee -a "${work}/move.log"; }
fail() { log "FAILED: $*"; exit 1; }

for tag in "$@"; do
    version=${tag#v}
    repo=hpx-docs-v${version}
    site=https://thehpxproject.github.io/${repo}/
    d=${work}/${repo}
    log "${tag}: start (${repo})"
    if gh api "repos/TheHPXProject/${repo}" > /dev/null 2>&1; then
        fail "${tag}: TheHPXProject/${repo} exists already"
    fi
    git -C "${docs}" cat-file -e "HEAD:tags/${tag}/html/index.html" ||
        fail "${tag}: no tags/${tag}/html/index.html"
    if [[ $(git -C "${docs}" config core.sparseCheckout) == true ]]; then
        git -C "${docs}" sparse-checkout add "/tags/${tag}/" ||
            fail "${tag}: sparse checkout"
    fi

    rm -rf "${d}" && mkdir -p "${d}" && cd "${d}" || fail "${tag}: ${d}"
    git init -q -b main && cp -a "${docs}/tags/${tag}/." . ||
        fail "${tag}: copy"
    git -C "${docs}" show HEAD:LICENSE_1_0.TXT > LICENSE_1_0.TXT ||
        fail "${tag}: license"
    touch .nojekyll
    cat > index.html << EOF
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta http-equiv="refresh" content="0; url=html/index.html">
    <link rel="canonical" href="html/index.html">
    <title>HPX v${version} documentation</title>
  </head>
  <body>
    <p><a href="html/index.html">HPX v${version} documentation</a></p>
  </body>
</html>
EOF
    formats=$(ls -d */ | tr -d / | sed 's/.*/`&\/`/' | paste -sd, - |
        sed 's/,/, /g')
    cat > README.md << EOF
# HPX v${version} documentation

The documentation of [HPX](https://github.com/TheHPXProject/hpx) v${version}, as it was published at \`https://docs.hpx.dev/tags/${tag}/\`; it is no longer updated. The site is ${site} (${formats}); the old addresses are forwarded to it. The current documentation is at https://docs.hpx.dev.

Distributed under the Boost Software License, Version 1.0 (see \`LICENSE_1_0.TXT\`).
EOF
    git add -A && git commit -q -s -m "HPX v${version} documentation, moved from docs.hpx.dev/tags/${tag}

The files of tags/${tag} in TheHPXProject/hpx-docs, unchanged, with an
index.html that leads to html/, a README and the license." ||
        fail "${tag}: commit"
    for sub in $(git -C "${docs}" ls-tree --name-only "HEAD:tags/${tag}"); do
        [[ $(git rev-parse "HEAD:${sub}") == \
            $(git -C "${docs}" rev-parse "HEAD:tags/${tag}/${sub}") ]] ||
            fail "${tag}: ${sub} differs from hpx-docs"
    done
    log "${tag}: $(git ls-files | wc -l) files, identical to hpx-docs"

    gh repo create "TheHPXProject/${repo}" --public \
        --description "Documentation of HPX v${version} (no longer updated; current documentation: https://docs.hpx.dev)" \
        --homepage "${site}" > /dev/null || fail "${tag}: create"
    git push -q "git@github.com:TheHPXProject/${repo}.git" main ||
        fail "${tag}: push"
    gh api -X POST "repos/TheHPXProject/${repo}/pages" \
        -f "source[branch]=main" -f "source[path]=/" > /dev/null ||
        fail "${tag}: pages"
    status=
    for i in $(seq 1 60); do
        status=$(gh api "repos/TheHPXProject/${repo}/pages" --jq .status 2> /dev/null)
        [[ ${status} == built || ${status} == errored ]] && break
        sleep 20
    done
    [[ ${status} == built ]] || fail "${tag}: pages status ${status}"
    code=
    for i in $(seq 1 30); do
        code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 \
            "${site}html/index.html?x=${RANDOM}")
        [[ ${code} == 200 ]] && break
        sleep 20
    done
    [[ ${code} == 200 ]] || fail "${tag}: ${site}html/index.html gives ${code}"
    gh repo archive "TheHPXProject/${repo}" --yes > /dev/null ||
        fail "${tag}: archive"
    log "${tag}: done, ${site} served, repository archived"
done
log "all done: $*"
