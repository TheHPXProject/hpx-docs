#!/usr/bin/env python3
#
# Copyright (c) 2026 Hartmut Kaiser
#
# SPDX-License-Identifier: BSL-1.0
# Distributed under the Boost Software License, Version 1.0. (See accompanying
# file LICENSE_1_0.txt or copy at http://www.boost.org/LICENSE_1_0.txt)

"""The size of the published site (GitHub Pages allows 1 GB) and of each of
its top-level directories and versions (latest, branches/<name>,
tags/<name>), by format (html, singlehtml, pdf, report), read from the
repository on GitHub with gh (no clone needed).

Usage: tools/site_sizes.py [<repository>] [<branch>]
       (default TheHPXProject/hpx-docs master)"""

import collections
import json
import subprocess
import sys


def api(path):
    return json.loads(subprocess.run(['gh', 'api', path], capture_output=True,
                                     text=True, check=True).stdout)


def main(repo='TheHPXProject/hpx-docs', branch='master'):
    root = api('repos/%s/git/trees/%s' % (repo, branch))
    rows = []
    total = 0
    for top in root['tree']:
        if top['type'] == 'blob':
            total += top.get('size', 0)
            continue
        if top['path'] in ('branches', 'tags'):
            subs = [(top['path'] + '/' + e['path'], e['sha']) for e in
                    api('repos/%s/git/trees/%s' % (repo, top['sha']))['tree']
                    if e['type'] == 'tree']
        else:
            subs = [(top['path'], top['sha'])]
        for name, sha in subs:
            tree = api('repos/%s/git/trees/%s?recursive=1' % (repo, sha))
            kinds = collections.Counter()
            for e in tree['tree']:
                if e['type'] == 'blob':
                    kinds[e['path'].split('/')[0]] += e.get('size', 0)
            size = sum(kinds.values())
            total += size
            rows.append((size, name, kinds, tree['truncated']))
    for size, name, kinds, truncated in sorted(rows, reverse=True):
        print('%7.0f MB  %-28s %s%s' % (
            size / 2**20, name,
            ', '.join('%s %.0f' % (k, v / 2**20)
                      for k, v in kinds.most_common()),
            '  (listing truncated, too small)' if truncated else ''))
    print('%7.0f MB  in all (GitHub Pages allows 1024 MB)' % (total / 2**20))


if __name__ == '__main__':
    main(*sys.argv[1:])
