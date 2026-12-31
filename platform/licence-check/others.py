# SPDX-License-Identifier: MIT
"""Others' work in the files a course calls its own: the licence check's text scan (issue #161).

check.py trusts the inventory: a file that matches a pattern of origin "course" or "generated" is
taken to be the course's. This module reads every such file, every file with an exact entry of
those origins, and every licence text and notice (an exact entry of origin "licence-text"). It reads
them as a reader sees them: HTML tags taken out, but a comment's words and the values of every
attribute kept, except those that hold addresses, sizes or drawing data (NOT_TEXT), with srcdoc read
as the page it holds; character references and script string escapes read; Unicode normalised
(NFKC) with invisible format characters (zero-width spaces, soft hyphens) and NUL characters dropped,
as browsers drop them. A byte-order mark
names the encoding (UTF-8, UTF-16, UTF-32); a file with many NUL bytes is read as UTF-16 or UTF-32
when its bytes say so; a file that is not UTF-8 is read as Latin-1 when its name says it is text. A
file that cannot be read as text and is not a picture or an archive fails. An archive is known by
its first bytes or its name and by not reading as text: text is read whatever its first bytes. A
file fails on either of these:

- a mark of another work (MARKS, SPDX_LINE, COPYRIGHT): an SPDX-License-Identifier with an id the
  entry's licence does not name; the name or the wording of another licence; "licensed under" or
  "released under" a licence the entry does not name; "licence of this text"; "all rights reserved";
  or a copyright line (Copyright 2001, (C) 2001, ©, Copr., "Copyright Some Name",
  SPDX-FileCopyrightText) whose holder is not, word for word, one of the course's;
- a run of RUN words in a row that the course also ships as others' text: the pages of its manual
  sets, rendered, with tags and the notice taken out, and their committed sources; and every served
  text file with an entry of origin "upstream", except shared's MIT shell (SHARED_URL). A run in which
  no word contains a letter (only the digits 0 to 9, such as line numbers or a table of zeros) never
  fails (issue #169); a word such as 0x1f or 1e5 holds a letter. A run with even one word that holds a
  letter is judged as before: every word counts, numbers included.

A finding is resolved in one of three ways, each explicit in the inventory:

- an exact entry of origin "upstream", with its licence and source: the file is then not read here,
  and its text joins the text that others' runs are compared with;
- "embeds" on its entry, naming served files with exact "upstream" entries, each with its notice,
  under licences that need no source and that the entry's licence names (check.py checks this).
  Runs whose every source is embedded are allowed, and a page that holds one must link the embedded
  file's notice. A run that is also in copyleft text is never allowed this way;
- an exception: "others_text": {"<served path or a pattern of files>": [{"text": "<exact text>",
  "reason": "<six words or more>", "count": <how many times it may appear, default 1>}]}. The text is
  matched on word boundaries; a mark or a run inside it is allowed, and nothing outside it, so two
  exceptions that together hold one longer run still fail. An exception may not hold a copyleft
  licence's own wording or header (COPYLEFT_HEADER, a copyleft SPDX id), may not overlap a run that
  is also in copyleft text, and holds at most EXCEPTION_WORDS words; a file's exceptions together
  cover at most FILE_EXCEPTION_WORDS words. A pattern key is for a whole sentence the build puts on
  many pages, of PATTERN_EXCEPTION_MIN words or more. A copyleft licence may be named in an
  exception, as a credit names the licence of what it credits.

Licence texts and notices are read in part. Origin "licence-text" is for a plain-text file (.txt,
.md, or no suffix) or a notice page with no script, frame, form, event handler, refresh or
javascript: link in it (ACTIVE), that is one of the course's "notices" or that a notice links or
names (a page must be one of the notices). There only a licence's own wording counts as a mark, and
only when the entry's licence does not name it, with SPDX lines; others' holders are named there by
design. Runs count, except a run that is licence text end to end: every word of it stands in a run
of the licence text the course ships (LICENCE_FILE: licence, copying, notice and copyright files,
and a manual set's licences/ folder; a manual page's notice; a manual page's COPYRIGHT or LICENSE
section). The course's other licence texts do not count, so two cannot vouch for each other. The
records that the manual-set tool keeps beside a set's checksums.json (pages.json, packages.lock,
checksums.json) quote others' licences as evidence, which that tool checks against the sources
(LC-4): they are compared for runs, not read for marks.

The course's holders are those on the first copyright line of its root LICENSE, and names in the
inventory's "holders" with a reason (check.py). A name that only the inventory gives must not be a
holder of others' work the course ships: its manual sets, upstream files, licence texts or notices.

What it cannot do: it finds copied text only when the course ships the same text as others' work. A
passage copied from a web page, a book or a package the course does not ship, with its marks taken
out, passes. So does a copy with a word changed or added in every RUN - 1 words, and a copy in
which no word contains a letter (a table of decimal figures). It reads text
files only: an archive is not opened, and base64 or other encoded text is not decoded. CSS escapes, strings split
in the middle of a word, look-alike letters from other scripts (Cyrillic "е" for "e"), licence
names in other languages and "(c) Someone" with no year are not read as marks. Those stay with the
licence review (LC-1) and the independent licensing review. A pass is technical evidence, not a
legal opinion.
"""
import html
import posixpath
import re
import unicodedata

# A run of this many words, also found in others' text that the course ships, fails. Measured on the
# six courses on 2026-12-31 (docs/licensing/review-history.md): outside the copied passages, the
# longest run was 19 words (a list of manual page names) and configuration lines reached 17; each
# copied passage ran to 150 words or more. At 16, six files in three courses would need an exception.
# Numbers count as words here; a run in which no word contains a letter never fails (Corpus.find's
# letters, #169).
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
# Attributes that hold addresses, sizes, layout or drawing data, not words. Every other attribute is
# read, scripts in event handlers and class names included; srcdoc is read as the page it holds.
NOT_TEXT = {'href', 'src', 'srcset', 'id', 'style', 'rel', 'type', 'width', 'height', 'integrity',
            'crossorigin', 'lang', 'dir', 'media', 'sizes', 'loading', 'decoding', 'xmlns', 'charset',
            'action', 'method', 'for', 'name', 'tabindex', 'colspan', 'rowspan', 'xlink:href', 'viewbox',
            'd', 'points', 'transform', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry',
            'fill', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'opacity', 'offset',
            'fill-rule', 'clip-rule', 'preserveaspectratio', 'version', 'datetime', 'poster', 'data'}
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
    ('a GNU licence notice', phrase('you', r'(?:can|may)', 'redistribute', 'it'), GNU, 'body'),
    ('a GNU licence notice', phrase('as', 'published', 'by', 'the', 'free', 'software', 'foundation'), GNU, 'body'),
    ('a GNU licence notice', phrase('either', 'version') + r'[\W_]+\d[\d.]*[\W_]+(?:of[\W_]+the[\W_]+licen[cs]e[\W_]+)?'
     r'or[\W_]+(?:at[\W_]+your[\W_]+option[\W_]+)?any[\W_]+later[\W_]+version', GNU, 'body'),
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
    phrase('you', r'(?:can|may)', 'redistribute', 'it'),
    phrase('as', 'published', 'by', 'the', 'free', 'software', 'foundation'),
    phrase('any', 'later', 'version'),
    phrase(r'at[\W_]+your', 'option'),
    r'\b\w+' + phrase('', 'is', 'free', 'software') + r'(?=[\s\S]{0,300}' + COPYLEFT_NAME + r'\b)',
    phrase(r'licen[cs]e', 'of', 'this', r'(?:text|file|page|code)'),
    UNDER + r'[\W_]+(?:\w+[\W_]+){0,3}?' + COPYLEFT_NAME + r'\b')), re.I)


# A licence grant's wording. A credit says whose work it is and under which licence; it never needs
# these, so an exception that names a copyleft licence cannot hold them (MPL, EPL, GFDL, LGPL headers).
GRANT = re.compile(r'terms[\W_]+of|subject[\W_]+to|permission[\W_]+is[\W_]+granted|copy[\W_]+distribute|\bmodify'
                   r'|a[\W_]+copy[\W_]+of', re.I)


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
        values = []
        for name, *quoted in ATTRIBUTE.findall(m.group(0)[1:]):
            value = next((v for v in quoted if v), '')
            if not value or name.lower() in NOT_TEXT:
                continue
            # srcdoc holds a whole page, escaped once: read it as one. Its result is escaped again, so
            # the unescape below gives back the words.
            values.append(html.escape(readable(html.unescape(value), page)) if name.lower() == 'srcdoc' else value)
        return ' ' + ' '.join(values) + ' ' if values else ' '
    # Browsers drop NUL characters, so they are dropped here too.
    text = TAG.sub(tag, text.replace('\0', ''))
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


BOMS = ((b'\x00\x00\xfe\xff', 'utf-32-be'), (b'\xff\xfe\x00\x00', 'utf-32-le'), (b'\xef\xbb\xbf', 'utf-8-sig'),
        (b'\xfe\xff', 'utf-16-be'), (b'\xff\xfe', 'utf-16-le'))
# NUL bytes beyond this share of a file mean a wide encoding or binary data, not stray NULs in text.
NUL_SHARE = 0.02


def is_clean(text):
    """True when nearly all of text is printable or white space: a decoding that makes sense."""
    if not text:
        return True
    bad = sum(1 for c in text if unicodedata.category(c) in ('Cc', 'Cs', 'Co', 'Cn') and c not in '\t\n\r\f')
    # A few control characters (a stray byte, a form feed) leave text text; an archive has thousands.
    return bad <= max(16, len(text) // 100)


def decode(name, data):
    """(text, None), or (None, why) for a file that cannot be read as text. A byte-order mark names
    the encoding (UTF-8, UTF-16, UTF-32). Without one, a file with more than NUL_SHARE NUL bytes is
    tried as UTF-16 and UTF-32 and fails when neither makes sense; otherwise it is UTF-8, NUL bytes
    read as spaces, or Latin-1 when the name says text."""
    textual = name.lower().endswith(TEXT_SUFFIXES)
    for bom, codec in BOMS:
        if data.startswith(bom):
            try:
                text = data.decode(codec).lstrip('\ufeff')
            except UnicodeDecodeError:
                return None, f'it starts with a {codec} byte-order mark but is not {codec} text'
            return (text.replace('\0', ''), None) if is_clean(text) else (None, f'it is not {codec} text')
    if data.count(b'\0') > len(data) * NUL_SHARE:
        # Without a mark, a wide encoding is known by where its NUL bytes stand: text in a Latin
        # script has its high bytes NUL. A file whose NUL bytes stand elsewhere fails.
        for codec, width, spots in (('utf-32-le', 4, (1, 2, 3)), ('utf-32-be', 4, (0, 1, 2)),
                                    ('utf-16-le', 2, (1,)), ('utf-16-be', 2, (0,))):
            if len(data) % width:
                continue
            high = [data[i] for i in range(len(data)) if i % width in spots]
            if high.count(0) < len(high) * 0.9:
                continue
            try:
                text = data.decode(codec)
            except UnicodeDecodeError:
                continue
            if is_clean(text) and '\0' not in text:
                return text, None
        return None, 'it holds NUL bytes, so it is not text'
    if b'\0' in data and not textual:
        return None, 'it holds NUL bytes, so it is not text'
    data = data.replace(b'\0', b'')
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
    """None when name may be one of the course's holders, or why not. A name that starts with a
    well-known holder of others' work ("Free Software Foundation Inc") is refused."""
    words_ = normal(name).split()
    if len(words_) < 2:
        return 'give the full name, of two words or more'
    bare = ' '.join(words_[1:] if words_[0] == 'the' else words_)
    for other in OTHER_HOLDERS:
        other = other[4:] if other.startswith('the ') else other
        if bare == other or bare.startswith(other + ' '):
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
    for m in SPDX_LINE.finditer(text):
        named = [t.upper() for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9.+-]*', m.group(1))
                 if t not in ('AND', 'OR', 'WITH')]
        if not named or any(n not in ids for n in named):
            found.append((f'SPDX-License-Identifier {m.group(1).strip()}', m.start(), m.end()))
    if notice:
        return found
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

    def find(self, text, ignore=frozenset(), letters=0):
        """[(start, end, number of words, sources)] of each longest stretch of text whose every
        RUN-word window is in the corpus, in a file outside ignore: character offsets in text, and
        every file a window is in. A stretch with fewer than letters words that contain a letter (not
        only the digits 0 to 9) is left out, and the stretches that start inside it are still found:
        scan() passes 1, so a run in which no word contains a letter never fails (issue #169)."""
        spans = [(m.start(), m.end(), m.group(0)) for m in WORD.finditer(text.lower())]
        ws = [w for _, _, w in spans]
        n = self.run

        def sources(i):
            have = self.runs.get(hash(tuple(ws[i:i + n])))
            have = () if have is None else (have,) if isinstance(have, str) else have
            return tuple(h for h in have if h not in ignore)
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
            # Count from the words matched, never from a slice of text: a character such as "İ" is
            # longer in lower case, so text's offsets drift from those of text.lower().
            if letters and sum(1 for w in ws[i:last + 1] if not w.isdigit()) < letters:
                # Look again from the first window that ended this stretch, so a run that starts
                # inside it is still found.
                i = j
                continue
            hits.append((spans[i][0], spans[last][1], last - i + 1, every))
            i = last + 1
        return hits


# A licence text or notice is plain text, or a notice page with no script, frame or form in it.
LICENCE_TEXT_SUFFIXES = ('.txt', '.md', '.html', '.htm')  # or no suffix: COPYING, LICENSE
ACTIVE = re.compile(r'<(?P<element>script|iframe|frame|form|object|embed|template|input|button|textarea)\b'
                    r'|<[^>]*\s(?P<handler>on[a-z]+)\s*=|(?P<refresh>http-equiv\s*=\s*["\']?\s*refresh)'
                    r'|(?P<link>javascript\s*:)', re.I)


def active_content(raw):
    """What active content a notice page holds, in words, or None."""
    match = ACTIVE.search(raw)
    if not match:
        return None
    if match['element']:
        element = match["element"].lower()
        return f'{"an" if element[0] in "aeiou" else "a"} <{element}> element'
    if match['handler']:
        return f'an event handler ({match["handler"].lower()}=)'
    if match['refresh']:
        return 'a meta refresh'
    return 'a javascript: link'



# A file of licence text that the course ships: a licence, a copying or notice file, a Debian
# copyright file, or anything in a licences/ folder.
LICENCE_FILE = re.compile(r'(?:^|/)licen[cs]es/|(?:^|/)[^/]*(?:licen[cs]e|copying|notice|copyright)[^/]*$', re.I)
# A manual page's own licence: its COPYRIGHT, LICENSE or COPYING section, rendered or in roff.
LICENCE_WORD = r'(?:copyright|licen[cs]e|licen[cs]ing|copying)'
LICENCE_HEADING = LICENCE_WORD + r'(?:[\s,&]+(?:and\s+)?' + LICENCE_WORD + ')?'
LICENCE_SECTION = (
    re.compile(r'<h([1-3])\b[^>]*>\s*' + LICENCE_HEADING + r'\s*</h\1>(.*?)(?=<h[1-3]\b|<footer\b|\Z)', re.I | re.S),
    re.compile(r'^\.SH[ \t]+"?' + LICENCE_HEADING + r'"?[ \t]*\n(.*?)(?=^\.SH\b|\Z)', re.I | re.S | re.M))


def licence_sections(name, text):
    """The text of a manual page's licence sections."""
    rx = LICENCE_SECTION[0] if is_set_page(name) else LICENCE_SECTION[1]
    return ' '.join(m.group(m.lastindex) for m in rx.finditer(text))


def licence_text_problem(name, raw, reached, listed):
    """None when a file of origin licence-text is one, or why not."""
    base = posixpath.basename(name).lower()
    if '.' in base and not base.endswith(LICENCE_TEXT_SUFFIXES):
        return 'it is not a text file (.txt, .md) or a notice page'
    if is_set_page(name):
        if not listed:
            return 'a page of that origin must be one of the course\'s "notices"'
        active = active_content(raw) if raw is not None else None
        if active:
            return f'it holds {active}, so it is not a notice page'
    if not reached:
        return 'it is not one of the course\'s "notices", and no notice links or names it'
    return None


def covered(corpus, text):
    """True when every word of text stands in a run that corpus holds: the text is made, end to end,
    of pieces of the corpus's files (a licence text whose holder line differs from the copy shipped
    is still covered, piece by piece)."""
    spans = [(m.start(), m.end()) for m in WORD.finditer(text.lower())]
    found = corpus.find(text)
    return bool(spans) and all(any(a <= start and end <= b for a, b, _, _ in found) for start, end in spans)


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
         notices=(), records=(), run=RUN, listed=()):
    """Return (errors, notes).

    files: {served path: Path}; entry_of: {served path: inventory key} for files outside manual sets;
    entries: the inventory's files; in_set: {served path: set folder} of manual-set files; holders: the
    course's copyright holders, normalised; exceptions: the inventory's others_text; binary(name,
    path): True for a picture or an archive, which is not read; is_copyleft(licence): True for a
    licence that needs its source; links(name): the served files that a page links, for embeds'
    notices; notices: the inventory's notices; records: the manual-set tool's records; listed: the
    holders that only the inventory gives (not the course's LICENSE), which must not be holders of
    others' work that the course ships."""
    errors, notes = [], []
    err = errors.append
    rx = holder_rx(holders)

    def entry_at(name):
        entry = entries.get(entry_of.get(name))
        return entry if isinstance(entry, dict) else {}

    def notice_file(name):
        """A licence text or notice: an exact entry of origin licence-text."""
        return entry_of.get(name) == name and entry_at(name).get('origin') == 'licence-text'

    def read(name):
        """(text, why not)."""
        path = files[name]
        if path.stat().st_size > TEXT_LIMIT:
            return None, f'over {TEXT_LIMIT // 1_000_000} MB, too large to read'
        return decode(name, path.read_bytes())

    # Others' text the course ships: manual-set pages and sources, and upstream files.
    # Licence text the course ships (LICENCE_FILE, and the notice of each manual page): a run in a
    # licence text or notice is allowed when every word of it is licence text found there too.
    corpus, licences, unread, theirs = Corpus(run), Corpus(run), [], []
    for name in sorted(in_set):
        inner = name[len(in_set[name]) + 1:]
        if binary(name, files[name]) or not (inner.startswith(SET_TEXT) or LICENCE_FILE.search(inner)):
            continue
        text, why = read(name)
        if text is not None and LICENCE_FILE.search(inner):
            licences.add(name, readable(text, page=False))
        if text is not None and is_set_page(name) and FOOTER.search(text):
            licences.add(name + ' (its notice)', readable(FOOTER.search(text).group(0)))
        if text is not None and inner.startswith(SET_TEXT):
            licences.add(name + ' (its licence section)', readable(licence_sections(name, text), page=True))
        if not inner.startswith(SET_TEXT):
            continue
        if text is None:
            unread.append(f'{name} ({why})')
        else:
            # A page names its licence in its notice; a source, or a page without a notice, counts as
            # copyleft, which errs on the side of keeping copyleft text out of exceptions.
            footer = FOOTER.search(text) if is_set_page(name) else None
            copyleft = not footer or bool(re.search(COPYLEFT_NAME + r'\b|general[\W_]+public', footer.group(0), re.I))
            corpus.add(name, readable(text, page=is_set_page(name)), copyleft=copyleft)
            theirs.append((name, text))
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
            theirs.append((name, text))
            if LICENCE_FILE.search(name):
                licences.add(name, readable(text))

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
            grant = re.search(COPYLEFT_NAME + r'\b', want, re.I) and GRANT.search(want)
            header = COPYLEFT_HEADER.search(want) or grant or next(
                (m for m in SPDX_LINE.finditer(want) if is_copyleft(m.group(1))), None)
            if header:
                err(f'others_text {key}: "{text[:80]}" holds a copyleft licence\'s own wording or header '
                    f'("{header.group(0)[:40]}"). Copyleft text needs an exact entry of its own, with its source')
                continue
            used[(key, want)] = [0, 0]
            for name in targets:
                allowed.setdefault(name, []).append((key, want, count, size))

    # What the course's notices link: a page's links, or the paths that a text notice names.
    reached = set(notices)
    texts = sorted(n for n in entry_of if notice_file(n))
    for name in sorted(set(notices) & set(files)):
        if is_set_page(name):
            if links is not None:
                reached |= links(name) - {None}
            continue
        text, _ = read(name)
        folder = posixpath.dirname(name)
        for other in texts:
            if text and posixpath.relpath(other, folder or '.') in text:
                reached.add(other)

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
        if notice:
            problem = licence_text_problem(name, raw, name in reached, name in notices)
            if problem:
                err(f'{name}: has an entry of origin licence-text, but {problem}. That origin is for the '
                    'licence texts and notices that the course\'s notices list, not for others\' work or '
                    'the course\'s own pages and code')
        if raw is None:
            err(f'{name}: {why}, so the scan of others\' text cannot read it. A file of the course\'s own '
                'must be text, a picture or an archive; give anything else an exact entry of its own')
            continue
        scanned += 1
        licence = entry.get('licence', '')
        embeds = set(entry.get('embeds') or []) if isinstance(entry.get('embeds'), list) else set()
        text = readable(raw)
        where = f'{name} (entry {key})' if key != name else name
        if notice:
            theirs.append((name, raw))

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
        for a, b, size, sources in corpus.find(text, letters=1):
            if notice:
                if covered(licences, text[a:b]):
                    continue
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

    # A holder that only the inventory gives must not be a holder of others' work the course ships.
    for holder in listed:
        rx_one = holder_rx([holder])
        where_found = next((name for name, text in theirs
                            for m in list(COPYRIGHT.finditer(text)) + list(SPDX_HOLDER.finditer(text))
                            if is_holder(text[m.end():m.end() + 160], rx_one)), None)
        if where_found:
            err(f'inventory: holder "{holder}" is a holder of others\' work the course ships ({where_found}); '
                'it cannot be the course\'s')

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
