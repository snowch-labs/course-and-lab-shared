# SPDX-License-Identifier: MIT
"""Others' work in the files a course calls its own: the licence check's text scan (issue #161).

check.py trusts the inventory: a file that matches a pattern of origin "course" or "generated" is
taken to be the course's. This module reads every such file, and every file with an exact entry of
those origins too. It reads them as a reader sees them: HTML tags taken out, but a comment's words
and the text of attributes that readers see or that carry text (title, alt, aria-*, placeholder,
value, label, content, data-*) kept; character references and script string escapes read; Unicode
normalised (NFKC) with invisible format characters (zero-width spaces, soft hyphens) dropped. A
file that is not UTF-8 is read as Latin-1 when its name says it is text; a file that cannot be read
as text and is not a picture or an archive fails. It fails on either of these:

- a mark of another work (MARKS, SPDX_LINE, COPYRIGHT): an SPDX-License-Identifier with an id the
  entry's licence does not name; the name or the wording of another licence; "licensed under" or
  "released under" a licence the entry does not name; "licence of this text"; "all rights reserved";
  or a copyright line (Copyright 2001, (C) 2001, ©, Copr., "Copyright Some Name",
  SPDX-FileCopyrightText) whose holder is not, word for word, one of the course's;
- a run of RUN words in a row that the course also ships as others' text: the pages of its manual
  sets, rendered, with tags and the notice taken out, and their committed sources; and every served
  text file with an entry of origin "upstream", except shared's MIT shell (SHARED_URL).

A finding is resolved in one of three ways, each explicit in the inventory:

- an exact entry of origin "upstream", with its licence and source: the file is then not read here,
  and its text joins the text that others' runs are compared with;
- "embeds" on its entry, naming served files with exact "upstream" entries, each with its notice,
  under licences that need no source and that the entry's licence names (check.py checks this).
  Runs whose every source is embedded are allowed, and a page that holds one must link the embedded
  file's notice. A run that is also in copyleft text is never allowed this way;
- an exception: "others_text": {"<served path or a pattern of files>": [{"text": "<exact text>",
  "reason": "<six words or more>", "count": <how many times it may appear, default 1>}]}. The text is
  matched on word boundaries; a mark or a run inside it is allowed, and nothing outside it. A run is
  allowed only when it lies wholly inside the excepted text. An exception may not hold a copyleft
  licence's own wording or header (MARKS of kind "body" for the GNU licences, a copyleft SPDX id,
  "licence of this text", "licensed under" a copyleft licence), may not overlap a run that is also in
  copyleft text, and holds at most EXCEPTION_WORDS words; a file's exceptions together cover at most
  FILE_EXCEPTION_WORDS words. A pattern key is for a whole sentence the build puts on many pages, of
  PATTERN_EXCEPTION_MIN words or more. A copyleft licence may be named in an exception, as a credit
  names the licence of what it credits.

Two kinds of file are read in part. A notice (listed in the inventory's "notices" and with an exact
entry of origin "licence-text") names others' licences and holders by design: only a licence's own
wording counts there, and runs count as anywhere. The records that the manual-set tool keeps beside a
set's checksums.json (pages.json, packages.lock, checksums.json) quote others' licences as evidence,
which that tool checks against the sources (LC-4): they are compared for runs, not read for marks.

What it cannot do: it finds copied text only when the course ships the same text as others' work. A
passage copied from a web page, a book or a package the course does not ship, with its marks taken
out, passes. So does a copy with a word changed or added in every RUN - 1 words. It reads text files
only: an archive the course builds is not opened, and base64 or other encoded text is not decoded.
CSS escapes, strings split in the middle of a word, look-alike letters from other scripts (Cyrillic
"е" for "e"), licence names in other languages and "(c) Someone" with no year are not read as marks.
Those stay with the licence review (LC-1) and the independent licensing review. A pass is technical
evidence, not a legal opinion.
"""
import html
import re
import unicodedata

# A run of this many words, also found in others' text that the course ships, fails. Measured on the
# six courses on 2026-12-31 (docs/licensing/review-history.md): outside the copied passages, the
# longest run was 19 words (a list of manual page names) and configuration lines reached 17; each
# copied passage ran to 150 words or more. At 16, six files in three courses would need an exception.
RUN = 20
# The shared shell, which every course copies from this repository, under MIT, with the same owner.
# Course code reuses its words (labels, messages) by design, so it is not others' text here. A shell
# file under another licence, such as header-controls.mjs (MIT AND Apache-2.0), still counts.
SHARED_URL = 'https://github.com/snowch-labs/course-and-lab-shared/'
# The folders of a manual set that hold others' text: its pages and their committed sources. The rest
# (NOTICE.md, LICENCES.md, index.json, search.json, pages.json) is the tool's own writing about them.
SET_TEXT = ('pages/', 'source/')
# An exception is one sentence or a short quote, never a page; a file's exceptions together are not
# a page either. A pattern's exception is a whole sentence, never a bare licence name.
EXCEPTION_WORDS = 60
FILE_EXCEPTION_WORDS = 60
PATTERN_EXCEPTION_MIN = 8
REASON_WORDS = 6
# A file larger than this is not read: a file of the course's own fails, and others' files are named
# in the report. The largest text file the six courses serve is 7.6 MB (gpu-python-lab's ready.json).
TEXT_LIMIT = 64_000_000
# Files whose names say they are text: read as Latin-1 when they are not UTF-8.
TEXT_SUFFIXES = ('.html', '.htm', '.xhtml', '.js', '.mjs', '.cjs', '.css', '.json', '.txt', '.md', '.svg',
                 '.xml', '.csv', '.tsv', '.yml', '.yaml', '.toml', '.ini', '.c', '.h', '.s', '.S', '.py', '.sh',
                 '.rs', '.go', '.rb', '.pl', '.tex', '.rst', '.adoc', '.webmanifest', '.map', '.conf', '.cfg')
# Copyright holders that a course's own work never names as its own: licence stewards and large
# publishers of the software courses teach. A course cannot list them as its holders.
OTHER_HOLDERS = ('free software foundation', 'fsf', 'free software foundation europe',
                 'the regents of the university of california', 'regents of the university of california',
                 'the apache software foundation', 'apache software foundation', 'python software foundation',
                 'the python software foundation', 'mozilla foundation', 'the linux foundation',
                 'linux foundation', 'software in the public interest', 'the free software foundation',
                 'massachusetts institute of technology', 'google', 'google llc', 'google inc',
                 'microsoft', 'microsoft corporation', 'oracle', 'oracle and or its affiliates', 'ibm',
                 'international business machines', 'red hat', 'red hat inc', 'intel corporation', 'apple inc',
                 'meta platforms', 'facebook inc', 'canonical ltd', 'the openssl project', 'openssl project',
                 'internet systems consortium', 'nginx inc', 'f5 inc', 'the netbsd foundation',
                 'the freebsd project', 'unicode inc', 'x consortium', 'the tcpdump group')

WORD = re.compile(r"[a-z0-9]+(?:['\u2019][a-z]+)?")
# A tag: the name must follow "<" at once, so "a < b" in code is left alone. A comment's markers go,
# and its words stay: a licence header in a comment is read like any text. A tag gives way to the
# values of the attributes in SHOWN. This reads text for a check; it is not an HTML sanitiser, and
# nothing it returns is shown to anyone as HTML.
TAG = re.compile(r'<!--|--!?>|<!\[CDATA\[|\]\]>|<(?:/?[A-Za-z][A-Za-z0-9:-]*|!DOCTYPE)(?:\s[^<>]*)?/?>', re.I)
ATTRIBUTE = re.compile(r'([A-Za-z_:][-\w:.]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s"\'=<>`]+))')
SHOWN = ('title', 'alt', 'placeholder', 'value', 'label', 'content', 'summary', 'abbr')
JS_ESCAPE = re.compile(r'\\(?:u\{?([0-9A-Fa-f]{2,6})\}?|x([0-9A-Fa-f]{2})|([nrt])|(.))', re.S)
FOOTER = re.compile(r'<footer\b[^>]*\bclass="[^"]*\bman-notice\b[^"]*"[^>]*>.*?</footer>', re.S | re.I)


def phrase(*words):
    """A regex for words in this order with anything but letters and digits between them, so a
    comment marker, a line break or a tag between two words does not hide a phrase."""
    return r'[\W_]+'.join(words)


# (label, regex, the licence ids that cover it, kind). A mark is covered when the file's entry has an
# id that starts with one of these (case ignored); None: only an exception covers it. A "body" mark is
# the wording of a licence or of a notice that grants it; a "name" mark names a licence or a holder.
# In a notice only body marks count; the run test reads it all the same. Short names (GNU GPL, MPL)
# count only as "GNU GPL" or "under the GPL": a bare id in a file name or a hash is not a mark.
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
SPDX_HOLDER = re.compile(r'SPDX-FileCopyrightText[\W_]*:?[ \t]*', re.I)
# A copyright line: "Copyright (c) 2001", "Copyright 2001", "(C) 2001", "© 2001", "Copyright © Someone",
# "Copr. 2001", and "Copyright Some Name" with two capitalised words and no year. "copyright" on its
# own in prose, or "(c)" in a list, is not one.
COPYRIGHT = re.compile(
    r'(?i:copyright[\W_]{0,3}(?:\(c\)|©|&copy;)?[\W_]{0,3}(?=\d{4})|copyright[\W_]{0,3}(?:\(c\)|©)'
    r'|(?<![a-z0-9])\(c\)[ \t]*(?=\d{4})|©[ \t]*(?=[\w])|\bcopr\.[ \t]*)'
    r'|\bCopyright[ \t]+(?=[A-Z][\w-]*[ \t]+[A-Z])')
YEARS = re.compile(r'^[\s\d,–—\-/]*(?:by\b)?\s*', re.I)
# A copyleft licence's own wording or header, which an exception may not hold.
COPYLEFT_NAME = r'(?:gnu|a?gpl|lgpl|gfdl|mpl|mozilla|eclipse|epl|cddl|eupl|osl)'
COPYLEFT_HEADER = re.compile('|'.join((
    phrase('this', r'(?:program|library|file|documentation)', 'is', 'free', 'software'),
    phrase('you', 'can', 'redistribute', 'it', 'and', 'or', 'modify'),
    phrase(r'licen[cs]e', 'of', 'this', r'(?:text|file|page|code)'),
    UNDER + r'[\W_]+(?:\w+[\W_]+){0,3}?' + COPYLEFT_NAME + r'\b')), re.I)


def normal(text):
    """Lower case, one space between words, nothing but letters and digits."""
    return ' '.join(re.findall(r'[a-z0-9]+', unicodedata.normalize('NFKC', text).lower()))


def visible(text):
    """NFKC, without format characters (zero-width spaces, soft hyphens and the like)."""
    text = unicodedata.normalize('NFKC', text)
    return ''.join(c for c in text if unicodedata.category(c) != 'Cf')


def readable(text, page=False):
    """The text as a reader sees it (see the module's description). A manual page loses its notice
    too (page=True), which is the manual-set tool's text and checked there."""
    if page:
        text = FOOTER.sub(' ', text)

    def tag(m):
        if not m.group(0).startswith('<') or m.group(0).startswith(('<!--', '<![')):
            return ' '
        values = [v for name, *quoted in ATTRIBUTE.findall(m.group(0))
                  for v in quoted if v and (name.lower() in SHOWN or name.lower().startswith(('aria-', 'data-')))]
        return ' ' + ' '.join(values) + ' ' if values else ' '
    text = TAG.sub(tag, text)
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
    text = visible(JS_ESCAPE.sub(escape, text))
    # A tag leaves a space, which must not stand before the stop after a link: "<a>later</a>." reads
    # "later.", so an exception can quote the sentence as a reader sees it.
    return re.sub(r'[ \t]+(?=[.,;:!?)\]])', '', re.sub(r'(?<=[(\[])[ \t]+', '', text))


def decode(name, data):
    """(text, None), or (None, why) for a file that cannot be read as text. UTF-8, with NUL bytes
    read as spaces; Latin-1 when the name says text."""
    textual = name.lower().endswith(TEXT_SUFFIXES)
    if b'\0' in data and not textual:
        return None, 'it holds NUL bytes, so it is not text'
    data = data.replace(b'\0', b' ')
    try:
        return data.decode('utf-8'), None
    except UnicodeDecodeError:
        if textual:
            return data.decode('latin-1'), None
        return None, 'it is not UTF-8 text'


def words(text):
    return WORD.findall(text.lower())


def covered_ids(licence):
    """The licence ids of the entry, upper case, for MARKS' cover test."""
    return [t.upper() for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9.+-]*', licence or '')
            if t not in ('AND', 'OR', 'WITH')]


def holder_problem(name):
    """None when name may be one of the course's holders, or why not."""
    words_ = normal(name).split()
    if len(words_) < 2:
        return 'give the full name, of two words or more'
    if ' '.join(words_) in OTHER_HOLDERS or (words_[0] == 'the' and ' '.join(words_[1:]) in OTHER_HOLDERS):
        return 'it names a well-known holder of others\' work'
    return None


def holder_rx(holders):
    """A regex that matches, at the start of a copyright line's holder, one of the course's holders
    as a whole name: followed by the end of the line, a stop or a bracket, not by more of a name."""
    names = [r'[\W_]+'.join(map(re.escape, h.split())) for h in holders if h]
    if not names:
        return None
    return re.compile(r'(?:' + '|'.join(names) + r')(?=[ \t]*(?:$|\n|[.,;:!?)\]}"\'<(]|-->|\*/))', re.I)


def is_holder(text, rx):
    return bool(rx and rx.match(YEARS.sub('', text)))


def marks(text, licence, rx, notice=False):
    """[(label, start, end)] of every mark in text that the entry's licence does not cover; rx is the
    course's holders (holder_rx). In a notice (notice=True), only body marks count."""
    ids = covered_ids(licence)
    found = []

    def covers(cover):
        return any(i.startswith(c.upper()) for i in ids for c in cover)

    seen = []
    for label, mark_rx, cover, kind in MARK_RX:
        if notice and kind != 'body':
            continue
        for m in mark_rx.finditer(text):
            if any(lab == label and abs(m.start() - x) < 12 for lab, x in seen):
                continue
            seen.append((label, m.start()))
            if cover and covers(cover):
                continue
            if cover is None and label == '"licensed under"':
                named = [c for rx2, c in NAMED if rx2.search(text[m.end():m.end() + 50])]
                if named and all(covers(c) for c in named):
                    continue
            found.append((label, m.start(), m.end()))
    if notice:
        return found
    for m in SPDX_LINE.finditer(text):
        named = [t.upper() for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9.+-]*', m.group(1))
                 if t not in ('AND', 'OR', 'WITH')]
        if not named or any(n not in ids for n in named):
            found.append((f'SPDX-License-Identifier {m.group(1).strip()}', m.start(), m.end()))
    for m in list(SPDX_HOLDER.finditer(text)) + list(COPYRIGHT.finditer(text)):
        if not is_holder(text[m.end():m.end() + 160], rx):
            line = re.split(r'\n|[.;](?=\s|$)', text[m.end():m.end() + 160], maxsplit=1)[0]
            found.append(('a copyright line of another holder', m.start(), m.end() + len(line)))
    return found


def holders_from(text):
    """The holders on the course's own copyright line of a licence file such as LICENSE: the first
    copyright line and the copyright lines right after it, not those of later sections."""
    names, started = [], False
    for line in text.splitlines():
        m = COPYRIGHT.search(line)
        if m and (started or not names):
            name = normal(YEARS.sub('', line[m.end():]))
            if name:
                names.append(name)
            started = True
        elif started and line.strip():
            break
    return names


class Corpus:
    """Others' text the course ships, as RUN-word runs, each with every file it is in."""

    def __init__(self, run=RUN):
        self.run = run
        self.runs = {}
        self.copyleft = set()
        self.sources = 0
        self.words = 0

    def add(self, name, text, copyleft=False):
        ws = words(text)
        if len(ws) < self.run:
            return
        self.sources += 1
        self.words += len(ws)
        if copyleft:
            self.copyleft.add(name)
        n, runs = self.run, self.runs
        for i in range(len(ws) - n + 1):
            h = hash(tuple(ws[i:i + n]))
            have = runs.get(h)
            if have is None:
                runs[h] = name
            elif isinstance(have, str):
                if have != name:
                    runs[h] = (have, name)
            elif name not in have:
                runs[h] = have + (name,)

    def find(self, text):
        """[(start, end, number of words, sources)] of each longest stretch of text whose every
        RUN-word window is in the corpus: character offsets in text, and every file a window is in."""
        spans = [(m.start(), m.end(), m.group(0)) for m in WORD.finditer(text.lower())]
        ws = [w for _, _, w in spans]
        n = self.run

        def sources(i):
            have = self.runs.get(hash(tuple(ws[i:i + n])))
            return () if have is None else (have,) if isinstance(have, str) else have
        hits, i = [], 0
        while i <= len(ws) - n:
            found = sources(i)
            if not found:
                i += 1
                continue
            every, j = set(found), i + 1
            while j <= len(ws) - n:
                more = sources(j)
                if not more:
                    break
                every.update(more)
                j += 1
            last = j + n - 2
            hits.append((spans[i][0], spans[last][1], last - i + 1, every))
            i = last + 1
        return hits


def is_pattern(key):
    return key.endswith('/') or any(c in key for c in '*?')


def is_set_page(name):
    return name.lower().endswith(('.html', '.htm', '.xhtml'))


def occurrences(text, want):
    """The (start, end) of each place where want's words stand in text in order, on word boundaries,
    with any spacing between them."""
    parts = want.split()
    rx = r'\s+'.join(map(re.escape, parts))
    if parts[0][0].isalnum():
        rx = r'(?<![\w])' + rx
    if parts[-1][-1].isalnum():
        rx += r'(?![\w])'
    return [(m.start(), m.end()) for m in re.finditer(rx, text)]


def scan(files, entry_of, entries, in_set, holders, exceptions, binary, is_copyleft, links=None,
         notices=(), records=(), run=RUN):
    """Return (errors, notes).

    files: {served path: Path}; entry_of: {served path: inventory key} for files outside manual sets;
    entries: the inventory's files; in_set: {served path: set folder} of manual-set files; holders: the
    course's copyright holders, normalised; exceptions: the inventory's others_text; binary(name,
    path): True for a picture or an archive, which is not read; is_copyleft(licence): True for a
    licence that needs its source; links(name): the served files that a page links, for embeds'
    notices; notices: the inventory's notices; records: the manual-set tool's records."""
    errors, notes = [], []
    err = errors.append
    rx = holder_rx(holders)

    def entry_at(name):
        entry = entries.get(entry_of.get(name))
        return entry if isinstance(entry, dict) else {}

    def notice_file(name):
        return name in notices and entry_of.get(name) == name and entry_at(name).get('origin') == 'licence-text'

    def read(name):
        """(text, why not)."""
        path = files[name]
        if path.stat().st_size > TEXT_LIMIT:
            return None, f'over {TEXT_LIMIT // 1_000_000} MB, too large to read'
        return decode(name, path.read_bytes())

    # Others' text the course ships: manual-set pages and sources, and upstream files.
    corpus, unread = Corpus(run), []
    for name in sorted(in_set):
        if not name[len(in_set[name]) + 1:].startswith(SET_TEXT) or binary(name, files[name]):
            continue
        text, why = read(name)
        if text is None:
            unread.append(f'{name} ({why})')
        else:
            # A page names its licence in its notice; a source, or a page without a notice, counts as
            # copyleft, which errs on the side of keeping copyleft text out of exceptions.
            footer = FOOTER.search(text) if is_set_page(name) else None
            copyleft = not footer or bool(re.search(COPYLEFT_NAME + r'\b|general[\W_]+public', footer.group(0), re.I))
            corpus.add(name, readable(text, page=is_set_page(name)), copyleft=copyleft)
    for name in sorted(entry_of):
        entry = entry_at(name)
        if entry.get('origin') != 'upstream' or binary(name, files[name]):
            continue
        if str((entry.get('upstream') or {}).get('url', '')).startswith(SHARED_URL) and entry.get('licence') == 'MIT':
            continue
        text, why = read(name)
        licence = entry.get('licence') or ' AND '.join(str(p.get('licence', '')) for p in entry.get('parts') or []
                                                       if isinstance(p, dict))
        if text is None:
            unread.append(f'{name} ({why})')
        else:
            corpus.add(name, readable(text), copyleft=is_copyleft(licence) or not licence)

    # Exceptions: checked on their own first.
    allowed = {}
    used = {}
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
        targets = [n for n in targets if entry_at(n).get('origin') in ('course', 'generated') or notice_file(n)]
        if not targets:
            err(f'others_text {key}: covers no file that the scan reads')
            continue
        if not isinstance(items, list) or not items:
            err(f'others_text {key}: give a list of {{"text", "reason"}}')
            continue
        for item in items:
            text = item.get('text') if isinstance(item, dict) else None
            reason = item.get('reason') if isinstance(item, dict) else None
            count = item.get('count', 1) if isinstance(item, dict) else 1
            if not isinstance(text, str) or not normal(text):
                err(f'others_text {key}: each exception needs its exact "text"')
                continue
            if set(item) - {'text', 'reason', 'count'}:
                err(f'others_text {key}: unknown field in an exception')
            if not isinstance(reason, str) or len(re.findall(r'\w{2,}', reason)) < REASON_WORDS:
                err(f'others_text {key}: give the reason for "{text[:60]}", in at least {REASON_WORDS} words')
            if not isinstance(count, int) or isinstance(count, bool) or count < 1:
                err(f'others_text {key}: "count" is how many times the text may appear in a file, 1 or more')
                continue
            size = len(normal(text).split())
            if size > EXCEPTION_WORDS:
                err(f'others_text {key}: an exception is one sentence or a short quote, at most '
                    f'{EXCEPTION_WORDS} words; give the file an entry of its own instead')
                continue
            if is_pattern(key) and size < PATTERN_EXCEPTION_MIN:
                err(f'others_text {key}: an exception for a pattern is a whole sentence of at least '
                    f'{PATTERN_EXCEPTION_MIN} words, never a bare name: "{text[:60]}"')
                continue
            want = ' '.join(readable(text).split())
            header = COPYLEFT_HEADER.search(want) or next(
                (m for m in SPDX_LINE.finditer(want) if is_copyleft(m.group(1))), None)
            if header:
                err(f'others_text {key}: "{text[:80]}" holds a copyleft licence\'s own wording or header '
                    f'("{header.group(0)[:40]}"). Copyleft text needs an exact entry of its own, with its source')
                continue
            used[(key, want)] = [0, 0]
            for name in targets:
                allowed.setdefault(name, []).append((key, want, count, size))

    scanned, embedded_used = 0, {}
    for name in sorted(entry_of):
        entry = entry_at(name)
        notice = notice_file(name)
        if entry.get('origin') not in ('course', 'generated') and not notice:
            continue
        key = entry_of[name]
        if binary(name, files[name]):
            continue
        raw, why = read(name)
        if raw is None:
            err(f'{name}: {why}, so the scan of others\' text cannot read it. A file of the course\'s own '
                'must be text, a picture or an archive; give anything else an exact entry of its own')
            continue
        scanned += 1
        licence = entry.get('licence', '')
        embeds = set(entry.get('embeds') or []) if isinstance(entry.get('embeds'), list) else set()
        text = readable(raw)
        where = f'{name} (entry {key})' if key != name else name

        # Where the file's exceptions stand.
        cut, total = [], 0
        for k, want, count, size in allowed.get(name, []):
            places = occurrences(text, want)
            if not places:
                continue
            used[(k, want)][0] += 1
            if len(places) > count:
                err(f'others_text {k}: "{want[:60]}" is in {name} {len(places)} times, more than its count '
                    f'({count})')
            total += size * len(places)
            cut += [(a, b, (k, want)) for a, b in places]
        if total > FILE_EXCEPTION_WORDS:
            err(f'{where}: its exceptions cover {total} words, more than {FILE_EXCEPTION_WORDS}. Give the file '
                'an entry of its own instead')

        def inside(a, b):
            return next((e for s, t, e in cut if s <= a and b <= t), None)

        for label, a, b in ([] if name in records else marks(text, licence, rx, notice)):
            hit = inside(a, b)
            if hit:
                used[hit][1] += 1
                continue
            context = ' '.join(text[max(0, a - 40):b + 60].split())
            err(f'{where}: {label}, which its entry ({licence}, origin {entry.get("origin")}) does not '
                f'cover: "{context}". Give the file an exact entry with its licence and origin, or an '
                'exception for that text in "others_text" with a reason')
        for a, b, size, sources in corpus.find(text):
            copyleft = sources & corpus.copyleft
            if sources <= embeds and not copyleft:
                for source in sources:
                    embedded_used.setdefault(source, set()).add(name)
                continue
            for s, t, e in cut:
                if s < b and a < t and copyleft:
                    err(f'others_text {e[0]}: "{e[1][:60]}" overlaps a run that is also in copyleft text '
                        f'({", ".join(sorted(copyleft))}). An exception cannot allow copyleft text')
            hit = inside(a, b)
            if hit and not copyleft:
                used[hit][1] += 1
                continue
            shown = ' '.join(words(text[a:b])[:14]) + (' …' if size > 14 else '')
            err(f'{where}: {size} words in a row are also in {", ".join(sorted(sources)[:3])}, which the course '
                f'ships as others\' work: "{shown}". Give the file an exact entry with origin upstream, its '
                'licence and source, or an exception for that quote in "others_text" with a reason')
    for (key, want), (found, excused) in used.items():
        if not found:
            err(f'others_text {key}: "{want[:80]}" is in none of its files (as read with tags taken out). '
                'An exception quotes the text exactly')
        elif not excused:
            err(f'others_text {key}: "{want[:80]}" has no mark and no run of others\' text in it; remove '
                'the exception')

    # A page that holds embedded text links the embedded file's notice.
    for source, pages in sorted(embedded_used.items()):
        notice = entry_at(source).get('notice')
        for page in sorted(pages):
            if not is_set_page(page):
                err(f'{page}: holds text of {source}, which it embeds, but is not a page that can link its '
                    'notice. Give the file an exact entry of its own')
            elif not notice or (links is not None and notice not in links(page) - {None}):
                err(f'{page}: holds text of {source}, which it embeds, but does not link its notice ({notice})')

    if scanned == 0:
        err('others\' text: no file of origin course or generated was read. The scan read nothing, '
            'so it cannot pass')
    notes.append(f'read {scanned} files of the course\'s own for others\' marks, and compared them with '
                 f'{corpus.words} words in {corpus.sources} files the course ships as others\' work '
                 f'(runs of {run} words)')
    if unread:
        notes.append(f'not read as others\' text ({len(unread)}): {"; ".join(unread[:20])}')
    return errors, notes
