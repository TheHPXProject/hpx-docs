#!/usr/bin/env python3
#
# Copyright (c) 2026 Hartmut Kaiser
#
# SPDX-License-Identifier: BSL-1.0
# Distributed under the Boost Software License, Version 1.0. (See accompanying
# file LICENSE_1_0.txt or copy at http://www.boost.org/LICENSE_1_0.txt)

"""Shrinks the HTML of one documentation version built with the Sphinx book
theme (the layout with <nav class="bd-links" id="bd-docs-nav">): every page
carries the whole table of contents in its sidebar, with its links relative to
that page and the entries of the page and its ancestors marked current. The
table of contents is written once into _static/hpx_nav.js, each page loads it
instead, and the script marks the current page as Sphinx did.

Nothing is written unless every page's sidebar is the same table of contents
once its links are made relative to the root and the current markers are
removed, and the markers of every page are those the script sets.

Usage: shrink_nav.py <html dir> <output dir>"""

import html.parser
import json
import os
import posixpath
import re
import shutil
import sys

START = '<nav class="bd-links" id="bd-docs-nav" aria-label="Main">'
END = '</nav>'
SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      'hpx_nav.js.in')


def resolve(href, page):
    """href of a link on page, relative to the root."""
    if href == '#':
        return page
    if href.startswith('#'):
        return page + href
    if re.match(r'[a-zA-Z][a-zA-Z0-9+.-]*:|/', href):
        return href
    path, sep, frag = href.partition('#')
    return posixpath.normpath(
        posixpath.join(posixpath.dirname(page), path)) + sep + frag


def normalize(inner, page):
    inner = re.sub(r'href="([^"]*)"',
                   lambda m: 'href="%s"' % resolve(m.group(1), page), inner)
    inner = inner.replace(' current active', '')
    inner = inner.replace('class="current nav', 'class="nav')
    inner = inner.replace('<ul class="current">', '<ul>')
    inner = inner.replace('class="current reference internal"',
                          'class="reference internal"')
    inner = inner.replace(' checked=""', '')
    return inner


class Marks(html.parser.HTMLParser):
    """The entries (by the href of their first link) marked current, the
    current link, and the entries whose checkbox is checked."""

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.page = page
        self.stack = []          # open li: [classes, first href, checked]
        self.current_li = set()
        self.checked = set()
        self.current_a = []
        self.pending = []        # li whose first link isn't seen yet

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'li':
            self.stack.append([a.get('class', ''), None, False])
        elif tag == 'a' and self.stack and self.stack[-1][1] is None:
            href = resolve(a.get('href', ''), self.page)
            self.stack[-1][1] = href
            if 'current' in a.get('class', '').split():
                self.current_a.append(href)
        elif tag == 'input' and 'checked' in a and self.stack:
            self.stack[-1][2] = True

    def handle_endtag(self, tag):
        if tag == 'li' and self.stack:
            classes, href, checked = self.stack.pop()
            if 'current' in classes.split():
                self.current_li.add(href)
            if checked:
                self.checked.add(href)


class Tree(html.parser.HTMLParser):
    """For each entry (by the href of its first link): its ancestors and
    whether it has a checkbox."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.ancestors = {}
        self.has_box = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'li':
            self.stack.append(None)
        elif tag == 'a' and self.stack and self.stack[-1] is None:
            href = a.get('href', '')
            self.stack[-1] = href
            self.ancestors.setdefault(href, [h for h in self.stack[:-1]])
        elif tag == 'input' and self.stack:
            self.has_box.add(self.stack[-1])

    def handle_endtag(self, tag):
        if tag == 'li' and self.stack:
            self.stack.pop()


def main(src, dst):
    pages = {}
    other = []
    for d, _, files in os.walk(src):
        for f in files:
            p = os.path.relpath(os.path.join(d, f), src).replace(os.sep, '/')
            if not f.endswith('.html'):
                other.append(p)
                continue
            s = open(os.path.join(src, p), encoding='utf-8').read()
            i = s.find(START)
            if i < 0:
                other.append(p)
                continue
            j = s.find(END, i)
            root = re.search(r'data-url_root="([^"]*)"', s)
            pages[p] = (s, i + len(START), j, root.group(1) if root else None)

    navs = {}
    for p, (s, i, j, _) in pages.items():
        navs.setdefault(normalize(s[i:j], p), []).append(p)
    print('%d pages with the sidebar, %d other files, %d different '
          'tables of contents' % (len(pages), len(other), len(navs)))
    if len(navs) != 1:
        for n, ps in sorted(navs.items(), key=lambda x: -len(x[1]))[:5]:
            print('  %d pages, e.g. %s' % (len(ps), ps[:3]))
        return 1
    master = next(iter(navs))

    tree = Tree()
    tree.feed(master)
    bad = 0
    for p, (s, i, j, root) in pages.items():
        m = Marks(p)
        m.feed(s[i:j])
        if root is None or resolve(root + 'x', p) != 'x':
            print('%s: data-url_root %r is not the path to the root' %
                  (p, root))
            bad += 1
            continue
        if p == 'index.html':
            # the home page: the theme marks only the entry of the home
            # link (its link gets href="#", but no class current)
            expect_li = {'index.html'} if 'index.html' in m.current_li \
                else set()
            if m.current_a or not expect_li:
                print('%s: home page marked %s' % (p, sorted(m.current_li)))
                bad += 1
                continue
        elif not m.current_a:
            expect_li = set()
        else:
            cur = m.current_a[0]
            expect_li = {cur} | set(tree.ancestors.get(cur, []))
            if m.current_a != [p] or cur not in tree.ancestors:
                print('%s: current link %s' % (p, m.current_a))
                bad += 1
                continue
        expect_checked = {h for h in expect_li if h in tree.has_box}
        if m.current_li != expect_li or m.checked != expect_checked:
            print('%s: current %s (expected %s), checked %s (expected %s)' %
                  (p, sorted(m.current_li), sorted(expect_li),
                   sorted(m.checked), sorted(expect_checked)))
            bad += 1
    if bad:
        print('%d pages differ from what the script would show' % bad)
        return 1
    unmarked = [p for p, v in pages.items() if 'current' not in
                v[0][v[1]:v[2]]]
    print('every page checked: %d with a current entry, %d without one '
          '(e.g. %s)' % (len(pages) - len(unmarked), len(unmarked),
                         unmarked[:3]))

    if os.path.exists(dst):
        shutil.rmtree(dst)
    for p in other:
        os.makedirs(os.path.dirname(os.path.join(dst, p)), exist_ok=True)
        shutil.copy2(os.path.join(src, p), os.path.join(dst, p))
    for p, (s, i, j, root) in pages.items():
        out = os.path.join(dst, p)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tag = '<script src="%s_static/hpx_nav.js"></script>' % root
        with open(out, 'w', encoding='utf-8') as f:
            f.write(s[:i] + tag + s[j:])
    os.makedirs(os.path.join(dst, '_static'), exist_ok=True)
    js = open(SCRIPT, encoding='utf-8').read().replace(
        '@NAV@', json.dumps(master))
    with open(os.path.join(dst, '_static', 'hpx_nav.js'), 'w',
              encoding='utf-8') as f:
        f.write(js)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
