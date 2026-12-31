# SPDX-License-Identifier: MIT
"""Others' work in the files a course calls its own: the licence check's text scan (issue #161).

check.py trusts the inventory: a file that matches a pattern of origin "course" or "generated" is
taken to be the course's. This module reads every such text file, and every exact entry of those
origins too, and fails when it finds either of these:

- a mark of another work: an SPDX-License-Identifier the entry's licence does not cover, a licence
  named or quoted (the GNU licences, Apache, BSD, MPL, Creative Commons and others in MARKS), a
  "Licensed under" or "All rights reserved", or a copyright line whose holder is not one of the
  course's (HOLDERS). Text is read with HTML tags taken out, so a mark split by a tag still counts;
- a run of RUN words that the course also ships as others' text: the pages of its manual sets
  (rendered, tags and notice taken out, and their committed sources) and every served text file
  whose entry is origin "upstream" or "source". Such text needs an exact entry of its own, with its
  licence, origin "upstream" and source.

A course allows one sentence or quote in one file with an exception in its inventory, under
"others_text": {"<served path>": [{"text": "<the exact text>", "reason": "<why>"}]}. The text must
be in the file as it reads with tags taken out, a mark or a run must be in it, and only that text is
taken out before the file is read again; anything else in the file still fails. A pattern cannot
have an exception, and nothing turns the scan off for a whole file.

What it cannot do: it finds copied text only when the course ships the same text as others' work.
A passage copied from a web page, a book or a package the course does not ship, with its marks
taken out, passes. It reads text files only; an archive the course builds is not opened. Those stay
with the licence review (LC-1) and the independent licensing review. A pass is technical evidence,
not a legal opinion.
"""
import html
import re
from pathlib import PurePosixPath

# A run of this many words, also found in others' text that the course ships, fails. Chosen on the
# six courses' sites on 2026-12-31 (docs/licensing/review-history.md): the longest run in any file
# the courses wrote themselves was 14 words, and every run of 16 or more was copied text.
RUN = 20
# The shared shell, which every course copies from this repository, under MIT, with the same owner.
# Course code reuses its words (labels, messages) by design, so it is not others' text here. A shell
# file under another licence, such as header-controls.mjs (MIT AND Apache-2.0), still counts.
SHARED_URL = 'https://github.com/snowch-labs/course-and-lab-shared/'
# The folders of a manual set that hold others' text: its pages and their committed sources. The rest
# (NOTICE.md, LICENCES.md, index.json, search.json, pages.json) is the tool's own writing about them.
SET_TEXT = ('pages/', 'source/')
# An exception is one sentence or a short quote, never a page.
EXCEPTION_WORDS = 60
REASON_WORDS = 6
# Suffixes of files the scan reads as pages: their tags are taken out, and with them nothing else.
TEXT_LIMIT = 8_000_000

WORD = re.compile(r"[a-z0-9]+(?:['\u2019][a-z]+)?")
# A tag: the name must follow "<" at once, so "a < b" in code is left alone.
TAG = re.compile(r'<(?:[A-Za-z][A-Za-z0-9:-]*|/[A-Za-z][A-Za-z0-9:-]*|!--|!\[CDATA\[|!DOCTYPE)[^<>]*>|-->|\]\]>')
JS_ESCAPE = re.compile(r'\\(?:u\{?([0-9A-Fa-f]{2,6})\}?|x([0-9A-Fa-f]{2})|([nrt])|(.))', re.S)
FOOTER = re.compile(r'<footer\b[^>]*\bclass="[^"]*\bman-notice\b[^"]*"[^>]*>.*?</footer>', re.S | re.I)


def phrase(*words):
    """A regex for words in this order with anything but letters and digits between them, so a
    comment marker, a line break or a tag between two words does not hide a phrase."""
    return r'[\W_]+'.join(words)


# (label, regex, the licence ids that cover it, kind). A mark is covered when the file's entry has an
# id that starts with one of these (case ignored); None: only an exception covers it. A "body" mark is
# the wording of a licence or of a notice that grants it; a "name" mark names a licence or a holder.
# A notice of the course (the inventory's "notices") names others' licences and holders by design, so
# there only body marks count; the run test reads it all the same. Short names (GNU GPL, MPL) count
# only as "GNU GPL" or "under the GPL": a bare id in a file name or a hash is not a mark.
GNU = ('GPL', 'LGPL', 'AGPL')
UNDER = r'(?:licen[cs]ed|released|distributed|available|offered)[\s-]+under'
MARKS = [
    ('the GNU licence', phrase('gnu', r'(?:(?:lesser|library|affero)[\W_]+)?general', 'public', r'licen[cs]e'),
     GNU, 'name'),
    ('the GNU licence', r'\bgnu[\s-]+(?:a|l)?gpl\b', GNU, 'name'),
    ('the GNU licence', r'\bunder[\s-]+(?:the[\s-]+)?(?:gnu[\s-]+)?(?:a|l)?gpl\b', GNU, 'name'),
    ('the GNU Free Documentation Licence', phrase('free', 'documentation', r'licen[cs]e'), ('GFDL',), 'name'),
    ('a GNU licence notice', phrase('this', r'(?:program|library|file|documentation)', 'is', 'free', 'software'),
     GNU, 'body'),
    ('a GNU licence notice', phrase('you', 'can', 'redistribute', 'it', 'and', 'or', 'modify'), GNU, 'body'),
    ('the Apache License', phrase('apache', r'licen[cs]e'), ('Apache-',), 'name'),
    ('a BSD licence', phrase('redistribution', 'and', 'use', 'in', 'source', 'and', 'binary', 'forms'),
     ('BSD-',), 'body'),
    ('a BSD licence', r'\bbsd(?:[\s-]+\d[\s-]*clause)?[\s-]+licen[cs]e', ('BSD-',), 'name'),
    ('the MIT licence', phrase('permission', 'is', 'hereby', 'granted'), ('MIT', 'X11', 'ISC'), 'body'),
    ('the MIT licence', r'\bmit[\s-]+licen[cs]e', ('MIT',), 'name'),
    ('the Mozilla Public License', phrase('mozilla', 'public', r'licen[cs]e'), ('MPL-',), 'name'),
    ('the Mozilla Public License', r'\bunder[\s-]+(?:the[\s-]+)?mpl\b', ('MPL-',), 'name'),
    ('a Creative Commons licence', phrase('creative', 'commons'), ('CC-', 'CC0'), 'name'),
    ('the Eclipse Public License', phrase('eclipse', 'public', r'licen[cs]e'), ('EPL-',), 'name'),
    ('the CDDL', phrase('common', 'development', 'and', 'distribution', r'licen[cs]e'), ('CDDL-',), 'name'),
    ('the Artistic License', phrase('artistic', r'licen[cs]e'), ('Artistic-',), 'name'),
    ('the Boost Software License', phrase('boost', 'software', r'licen[cs]e'), ('BSL-',), 'name'),
    ('the zlib licence', phrase('provided', r"as[\W_]+is", 'without', 'any', 'express', 'or', 'implied',
                                'warranty'), ('Zlib',), 'body'),
    ('the Python licence', phrase('python', 'software', 'foundation', r'licen[cs]e'), ('PSF-', 'Python-'), 'name'),
    ('"licensed under"', UNDER, None, 'name'),
    ('"licence of this text"', phrase(r'licen[cs]e', 'of', 'this', r'(?:text|file|page|code)'), None, 'name'),
    ('"all rights reserved"', phrase('all', 'rights', 'reserved'), None, 'name'),
]
MARK_RX = [(label, re.compile(rx, re.I), cover, kind) for label, rx, cover, kind in MARKS]
# The licence that "licensed under" names, read from the words after it.
NAMED = [(re.compile(rx, re.I), ids) for rx, ids in (
    (r'\bmit\b', ('MIT',)), (r'\bapache\b', ('Apache-',)), (r'\b(?:gnu|a?gpl|lgpl)\b', GNU),
    (r'\bbsd\b', ('BSD-',)), (r'\bisc\b', ('ISC',)), (r'\b(?:mozilla|mpl)\b', ('MPL-',)),
    (r'creative[\W_]+commons|\bcc[\s-]?(?:by|0)\b', ('CC-', 'CC0')))]
SPDX_LINE = re.compile(r'(?i:SPDX-License-Identifier)[\W_]*:?[ \t]*((?:\(\s*)*[A-Za-z0-9][A-Za-z0-9.+-]*'
                       r'(?:[\s()]+(?:AND|OR|WITH)[\s()]+[A-Za-z0-9][A-Za-z0-9.+-]*)*(?:\s*\))*)')
SPDX_HOLDER = re.compile(r'SPDX-FileCopyrightText[\W_]*:?[ \t]*([^\n]{0,120})', re.I)
# A copyright line: "Copyright (c) 2001", "Copyright 2001", "(C) 2001", "© 2001", "Copyright © Someone".
# "copyright" on its own in prose, or "(c)" in a list, is not one.
COPYRIGHT = re.compile(
    r'(?:copyright[\W_]{0,3}(?:\(c\)|©|&copy;)?[\W_]{0,3}(?=\d{4})|copyright[\W_]{0,3}(?:\(c\)|©)'
    r'|(?<![a-z0-9])\(c\)[ \t]*(?=\d{4})|©[ \t]*(?=[\w]))', re.I)
YEARS = re.compile(r'^[\s\d,–—\-/]*(?:by\b)?', re.I)


def normal(text):
    """Lower case, one space between words, nothing but letters and digits."""
    return ' '.join(re.findall(r'[a-z0-9]+', text.lower()))


def readable(text, page=False):
    """The text as a reader sees it: tags out (each leaves a space), character references and
    script string escapes read. A manual page loses its notice too (page=True), which is the
    manual-set tool's text and checked there."""
    if page:
        text = FOOTER.sub(' ', text)
    text = TAG.sub(' ', text)
    text = html.unescape(text)

    def escape(m):
        code = m.group(1) or m.group(2)
        if code:
            try:
                return chr(int(code, 16))
            except (ValueError, OverflowError):
                return ' '
        if m.group(3):
            return ' '
        return m.group(4)
    return JS_ESCAPE.sub(escape, text)


def words(text):
    return WORD.findall(text.lower())


def covered_ids(licence):
    """The licence ids of the entry, upper case, for MARKS' cover test."""
    return [t.upper() for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9.+-]*', licence or '')
            if t not in ('AND', 'OR', 'WITH')]


def is_holder(text, holders):
    """True when the copyright line's holder, after its years, starts with one of the course's."""
    rest = YEARS.sub('', text)
    rest = normal(rest)
    return any(rest.startswith(h) for h in holders if h)


def marks(text, licence, holders, notice=False):
    """[(label, the words around it)] of every mark in text that the entry's licence does not cover.
    In a notice of the course (notice=True), only body marks count."""
    ids = covered_ids(licence)
    found = []

    def covers(cover):
        return any(i.startswith(c.upper()) for i in ids for c in cover)

    def near(m):
        start = max(0, m.start() - 40)
        return ' '.join(text[start:m.end() + 60].split())

    seen = set()
    for label, rx, cover, kind in MARK_RX:
        if notice and kind != 'body':
            continue
        for m in rx.finditer(text):
            if (label, m.start()) in seen or any(abs(m.start() - x) < 12 for lab, x in seen if lab == label):
                continue
            seen.add((label, m.start()))
            if cover and covers(cover):
                continue
            if cover is None and label == '"licensed under"':
                named = [c for rx2, c in NAMED if rx2.search(text[m.end():m.end() + 50])]
                if named and all(covers(c) for c in named):
                    continue
            found.append((label, near(m)))
    if notice:
        return found
    for m in SPDX_LINE.finditer(text):
        named = [t.upper() for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9.+-]*', m.group(1))
                 if t not in ('AND', 'OR', 'WITH')]
        if not named or any(n not in ids for n in named):
            found.append((f'SPDX-License-Identifier {m.group(1).strip()}', near(m)))
    for m in SPDX_HOLDER.finditer(text):
        if not is_holder(m.group(1), holders):
            found.append(('a copyright line of another holder', near(m)))
    for m in COPYRIGHT.finditer(text):
        if not is_holder(text[m.end():m.end() + 120], holders):
            found.append(('a copyright line of another holder', near(m)))
    return found


def holders_from(text):
    """The holders named on the copyright lines of a licence file, such as the course's LICENSE."""
    names = []
    for m in COPYRIGHT.finditer(text):
        line = text[m.end():].split('\n', 1)[0]
        name = normal(YEARS.sub('', line))
        if name:
            names.append(name)
    return names


class Corpus:
    """Others' text the course ships, as a set of RUN-word runs."""

    def __init__(self, run=RUN):
        self.run = run
        self.runs = {}
        self.sources = 0
        self.words = 0

    def add(self, name, text):
        ws = words(text)
        if len(ws) < self.run:
            return
        self.sources += 1
        self.words += len(ws)
        n = self.run
        for i in range(len(ws) - n + 1):
            self.runs.setdefault(hash(tuple(ws[i:i + n])), name)

    def find(self, text, ignore=()):
        """[(the words of a run, from where)] of each longest stretch in text whose every RUN-word
        window is in the corpus. Windows from the files in ignore do not count."""
        ws = words(text)
        n = self.run

        def source(i):
            where = self.runs.get(hash(tuple(ws[i:i + n])))
            return None if where in ignore else where
        hits, i = [], 0
        while i <= len(ws) - n:
            where = source(i)
            if where is None:
                i += 1
                continue
            j = i + 1
            while j <= len(ws) - n and source(j) is not None:
                j += 1
            hits.append((ws[i:j + n - 1], where))
            i = j + n - 1
        return hits


def is_pattern(key):
    return key.endswith('/') or any(c in key for c in '*?')


def is_set_page(name):
    return name.lower().endswith(('.html', '.htm', '.xhtml'))


def scan(files, entry_of, entries, in_set, holders, exceptions, read_text, notices=(), records=(), run=RUN):
    """Return (errors, notes). files: {served path: Path}; entry_of: {served path: inventory key} for
    files outside manual sets; entries: the inventory's files; in_set: {served path: set folder} of
    manual-set files; holders: the course's copyright holders, normalised; exceptions: the
    inventory's others_text; read_text(path) -> str or None for a file that is not text; notices:
    the course's notices; records: the manual-set tool's records beside each set's checksums.json
    (pages.json, packages.lock), whose quotes of others' licences that tool checks (LC-4), so they
    are compared for runs but not read for marks."""
    errors, notes = [], []
    err = errors.append

    # Exceptions: an exact text, with its reason, for one served file, or for each file of one
    # pattern of the inventory (a credit line the build puts on every page).
    allowed, wanted = {}, {}
    if not isinstance(exceptions, dict):
        err('inventory: "others_text" must map served files or patterns to lists of {"text", "reason"}')
        exceptions = {}
    for key, items in exceptions.items():
        if key in files and key in entry_of:
            targets = [key]
        elif key in entries and is_pattern(key):
            targets = [n for n, k in entry_of.items() if k == key]
        else:
            err(f'others_text {key}: neither a served file outside a manual set nor a pattern of "files"')
            continue
        targets = [n for n in targets if isinstance(entries.get(entry_of[n]), dict)
                   and entries[entry_of[n]].get('origin') in ('course', 'generated')]
        if not targets:
            err(f'others_text {key}: covers no file of origin course or generated, which are the files the '
                'scan reads')
            continue
        if not isinstance(items, list) or not items:
            err(f'others_text {key}: give a list of {{"text", "reason"}}')
            continue
        for item in items:
            text = item.get('text') if isinstance(item, dict) else None
            reason = item.get('reason') if isinstance(item, dict) else None
            if not isinstance(text, str) or not normal(text):
                err(f'others_text {key}: each exception needs its exact "text"')
                continue
            if set(item) - {'text', 'reason'}:
                err(f'others_text {key}: unknown field in an exception')
            if not isinstance(reason, str) or len(re.findall(r'\w{2,}', reason)) < REASON_WORDS:
                err(f'others_text {key}: give the reason for "{text[:60]}", in at least {REASON_WORDS} words')
            if len(normal(text).split()) > EXCEPTION_WORDS:
                err(f'others_text {key}: an exception is one sentence or a short quote, at most '
                    f'{EXCEPTION_WORDS} words; give the file an entry of its own instead')
                continue
            want = ' '.join(readable(text).split())
            wanted[(key, want)] = 0
            for name in targets:
                allowed.setdefault(name, []).append((key, want))

    # Others' text the course ships: manual-set pages and sources, and upstream and source files.
    corpus = Corpus(run)
    for name in sorted(in_set):
        inner = name[len(in_set[name]) + 1:]
        if not inner.startswith(SET_TEXT):
            continue
        text = read_text(files[name])
        if text is not None:
            corpus.add(name, readable(text, page=is_set_page(name)))
    for name, key in sorted(entry_of.items()):
        entry = entries.get(key) or {}
        if not isinstance(entry, dict) or entry.get('origin') != 'upstream':
            continue
        if str((entry.get('upstream') or {}).get('url', '')).startswith(SHARED_URL) and entry.get('licence') == 'MIT':
            continue
        text = read_text(files[name])
        if text is not None:
            corpus.add(name, readable(text))

    scanned = 0
    for name, key in sorted(entry_of.items()):
        entry = entries.get(key)
        if not isinstance(entry, dict) or entry.get('origin') not in ('course', 'generated'):
            continue
        raw = read_text(files[name])
        if raw is None:
            continue
        scanned += 1
        licence = entry.get('licence', '')
        # Each excepted text is cut out, and what is left either side is read on its own, so an
        # exception never joins the words around it into a run.
        notice = name in notices
        embedded = set(entry.get('embeds') or []) if isinstance(entry.get('embeds'), list) else set()
        pieces = [' '.join(readable(raw).split())]
        for exception in allowed.get(name, []):
            key_text = exception[1]
            if any(key_text in piece for piece in pieces):
                wanted[exception] += 1
                if not marks(key_text, licence, holders, notice) and not corpus.find(key_text, embedded):
                    err(f'others_text {exception[0]}: "{key_text[:80]}" has no mark and no run of others\' '
                        'text in it; remove the exception')
                pieces = [part for piece in pieces for part in piece.split(key_text)]
        where = f'{name} (entry {key})' if key != name else name
        for piece in pieces:
            for label, context in ([] if name in records else marks(piece, licence, holders, notice)):
                err(f'{where}: {label}, which its entry ({licence}, origin {entry.get("origin")}) does not '
                    f'cover: "{context}". Give the file an exact entry with its licence and origin, or an '
                    'exception for that text in "others_text" with a reason')
            for run_words, source in corpus.find(piece, embedded):
                shown = ' '.join(run_words[:14]) + (' …' if len(run_words) > 14 else '')
                err(f'{where}: {len(run_words)} words in a row are also in {source}, which the course ships '
                    f'as others\' work: "{shown}". Give the file an exact entry with origin upstream, its '
                    'licence and source, or an exception for that quote in "others_text" with a reason')
    for (key, text), count in wanted.items():
        if not count:
            err(f'others_text {key}: "{text[:80]}" is in none of its files (as read with tags taken out). '
                'An exception quotes the text exactly')
    if scanned == 0:
        err('others\' text: no file of origin course or generated was read. The scan read nothing, '
            'so it cannot pass')
    notes.append(f'read {scanned} files of the course\'s own for others\' marks, and compared them with '
                 f'{corpus.words} words in {corpus.sources} files the course ships as others\' work '
                 f'(runs of {run} words)')
    return errors, notes
