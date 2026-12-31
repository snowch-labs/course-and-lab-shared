# SPDX-License-Identifier: MIT
"""Tests of the scan for others' marks and text in the course's own files (others.py, issue #161).

Every case that load-balancing-lab#58's review planted in a built site is here, with made-up text
in place of the manuals it quoted: a GPL-3.0 SPDX line, another holder's copyright line, an Apache
notice, paragraphs quoted from manual pages whose sources are roff, XML and plain text (the
keepalived, nginx, ipvsadm and haproxy cases), a file with an exact entry of origin course, a
missing site, and an exception for a credit sentence that must not hide a second mark."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
import others  # noqa: E402
from test_check import Fixture, PASS, PAGE, REPORT, digest  # noqa: E402

LINKS = PAGE.format(up='../../', report=REPORT)
# Made-up manual text, long enough for a run. Each source format puts its markup between the words,
# where the rendered page has none: the tool of #58 compared only the sources and missed the quote.
PROSE = ('The probe interval sets how many seconds pass between two checks of one real server, '
         'and a server that misses three checks in a row is taken out of the pool until it answers again.')
ROFF = ('.TP\n.B probe_interval\nThe probe interval sets how many seconds pass between two\n.I checks\n'
        'of one real server, and a server that misses three checks in a row is taken out of the pool\n'
        '.BR until " it answers again."\n')
XML = ('<directive name="probe_interval"><para>The <emphasis>probe interval</emphasis> sets how many '
       'seconds pass between two <link>checks</link> of one real server, and a server that misses '
       'three checks in a row is taken out of the pool until it answers again.</para></directive>')
RENDERED = ('<!doctype html><title>probe(8)</title><dl><dt><code>probe_interval</code></dt><dd>The '
            '<em>probe interval</em> sets how many seconds pass between two <a href="#c">checks</a> of '
            'one real server, and a server that misses three checks in a row is taken out of the pool '
            'until it answers again.</dd></dl><footer class="man-notice" id="licence-notice">Copyright '
            '2001 Some Author. GNU General Public License, version 2 or later.</footer>')
# A course page that quotes it, with a tag in the middle of the quote.
QUOTE = ('<p>The manual says: <q>The probe interval sets how many seconds pass between two '
         '<code>checks</code> of one real server, and a server that misses three checks in a row is '
         'taken out of the pool until it answers again.</q></p>')


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.course = Fixture(self.tmp.name)
        self.tool = check.MANUAL_CHECK
        check.MANUAL_CHECK = PASS

    def tearDown(self):
        check.MANUAL_CHECK = self.tool
        self.tmp.cleanup()

    def run_check(self, inventory=None):
        return self.course.run(inventory)

    def edited(self, change):
        inventory = copy.deepcopy(self.course.inventory)
        change(inventory)
        return inventory

    def page(self, body, name='lessons/one/index.html'):
        self.course.write(name, LINKS + body)

    def manual(self, inner, text):
        """Add a file to the fixture's manual set, committed and served with the same bytes."""
        for base in (self.course.root, self.course.site):
            path = base / 'manuals' / inner
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text if isinstance(text, bytes) else text.encode())
        listing = self.course.root / 'manuals/checksums.json'
        data = json.loads(listing.read_text())
        data['sha256'][inner] = digest(text if isinstance(text, bytes) else text.encode())
        listing.write_text(json.dumps(data))

    def assertFails(self, errors, *fragments):
        self.assertTrue(errors, 'expected the check to fail')
        joined = '\n'.join(errors)
        for fragment in fragments:
            self.assertIn(fragment, joined)


class ScanTest(Case):
    def test_fixture_passes(self):
        self.assertEqual(self.run_check(), [])

    # Marks of another work in a file the inventory calls the course's own.

    def test_spdx_line_of_another_licence(self):
        self.course.write('lessons/one/index.html', LINKS + '<!-- SPDX-License-Identifier: GPL-3.0-only -->')
        self.assertFails(self.run_check(), 'lessons/one/index.html (entry **/*.html): SPDX-License-Identifier '
                         'GPL-3.0-only')

    def test_spdx_line_of_the_entry_passes(self):
        self.course.write('app.mjs', '// SPDX-License-Identifier: MIT\nimport x from "./x.mjs";\n')
        self.assertEqual(self.run_check(), [])

    def test_gpl_header_in_a_file_with_an_exact_course_entry(self):
        # #58's review: exact entries of origin course or generated were never read.
        self.course.write('app.mjs', '/* This program is free software; you can redistribute it and/or\n'
                          ' * modify it under the terms of the GNU General Public\n * License. */\n'
                          'export const x = 1;\n')
        self.assertFails(self.run_check(), 'app.mjs: a GNU licence notice', 'app.mjs: the GNU licence')

    def test_licence_of_this_text(self):
        # The header of #58's shared-manual.mjs.
        self.course.write('app.mjs', '// Licence of this text: GNU GPL version 2 or later\nexport const x = 1;\n')
        self.assertFails(self.run_check(), 'app.mjs: "licence of this text"', 'app.mjs: the GNU licence')

    def test_copyright_line_of_another_holder(self):
        self.course.write('app.mjs', '// Copyright (c) 2010 Someone Else\nexport const x = 1;\n')
        self.assertFails(self.run_check(), 'app.mjs: a copyright line of another holder')

    def test_copyright_line_of_the_course(self):
        self.course.write('app.mjs', '// Copyright (c) 2026 Example Course\nexport const x = 1;\n')
        self.assertEqual(self.run_check(), [])

    def test_holders_from_the_inventory(self):
        self.course.write('app.mjs', '// Copyright 2026 Example Lab contributors\nexport const x = 1;\n')
        self.assertFails(self.run_check(), 'app.mjs: a copyright line of another holder')
        inventory = self.edited(lambda i: i.update(holders=['Example Lab contributors']))
        self.assertFails(self.run_check(inventory), 'holder "Example Lab contributors" is not on the copyright line')
        inventory = self.edited(lambda i: i.update(holders=[{'name': 'Example Lab contributors', 'reason': (
            'The lab files name the contributors, as the course chose in 2026')}]))
        self.assertEqual(self.run_check(inventory), [])
        # A name on the LICENSE's copyright line needs no reason.
        self.course.write('app.mjs', '// Copyright 2026 Example Course\nexport const x = 1;\n')
        self.assertEqual(self.run_check(self.edited(lambda i: i.update(holders=['Example Course']))), [])

    def test_no_holder_at_all(self):
        (self.course.root / 'LICENSE').unlink()
        self.assertFails(self.run_check(), 'no copyright holder for the course')

    def test_copyright_sign_and_spdx_holder(self):
        self.course.write('app.mjs', '// © 2019 Other Person\n// SPDX-FileCopyrightText: 2020 Other Org\n')
        errors = '\n'.join(self.run_check())
        self.assertEqual(errors.count('a copyright line of another holder'), 2)

    def test_apache_notice(self):
        self.course.write('app.mjs', '// Licensed under the Apache License, Version 2.0 (the "License");\n')
        self.assertFails(self.run_check(), 'app.mjs: the Apache License', 'app.mjs: "licensed under"')

    def test_other_licences_and_notices(self):
        for text, label in (
                ('Redistribution and use in source and binary forms, with or without modification', 'a BSD licence'),
                ('This Source Code Form is subject to the Mozilla Public License, v. 2.0.',
                 'the Mozilla Public License'),
                ('This work is under a Creative Commons Attribution 4.0 licence.', 'a Creative Commons licence'),
                ('Foo Ltd. All rights reserved.', '"all rights reserved"'),
                ('Released under the GNU LGPL, version 2.1.', 'the GNU licence'),
                ('This file is distributed under the BSD licence.', 'a BSD licence'),
                ('This library is free software; you can redistribute it', 'a GNU licence notice')):
            with self.subTest(label=label):
                self.course.write('app.mjs', f'// {text}\n')
                self.assertFails(self.run_check(), f'app.mjs: {label}')

    def test_mit_notice_of_another_holder(self):
        self.course.write('app.mjs', '/* Copyright (c) 2015 Someone Else\n * Permission is hereby granted, free of '
                          'charge, to any person obtaining a copy */\n')
        errors = self.run_check()
        self.assertFails(errors, 'app.mjs: a copyright line of another holder')
        # The MIT wording is covered by the entry's MIT licence; the other holder is what fails.
        self.assertNotIn('the MIT licence', '\n'.join(errors))

    def test_mark_split_by_tags_still_counts(self):
        self.page('<p>Under the GNU <b>General</b> <i>Public</i> License.</p>')
        self.assertFails(self.run_check(), 'lessons/one/index.html (entry **/*.html): the GNU licence')

    def test_bare_ids_in_file_names_are_not_marks(self):
        self.course.write('app.mjs', 'const files = ["licences/GPL-2.0.txt", "cc0887afa4b9", "MPL-2.0.txt"];\n')
        self.assertEqual(self.run_check(), [])

    def test_a_file_with_an_upstream_entry_is_not_read_for_marks(self):
        self.course.write('vendor/lib.js', '// SPDX-License-Identifier: MPL-2.0\nfunction lib() {}\n')
        inventory = self.edited(lambda i: i['files']['vendor/lib.js'].update(
            sha256=digest((self.course.site / 'vendor/lib.js').read_bytes())))
        self.assertEqual(self.run_check(inventory), [])

    # Notices: naming others' licences is their job; licence wording and copied runs still count.

    def as_licence_text(self, inventory):
        inventory['files']['tools/NOTICE.txt']['origin'] = 'licence-text'

    def test_notice_names_licences(self):
        self.course.write('tools/NOTICE.txt', 'grep: GNU GPL version 3 or later. Copyright 2020 Free Software '
                          f'Foundation. zlib: licensed under the zlib licence. {REPORT}\n')
        self.assertEqual(self.run_check(self.edited(self.as_licence_text)), [])

    def test_only_a_licence_text_entry_is_read_as_a_notice(self):
        # Review of #162, S3: a file listed in "notices" with origin course is read like any other.
        self.course.write('tools/NOTICE.txt', 'grep: GNU GPL version 3 or later. Copyright 2020 Free Software '
                          f'Foundation. {REPORT}\n')
        self.assertFails(self.run_check(), 'tools/NOTICE.txt: the GNU licence', 'a copyright line of another holder')
        self.page('<p>Copyright 1989 Free Software Foundation. Licensed under the GNU GPL.</p>')
        inventory = self.edited(lambda i: i['notices'].append('lessons/one/index.html'))
        self.assertFails(self.run_check(inventory), 'lessons/one/index.html (entry **/*.html): the GNU licence')

    def test_licence_text_cannot_be_a_pattern(self):
        self.course.write('legal/A.txt', 'MIT License\n')
        inventory = self.edited(lambda i: i['files'].update(
            {'legal/*.txt': {'licence': 'MIT', 'origin': 'licence-text'}}))
        self.assertFails(self.run_check(inventory), 'legal/*.txt: a pattern cannot be of origin licence-text')

    def test_notice_with_licence_wording(self):
        self.course.write('tools/NOTICE.txt', 'grep. This program is free software; you can redistribute it '
                          f'and/or modify it. {REPORT}\n')
        self.assertFails(self.run_check(self.edited(self.as_licence_text)), 'tools/NOTICE.txt: a GNU licence notice')

    def test_notice_with_a_copied_run(self):
        self.manual('pages/probe.8.html', RENDERED)
        self.course.write('tools/NOTICE.txt', f'{PROSE} {REPORT}\n')
        self.assertFails(self.run_check(self.edited(self.as_licence_text)), 'tools/NOTICE.txt: 35 words in a row')

    # Copied text: runs of RUN words that the course also ships as others' work.

    def test_quote_from_a_rendered_manual_page_roff_source(self):
        # keepalived.conf(5) in #58: a roff source, so only the rendered page has the words in a row.
        self.manual('pages/probe.8.html', RENDERED)
        self.manual('source/probe/probe.8', ROFF)
        self.page(QUOTE)
        self.assertFails(self.run_check(), 'lessons/one/index.html (entry **/*.html): 35 words in a row are '
                         'also in manuals/pages/probe.8.html')

    def test_quote_from_a_rendered_manual_page_xml_source(self):
        # The nginx pages in #58: XML sources matched 1-10% of their rendered runs.
        self.manual('pages/probe-xml.html', RENDERED)
        self.manual('source/probe/probe.xml', XML)
        self.page(QUOTE)
        self.assertFails(self.run_check(), 'words in a row are also in manuals/pages/probe-xml.html')

    def test_quote_from_a_plain_text_source(self):
        # haproxy's configuration.txt in #58: a plain text source, shipped with the set.
        self.manual('source/probe/configuration.txt', PROSE)
        self.page('<p>' + PROSE.replace('real server', 'real <code>server</code>') + '</p>')
        self.assertFails(self.run_check(), 'words in a row are also in manuals/source/probe/configuration.txt')

    def test_quote_in_a_script(self):
        # #58's shared-manual.mjs: the manual's text in a script's strings, under a lessons/*/*.mjs pattern.
        self.manual('pages/probe.8.html', RENDERED)
        inventory = self.edited(lambda i: i['files'].update(
            {'lessons/*/*.mjs': {'licence': 'MIT', 'origin': 'generated', 'inputs': ['build.py']}}))
        self.course.write('lessons/one/shared-manual.mjs', "export const text = 'The probe interval sets how many ' +\n"
                          "  'seconds pass between two checks of one real server, and a server that misses three' +\n"
                          "  ' checks in a row is taken out of the pool until it answers again.\\n';\n")
        self.assertFails(self.run_check(inventory), 'lessons/one/shared-manual.mjs (entry lessons/*/*.mjs): '
                         '35 words in a row')

    def test_quote_in_a_file_with_an_exact_course_entry(self):
        self.manual('pages/probe.8.html', RENDERED)
        self.course.write('app.mjs', f'export const help = {json.dumps(PROSE)};\n')
        self.assertFails(self.run_check(), 'app.mjs: 35 words in a row are also in manuals/pages/probe.8.html')

    def test_quote_from_an_upstream_file_of_the_site(self):
        text = PROSE + ' ' + PROSE
        self.course.write('vendor/lib.js', f'// {text}\n')
        inventory = self.edited(lambda i: i['files']['vendor/lib.js'].update(
            sha256=digest((self.course.site / 'vendor/lib.js').read_bytes())))
        self.page(f'<p>{PROSE}</p>')
        self.assertFails(self.run_check(inventory), 'words in a row are also in vendor/lib.js')

    def test_the_manual_notice_is_not_others_text(self):
        # The footer is the manual-set tool's wording, which course notices may share.
        self.manual('pages/probe.8.html', RENDERED)
        self.page('<p>Copyright 2001 Some Author. GNU General Public License, version 2 or later.</p>')
        errors = '\n'.join(self.run_check())
        self.assertNotIn('words in a row', errors)

    def test_short_quote_passes(self):
        self.manual('pages/probe.8.html', RENDERED)
        self.page('<p>The manual says a server <q>that misses three checks in a row is taken out of the pool</q>.</p>')
        self.assertEqual(self.run_check(), [])

    def test_the_shared_shell_is_not_others_text(self):
        # Course code reuses the shell's words; the shell is shared's, under MIT.
        shell = 'export const words = "' + PROSE + '";\n'
        self.course.write('shell/words.mjs', shell)
        self.course.write('app.mjs', shell)
        inventory = self.edited(lambda i: i['files'].update({'shell/': {
            'licence': 'MIT', 'origin': 'upstream',
            'upstream': {'url': f'{others.SHARED_URL}tree/{"0" * 40}/platform/shell/src'}}}))
        self.assertEqual(self.run_check(inventory), [])

    def test_embeds_names_a_permissive_upstream_file(self):
        text = PROSE + ' ' + PROSE
        self.course.write('vendor/lib.js', f'// {text}\n')
        self.page(f'<pre>{PROSE}</pre>')
        sha = digest((self.course.site / 'vendor/lib.js').read_bytes())

        def change(i, licence, embeds, notice='tools/NOTICE.txt'):
            i['files']['vendor/lib.js'].update(sha256=sha, licence=licence)
            if notice:
                i['files']['vendor/lib.js']['notice'] = notice
            i['files']['**/*.html']['embeds'] = embeds
        # The page must link the embedded file's notice.
        self.assertFails(self.run_check(self.edited(lambda i: change(i, 'MIT', ['vendor/lib.js']))),
                         'lessons/one/index.html: holds text of vendor/lib.js, which it embeds, but does not link '
                         'its notice (tools/NOTICE.txt)')
        self.page(f'<a href="../../tools/NOTICE.txt">Notices</a><pre>{PROSE}</pre>')
        self.assertEqual(self.run_check(self.edited(lambda i: change(i, 'MIT', ['vendor/lib.js']))), [])
        self.assertFails(self.run_check(self.edited(lambda i: change(i, 'MIT', ['vendor/lib.js'], None))),
                         'whose entry needs "notice"')
        self.assertFails(self.run_check(self.edited(lambda i: change(i, 'MIT', ['vendor/lib.js'], 'app.mjs'))),
                         "its notice 'app.mjs' must be one of the course's \"notices\"")
        self.assertFails(self.run_check(self.edited(lambda i: change(i, 'MPL-2.0', ['vendor/lib.js']))),
                         'embeds vendor/lib.js, whose licence (MPL-2.0) needs its source')
        self.assertFails(self.run_check(self.edited(lambda i: change(i, 'BSD-2-Clause', ['vendor/lib.js']))),
                         'embeds vendor/lib.js under BSD-2-Clause, which its own licence (MIT) does not name')
        self.assertFails(self.run_check(self.edited(lambda i: change(i, 'MIT', ['app.mjs']))),
                         "embeds 'app.mjs', which is not a served file with an exact entry of origin upstream")

    # Exceptions: one exact text, with a reason; the rest of the file is still read.

    def credit(self):
        self.course.inventory['files']['lessons/one/index.html'] = {'licence': 'MIT', 'origin': 'course'}
        sentence = 'They are copyright 2000-2021 Some Author, under the GNU GPL, version 2 or later.'
        return sentence

    def test_exception_for_a_credit_sentence(self):
        sentence = self.credit()
        self.page(f'<p>The quotes come from the manual. {sentence} Read it whole.</p>')
        self.assertFails(self.run_check(), 'a copyright line of another holder', 'the GNU licence')
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': sentence, 'reason': 'The credit of the quoted manual, as its licence asks'}]}))
        self.assertEqual(self.run_check(inventory), [])

    def test_exception_does_not_hide_a_second_mark(self):
        # #58's CREDITS page: its exemption switched the mark test off for the whole page.
        sentence = self.credit()
        self.page(f'<p>{sentence}</p><!-- SPDX-License-Identifier: GPL-3.0-only -->')
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': sentence, 'reason': 'The credit of the quoted manual, as its licence asks'}]}))
        errors = self.run_check(inventory)
        self.assertFails(errors, 'SPDX-License-Identifier GPL-3.0-only')
        self.assertNotIn('a copyright line of another holder', '\n'.join(errors))

    def test_exception_does_not_hide_a_quote(self):
        sentence = self.credit()
        self.manual('pages/probe.8.html', RENDERED)
        self.page(f'<p>{sentence}</p>' + QUOTE)
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': sentence, 'reason': 'The credit of the quoted manual, as its licence asks'}]}))
        self.assertFails(self.run_check(inventory), 'words in a row are also in manuals/pages/probe.8.html')

    def test_exception_for_each_page_of_a_pattern(self):
        footer = 'Icons: Material Symbols by Google, under the Apache License 2.0.'
        self.page(f'<footer>{footer}</footer>')
        self.course.write('index.html', PAGE.format(up='', report=REPORT) + f'<footer>{footer}</footer>')
        self.assertFails(self.run_check(), 'the Apache License')
        inventory = self.edited(lambda i: i.update(others_text={'**/*.html': [
            {'text': footer, 'reason': 'The credit line for the icons that the build puts on every page'}]}))
        self.assertEqual(self.run_check(inventory), [])
        self.page(f'<footer>{footer}</footer><p>Copyright 1999 Another Holder</p>')
        self.assertFails(self.run_check(inventory), 'a copyright line of another holder')

    def test_exception_must_be_exact_short_reasoned_and_needed(self):
        sentence = self.credit()
        self.page(f'<p>{sentence}</p>')
        cases = (
            ({'text': sentence.replace('2021', '2022'), 'reason': 'The credit of the quoted manual, as asked'},
             'is in none of its files'),
            ({'text': sentence}, 'give the reason'),
            ({'text': sentence, 'reason': 'credit'}, 'give the reason'),
            ({'text': ' '.join([sentence] * 5), 'reason': 'The credit of the quoted manual, as asked'},
             'at most 60 words'),
            ({'text': 'The quotes come from', 'reason': 'The credit of the quoted manual, as asked'},
             'is in none of its files'),
        )
        for item, message in cases:
            with self.subTest(message=message):
                inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [item]}))
                self.assertFails(self.run_check(inventory), message)
        self.page(f'<p>{sentence} The quotes come from the manual.</p>')
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': sentence, 'reason': 'The credit of the quoted manual, as asked'},
            {'text': 'The quotes come from the manual.', 'reason': 'Not a mark, so this one is stale'}]}))
        self.assertFails(self.run_check(inventory), 'has no mark and no run of others\' text in it')

    def test_exception_for_something_not_scanned(self):
        for key, message in (('nowhere.html', 'neither a served file'),
                             ('vendor/lib.js', 'covers no file that the scan reads')):
            with self.subTest(key=key):
                inventory = self.edited(lambda i: i.update(others_text={key: [
                    {'text': 'x', 'reason': 'one two three four five six'}]}))
                self.assertFails(self.run_check(inventory), message)

    # Records of a manual set: its pages.json quotes licences as evidence, which the tool checks.

    def test_manual_set_records_are_not_read_for_marks(self):
        self.course.write('manuals/pages.json', '{"evidence": ["SPDX-License-Identifier: GPL-2.0-or-later"]}')
        inventory = self.edited(lambda i: i['files'].update(
            {'manuals/pages.json': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertEqual(self.run_check(inventory), [])

    # Fail closed.

    def test_empty_site(self):
        for path in sorted(self.course.site.rglob('*'), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
        self.assertFails(self.run_check(), 'the site serves no files')

    def test_nothing_of_the_course_read(self):
        files = {'vendor/lib.js': self.course.site / 'vendor/lib.js'}
        entries = {'vendor/lib.js': self.course.inventory['files']['vendor/lib.js']}
        errors, _ = others.scan(files, {'vendor/lib.js': 'vendor/lib.js'}, entries, {}, ['example course'], {},
                                check.binary, check.copyleft)
        self.assertFails(errors, 'no file of origin course or generated was read')

    def test_missing_site(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                check.main(['--course', tmp, '--site', 'nowhere'])
            self.assertNotEqual(raised.exception.code, 0)
            with self.assertRaises(SystemExit) as raised:
                check.main(['--course', tmp, '--site', str(Path(tmp) / 'gone'), '--site-outside'])
            self.assertNotEqual(raised.exception.code, 0)

    def test_pass_says_what_was_read(self):
        (self.course.root / 'served-files.json').write_text(json.dumps(self.course.inventory))
        (self.course.root / 'sources.json').write_text(json.dumps(self.course.sources))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(check.main(['--course', str(self.course.root), '--site', 'site',
                                         '--sources', 'sources.json']), 0)
        self.assertIn("files of the course's own for others' marks", out.getvalue())


class ReviewTest(Case):
    """The findings of the independent review of #162, one test each."""

    GPL = 'This program is free software. Copyright (C) 1989 Free Software Foundation.'

    # B1: a file of the course's own that is not UTF-8, or holds a NUL byte, is still read.

    def test_latin1_file_is_read(self):
        self.course.write('app.mjs', ('// caf\xe9 ' + self.GPL + '\n').encode('latin-1'))
        self.assertFails(self.run_check(), 'app.mjs: a GNU licence notice', 'app.mjs: a copyright line')

    def test_nul_byte_does_not_hide_a_file(self):
        self.course.write('app.mjs', ('// \0 ' + self.GPL + '\n').encode())
        self.assertFails(self.run_check(), 'app.mjs: a GNU licence notice')
        self.course.write('lessons/one/index.html', (LINKS + '<!-- \0 -->' + self.GPL).encode())
        self.assertFails(self.run_check(), 'lessons/one/index.html (entry **/*.html): a GNU licence notice')

    def test_unreadable_file_of_the_course_fails(self):
        self.course.write('data.dat', b'\x00\xff\xfe binary')
        inventory = self.edited(lambda i: i['files'].update({'data.dat': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.run_check(inventory), 'data.dat: it holds NUL bytes, so it is not text, so the scan')

    # B2: attributes that readers see, or that carry text.

    def test_attributes_are_read(self):
        self.manual('pages/probe.8.html', RENDERED)
        for body, message in (
                (f'<p title="{self.GPL}">x</p>', 'a GNU licence notice'),
                (f'<img alt="{PROSE}" src="x.png">', '35 words in a row'),
                (f'<div data-x=\'{PROSE}\'></div>', '35 words in a row'),
                ('<meta name="copyright" content="Copyright (C) 1999 Free Software Foundation">',
                 'a copyright line of another holder'),
                ('<input placeholder="Licensed under the GNU GPL">', 'the GNU licence')):
            with self.subTest(body=body[:30]):
                self.page(body)
                self.assertFails(self.run_check(), message)

    # S1: an exception cannot hide copyleft text.

    def test_exception_cannot_hold_copyleft_wording(self):
        for text in ('This program is free software; you can redistribute it, says the header we kept.',
                     'SPDX-License-Identifier: GPL-2.0-only is the line at the top of the file.',
                     'Licence of this text: GNU GPL version 2 or later, as the original says.',
                     'This file is licensed under the GNU General Public License, version 2.'):
            with self.subTest(text=text[:20]):
                self.page(f'<p>{text}</p>')
                inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
                    {'text': text, 'reason': 'one two three four five six seven'}]}))
                self.assertFails(self.run_check(inventory), "holds a copyleft licence's own wording or header")

    def test_exceptions_cannot_cover_a_copyleft_run_piece_by_piece(self):
        # The footer of RENDERED names the GNU GPL, so the page counts as copyleft text.
        self.manual('pages/probe.8.html', RENDERED)
        self.page(QUOTE)
        quote = PROSE.split()
        pieces = [' '.join(quote[i:i + 12]) for i in range(0, len(quote), 12)]
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': piece, 'reason': 'one two three four five six seven'} for piece in pieces]}))
        self.assertFails(self.run_check(inventory), 'overlaps a run that is also in copyleft text',
                         '35 words in a row')

    def test_exceptions_of_a_file_are_capped(self):
        sentence = 'Copyright 2001 Some Body wrote this sentence and every one of its words, one by one'
        self.page(''.join(f'<p>{sentence} {n}.</p>' for n in ('one', 'two', 'three', 'four')))
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': f'{sentence} {n}.', 'reason': 'one two three four five six seven'}
            for n in ('one', 'two', 'three', 'four')]}))
        self.assertFails(self.run_check(inventory), 'its exceptions cover 68 words, more than 60')

    def test_exception_counts_its_occurrences(self):
        sentence = 'They are copyright 2000-2021 Some Author, under the GNU GPL, version 2 or later.'
        self.page(f'<p>{sentence}</p><p>{sentence}</p>')
        item = {'text': sentence, 'reason': 'The credit of the quoted manual, as its licence asks'}
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [item]}))
        self.assertFails(self.run_check(inventory), 'is in lessons/one/index.html 2 times, more than its count (1)')
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [dict(item, count=2)]}))
        self.assertEqual(self.run_check(inventory), [])

    def test_exception_cuts_on_word_boundaries(self):
        self.assertEqual(others.occurrences('under the GNU GPLv3 here', 'under the GNU GPL'), [])
        self.assertEqual(len(others.occurrences('under the GNU GPL, here', 'under the GNU GPL')), 1)

    # S2: a pattern's exception is a whole sentence.

    def test_pattern_exception_is_a_sentence(self):
        self.page('<p>Code under the GNU General Public License follows.</p>')
        inventory = self.edited(lambda i: i.update(others_text={'**/*.html': [
            {'text': 'GNU General Public License', 'reason': 'one two three four five six seven'}]}))
        self.assertFails(self.run_check(inventory), 'an exception for a pattern is a whole sentence of at least 8')

    # S4: holders.

    def test_holders_are_checked(self):
        self.course.write('app.mjs', '// Copyright 1989 Free Software Foundation\n')
        for name, message in (('Free Software Foundation', 'it names a well-known holder'),
                              ('Free Software Foundation Inc', 'it names a well-known holder'),
                              ('The Regents of the University of California, Berkeley', 'a well-known holder'),
                              ('the', 'give the full name'), ('Google', 'give the full name')):
            with self.subTest(name=name):
                inventory = self.edited(lambda i: i.update(holders=[
                    {'name': name, 'reason': 'one two three four five six seven'}]))
                self.assertFails(self.run_check(inventory), message)

    def test_holder_is_a_whole_name(self):
        self.course.write('app.mjs', '// Copyright 2020 Example Course Fans United\n')
        self.assertFails(self.run_check(), 'app.mjs: a copyright line of another holder')

    def test_holders_from_the_first_copyright_block_only(self):
        self.assertEqual(others.holders_from('MIT License\n\nCopyright (c) 2026 Example Course\n\nPermission...\n\n'
                                             'Parts: Copyright (c) 1999 Other Holder\n'), ['example course'])

    # S5: others' text that is not UTF-8, or too large, is read or named.

    def test_latin1_upstream_file_joins_the_corpus(self):
        # A manual set holds UTF-8 text only (check_manual_set); an upstream file may be Latin-1.
        self.course.write('vendor/lib.js', ('// caf\xe9. ' + PROSE + '\n').encode('latin-1'))
        inventory = self.edited(lambda i: i['files']['vendor/lib.js'].update(
            sha256=digest((self.course.site / 'vendor/lib.js').read_bytes())))
        self.page(f'<p>{PROSE}</p>')
        self.assertFails(self.run_check(inventory), 'words in a row are also in vendor/lib.js')

    def test_others_file_too_large_is_named(self):
        self.manual('source/probe/big.txt', PROSE * 3)
        limit, others.TEXT_LIMIT = others.TEXT_LIMIT, 100
        try:
            files, _ = check.served_files(self.course.site)
            _, notes = others.scan({'manuals/source/probe/big.txt': files['manuals/source/probe/big.txt']}, {}, {},
                                   {'manuals/source/probe/big.txt': 'manuals'}, ['example course'], {},
                                   check.binary, check.copyleft)
        finally:
            others.TEXT_LIMIT = limit
        self.assertIn('not read as others\' text (1): manuals/source/probe/big.txt (over', notes[-1])

    # Minor findings.

    def test_unicode_tricks_are_read(self):
        self.manual('pages/probe.8.html', RENDERED)
        for body, message in (('<p>\uff27\uff2e\uff35 \uff27\uff30\uff2c</p>', 'the GNU licence'),
                              ('<p>GNU Gen\u200beral Public License</p>', 'the GNU licence'),
                              ('<p>' + PROSE.replace('interval', 'inter&shy;val') + '</p>', '35 words in a row')):
            with self.subTest(body=body[:20]):
                self.page(body)
                self.assertFails(self.run_check(), message)

    def test_copyleft_wins_over_embeds(self):
        # A run that is in an embedded MIT file and in a copyleft manual page is not allowed, whichever
        # file sorts first (aa/ sorts before manuals/).
        self.manual('pages/probe.8.html', RENDERED)
        self.course.write('aa/lib.js', f'// {PROSE}\n')
        self.page(f'<a href="../../tools/NOTICE.txt">Notices</a><p>{PROSE}</p>')
        inventory = self.edited(lambda i: (i['files'].update({'aa/lib.js': {
            'licence': 'MIT', 'origin': 'upstream', 'sha256': digest((self.course.site / 'aa/lib.js').read_bytes()),
            'upstream': {'url': 'https://example.org/lib.js'}, 'notice': 'tools/NOTICE.txt'}}),
            i['files']['**/*.html'].update(embeds=['aa/lib.js'])))
        self.assertFails(self.run_check(inventory),
                         '35 words in a row are also in aa/lib.js, manuals/pages/probe.8.html')

class SecondReviewTest(Case):
    """The findings of the second review of #162 (D1 to D6), one test or more each."""

    HEADER = ('Foo is free software; you may redistribute it and/or modify it under the terms of the GNU '
              'General Public License as published by the Free Software Foundation; either version 3, or '
              '(at your option) any later version.')
    GPL = 'This program is free software. Copyright (C) 1989 Free Software Foundation.'

    # D1: origin licence-text is for the licence texts and notices that the course's notices list.

    def as_licence_text(self, name, licence='MIT'):
        return lambda i: i['files'].update({name: {'licence': licence, 'origin': 'licence-text'}})

    def test_licence_text_cannot_be_a_page_or_code(self):
        self.page(self.GPL)
        self.assertFails(self.run_check(self.edited(self.as_licence_text('lessons/one/index.html'))),
                         'lessons/one/index.html: has an entry of origin licence-text, but a page of that origin '
                         'must be one of the course\'s "notices"', 'a GNU licence notice')
        self.course.write('lessons/one/manual.mjs', f'export const manual = `{self.GPL}`;\n')
        self.assertFails(self.run_check(self.edited(self.as_licence_text('lessons/one/manual.mjs'))),
                         'lessons/one/manual.mjs: has an entry of origin licence-text, but it is not a text file')

    def test_licence_text_page_in_notices_is_still_read(self):
        self.page('<p>Licensed under the GNU GPL. SPDX-License-Identifier: GPL-2.0-only. ' + self.GPL + '</p>')

        def change(i):
            self.as_licence_text('lessons/one/index.html')(i)
            i['notices'].append('lessons/one/index.html')
        self.assertFails(self.run_check(self.edited(change)), 'SPDX-License-Identifier GPL-2.0-only',
                         'a GNU licence notice')
        self.page('<script>run()</script><p>The notices of the course.</p>')
        self.assertFails(self.run_check(self.edited(change)), 'it holds a <script> element, so it is not a notice page')

    def test_licence_text_must_be_reached_from_a_notice(self):
        self.course.write('legal/COPYING.txt', 'The text of a licence.\n')
        inventory = self.edited(self.as_licence_text('legal/COPYING.txt'))
        self.assertFails(self.run_check(inventory), 'legal/COPYING.txt: has an entry of origin licence-text, but '
                         'it is not one of the course\'s "notices", and no notice links or names it')
        self.course.write('tools/NOTICE.txt', (self.course.site / 'tools/NOTICE.txt').read_text()
                          + 'Its text: ../legal/COPYING.txt\n')
        self.assertEqual(self.run_check(inventory), [])

    def test_licence_text_is_read_for_wording_its_licence_does_not_cover(self):
        self.course.write('legal/COPYING.txt', self.HEADER + '\n')
        inventory = self.edited(self.as_licence_text('legal/COPYING.txt'))
        inventory['notices'].append('legal/COPYING.txt')
        self.assertFails(self.run_check(inventory), 'legal/COPYING.txt: a GNU licence notice')
        inventory['files']['legal/COPYING.txt']['licence'] = 'GPL-3.0-or-later'
        self.assertEqual(self.run_check(inventory), [])

    def test_licence_text_may_share_licence_text_but_not_prose(self):
        # Third review, E2: a run in a licence text is allowed only when all of it is licence text the
        # course ships (a licence file, a Debian copyright file, a manual page's notice).
        bsd = ('THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS AS IS AND ANY EXPRESS OR IMPLIED '
               'WARRANTIES ARE DISCLAIMED. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, '
               'INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES; LOSS OF USE, DATA, OR PROFITS; OR '
               'BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY.')
        self.manual('source/probe/probe.8', f'.\\" {bsd}\n{ROFF}')
        self.manual('pages/probe.8.html', RENDERED)
        self.course.write('legal/COPYING.txt', bsd + '\n')
        inventory = self.edited(self.as_licence_text('legal/COPYING.txt', 'BSD-2-Clause'))
        inventory['notices'].append('legal/COPYING.txt')
        self.assertFails(self.run_check(inventory), 'legal/COPYING.txt: 54 words in a row')
        self.manual('licences/debian/probe.copyright.txt', f'Files: *\nLicense: BSD-2-Clause\n {bsd}\n')
        self.assertEqual(self.run_check(inventory), [])
        # Prose with licence words added to each sentence is still not licence text.
        dressed = ' '.join(sentence + ' under these terms.' for sentence in PROSE.split('. '))
        self.course.write('legal/COPYING.txt', bsd + '\n' + dressed + '\n')
        self.assertFails(self.run_check(inventory), 'legal/COPYING.txt: ')
        # Another licence text of the course does not vouch for it: both would hold the prose.
        self.course.write('legal/OTHER.txt', dressed + '\n')
        inventory['files']['legal/OTHER.txt'] = {'licence': 'MIT', 'origin': 'licence-text'}
        inventory['notices'].append('legal/OTHER.txt')
        self.assertFails(self.run_check(inventory), 'legal/COPYING.txt: ', 'legal/OTHER.txt: ')

    def test_licence_section_of_a_manual_page_is_licence_text(self):
        notice = ('On Debian systems, the complete text of the GNU General Public License can be found in the '
                  'common licences folder, and the authors give it under version two of that licence.')
        self.manual('pages/probe.8.html', RENDERED.replace('</dl>', f'</dl><h1>COPYRIGHT</h1><p>{notice}</p>'))
        self.course.write('legal/COPYING.txt', notice + '\n')
        inventory = self.edited(self.as_licence_text('legal/COPYING.txt', 'GPL-2.0-only'))
        inventory['notices'].append('legal/COPYING.txt')
        self.assertEqual(self.run_check(inventory), [])
        self.manual('pages/probe.8.html', RENDERED.replace('</dl>', f'</dl><h1>NOTES</h1><p>{notice}</p>'))
        self.assertFails(self.run_check(inventory), 'legal/COPYING.txt: ')

    # D2: wide encodings.

    def test_utf16_and_utf32_are_read(self):
        for codec in ('utf-16', 'utf-16-le', 'utf-16-be', 'utf-32', 'utf-32-le'):
            with self.subTest(codec=codec):
                self.course.write('app.mjs', ('// ' + self.GPL + '\n').encode(codec))
                self.assertFails(self.run_check(), 'app.mjs: a GNU licence notice')

    def test_nul_heavy_text_file_fails(self):
        self.course.write('app.mjs', b'// x\0\0\0y\0\0z\0\0\0\0w\0q\0\0\0\0\0' * 10)
        self.assertFails(self.run_check(), 'app.mjs: it holds NUL bytes, so it is not text')

    # D3: every attribute but a short list of addresses and sizes.

    def test_other_attributes_are_read(self):
        for body in ('<iframe srcdoc="&lt;p&gt;This program is free software&lt;/p&gt;"></iframe>',
                     '<button onclick="/* This program is free software */">x</button>',
                     '<p class="This program is free software">x</p>'):
            with self.subTest(body=body[:20]):
                self.page(body)
                self.assertFails(self.run_check(), 'a GNU licence notice')

    def test_addresses_are_not_read(self):
        self.page('<a href="this-program-is-free-software.html">x</a>')
        self.course.write('lessons/one/this-program-is-free-software.html', LINKS)
        self.assertEqual(self.run_check(), [])

    # D4: a holder only the inventory gives cannot be a holder of others' work.

    def test_inventory_holder_that_holds_others_work(self):
        self.manual('source/probe/notes.txt', 'Copyright 2000-2021 Willy Tarreau\n' + PROSE)
        self.course.write('app.mjs', '// Copyright 2021 Willy Tarreau\n')
        inventory = self.edited(lambda i: i.update(holders=[
            {'name': 'Willy Tarreau', 'reason': 'The course says he wrote this file for it'}]))
        self.assertFails(self.run_check(inventory), 'holder "willy tarreau" is a holder of others\' work the '
                         'course ships (manuals/source/probe/notes.txt)')

    # D5: the common variants of the GNU header.

    def test_gnu_header_variant(self):
        self.page(f'<p>{self.HEADER}</p>')
        self.assertFails(self.run_check(), 'a GNU licence notice')
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': self.HEADER, 'reason': 'one two three four five six seven'}]}))
        self.assertFails(self.run_check(inventory), "holds a copyleft licence's own wording or header")
        for text in ('Bar is free software, under the GNU GPL, as its authors say on the first page.',
                     'It is under the GNU GPL, version 2 or (at your option) a later one of them.'):
            self.page(f'<p>{text}</p>')
            inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
                {'text': text, 'reason': 'one two three four five six seven'}]}))
            self.assertFails(self.run_check(inventory), "holds a copyleft licence's own wording or header")

    # D6: an archive is known by its bytes.

    def test_text_named_as_an_archive_is_read(self):
        self.course.write('lessons/one/data.zip', f'{self.GPL}\n')
        inventory = self.edited(lambda i: i['files'].update(
            {'lessons/one/data.zip': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.run_check(inventory), 'lessons/one/data.zip: a GNU licence notice')
        self.assertTrue(check.binary('x.zip', self.course.site / 'tools/tools.tar.gz'))

    # Exceptions that join into one longer run fail: the strict side, stated in the README.

    def test_exceptions_that_join_into_one_run_fail(self):
        self.manual('pages/probe.8.html', RENDERED.replace('GNU', 'MIT').replace('General Public', 'MIT'))
        self.page(f'<p>{PROSE}</p>')
        quote = PROSE.split()
        inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
            {'text': ' '.join(quote[:20]), 'reason': 'one two three four five six seven'},
            {'text': ' '.join(quote[20:]), 'reason': 'one two three four five six seven'}]}))
        self.assertFails(self.run_check(inventory), 'words in a row are also in manuals/pages/probe.8.html')



class ThirdReviewTest(Case):
    """The findings of the third review of #162 (E1 to E5)."""

    GPL = ('This program is free software; you can redistribute it and/or modify it. '
           'Copyright (C) 1989 Free Software Foundation.')

    # E1: first bytes alone do not make a file an archive.

    def test_archive_bytes_do_not_hide_text(self):
        for name, start in (('lessons/one/index.html', b'PK\x03\x04'), ('app.mjs', b'MZ'),
                            ('app.mjs', b'BZh'), ('app.mjs', b'070701')):
            with self.subTest(name=name, start=start):
                self.course.write(name, start + f' {self.GPL}\n'.encode())
                self.assertFails(self.run_check(), f'{name}', 'a GNU licence notice')
        self.course.write('app.mjs', f'// {self.GPL}'.ljust(257).encode() + b'ustar  ' + b'x' * 300)
        self.assertFails(self.run_check(), 'app.mjs: a GNU licence notice')

    def test_course_pattern_cannot_hide_text_behind_archive_bytes(self):
        self.course.write('art/a.dat', b'MZ' + f' {self.GPL}\n'.encode())
        inventory = self.edited(lambda i: i['files'].update({'art/': {'licence': 'MIT', 'origin': 'course'}}))
        errors = self.run_check(inventory)
        self.assertFails(errors, 'art/a.dat (entry art/): a GNU licence notice')
        self.assertNotIn('art/a.dat: an archive', '\n'.join(errors))

    def test_real_archive_is_not_read(self):
        self.assertTrue(check.binary('x.bin', self.course.site / 'tools/tools.tar.gz'))
        self.course.write('art/b.bin', b'MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff' * 20)
        self.assertTrue(check.binary('art/b.bin', self.course.site / 'art/b.bin'))

    # E3: an exception that names a copyleft licence cannot hold a grant's wording.

    def test_exception_cannot_hold_a_grant(self):
        for text in ('This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0.',
                     'This program is made available under the terms of the Eclipse Public License 2.0.',
                     'Permission is granted to copy, distribute and/or modify this document under the GNU Free '
                     'Documentation License, Version 1.2.',
                     'This library may be used and copied under the terms of the GNU Lesser General Public '
                     'License.'):
            with self.subTest(text=text[:20]):
                self.page(f'<p>{text}</p>')
                inventory = self.edited(lambda i: i.update(others_text={'lessons/one/index.html': [
                    {'text': text, 'reason': 'one two three four five six seven'}]}))
                self.assertFails(self.run_check(inventory), "holds a copyleft licence's own wording or header")

    # E4: NUL characters are dropped, as browsers drop them.

    def test_nul_inside_words(self):
        self.page('<p>G\0N\0U General Public License</p>')
        self.assertFails(self.run_check(), 'the GNU licence')

    # E5: a notice page cannot load or run code.

    def test_active_notice_page(self):
        for body, what in (('<body onload="import(\'./lesson.mjs\')"><p>Notices.</p>', 'an event handler (onload=)'),
                           ('<meta http-equiv="refresh" content="0; url=lesson.html"><p>Notices.</p>', 'a meta refresh'),
                           ('<a href="javascript:run()">Notices</a>', 'a javascript: link'),
                           ('<IFRAME src="lesson.html"></IFRAME>', 'an <iframe> element'),
                           ('<object data="x.swf"></object>', 'an <object> element'),
                           ('<input name="q">', 'an <input> element'),
                           ('<form><button>Go</button></form>', 'a <form> element')):
            with self.subTest(body=body[:20]):
                self.page(body)

                def change(i):
                    i['files']['lessons/one/index.html'] = {'licence': 'MIT', 'origin': 'licence-text'}
                    i['notices'].append('lessons/one/index.html')
                self.assertFails(self.run_check(self.edited(change)), f'it holds {what}, so it is not a notice page')



class WhatFailsTest(Case):
    """Failures that the README's "What fails" list names, not proved by the review tests above."""

    def test_course_file_over_the_size_limit(self):
        limit, others.TEXT_LIMIT = others.TEXT_LIMIT, 100
        try:
            self.course.write('app.mjs', '// ' + 'x ' * 100 + '\n')
            self.assertFails(self.run_check(), 'app.mjs: over 0 MB, too large to read, so the scan')
        finally:
            others.TEXT_LIMIT = limit

    def test_course_own_wording_is_a_mark(self):
        for text, message in (('Copyright 2026 Example Course. All rights reserved.', '"all rights reserved"'),
                              ('This page is released under the terms in LICENSE.txt.', '"licensed under"'),
                              ('Copyright 2026 Example Course and contributors', 'a copyright line of another')):
            with self.subTest(text=text):
                self.page(f'<p>{text}</p>')
                self.assertFails(self.run_check(), message)

    def embedded(self, i, notice='tools/NOTICE.txt'):
        i['files']['vendor/lib.js'].update(sha256=digest((self.course.site / 'vendor/lib.js').read_bytes()),
                                           licence='MIT', notice=notice)

    def test_embeds_excuses_runs_only(self):
        self.course.write('vendor/lib.js', f'// {PROSE}\n')
        self.page(f'<a href="../../tools/NOTICE.txt">Notices</a><p>{PROSE}</p>')

        def change(i):
            self.embedded(i)
            i['files']['**/*.html']['embeds'] = ['vendor/lib.js']
        self.assertEqual(self.run_check(self.edited(change)), [])
        self.page(f'<a href="../../tools/NOTICE.txt">Notices</a><p>{PROSE} All rights reserved.</p>')
        self.assertFails(self.run_check(self.edited(change)), '"all rights reserved"')

    def test_embedded_text_must_be_in_a_page(self):
        self.course.write('vendor/lib.js', f'// {PROSE}\n')
        self.course.write('app.mjs', f'// {PROSE}\n')

        def change(i):
            self.embedded(i)
            i['files']['app.mjs']['embeds'] = ['vendor/lib.js']
        self.assertFails(self.run_check(self.edited(change)), 'app.mjs: holds text of vendor/lib.js, which it '
                         'embeds, but is not a page that can link its notice')

    def test_form_of_the_scan_in_the_inventory(self):
        for change, message in (
                (lambda i: i.update(holders='Example Course'), '"holders" must list the names'),
                (lambda i: i.update(others_text=['x']), '"others_text" must map served files'),
                (lambda i: i['files']['vendor/lib.js'].update(embeds=['app.mjs']),
                 'only a file of the course\'s own has "embeds"'),
                (lambda i: i['files']['**/*.html'].update(embeds=[]), '"embeds" lists the served upstream files')):
            with self.subTest(message=message):
                self.assertFails(self.run_check(self.edited(change)), message)

    # Runs made only of numbers (issue #169): gpu-python-lab#68's editor line numbers and its tables
    # of zeros matched counted lists and zero arrays in NumPy's sources.

    def mit_upstream(self, text):
        """Serve text as vendor/lib.js, an upstream MIT file; return the change to the inventory."""
        self.course.write('vendor/lib.js', text)

        def change(i):
            i['files']['vendor/lib.js'].update(sha256=digest((self.course.site / 'vendor/lib.js').read_bytes()),
                                               licence='MIT')
        return change

    def test_line_numbers_are_not_a_run(self):
        self.manual('source/m/list.py', '# ' + ' '.join(str(n) for n in range(1, 41)) + '\n')
        self.page('<pre class="numbers">' + '\n'.join(str(n) for n in range(1, 24)) + '</pre>')
        self.assertEqual(self.run_check(), [])

    def test_a_table_of_zeros_is_not_a_run(self):
        change = self.mit_upstream('var start = [' + ', '.join(['0'] * 30) + '];\n')
        self.course.write('app.mjs', 'export const ready = {"data": [' + ', '.join(['0.0'] * 22) + ']};\n')
        self.assertEqual(self.run_check(self.edited(change)), [])

    def test_a_run_with_a_letter_counts_every_word(self):
        # One word with a letter: the run is judged as before, its numbers counted.
        table = ' '.join(['0'] * 25)
        change = self.mit_upstream(f'var start = [{table}]; // end\n')
        self.course.write('app.mjs', f'export const ready = [{table}]; // end\n')
        self.assertFails(self.run_check(self.edited(change)), 'app.mjs: 26 words in a row are also in '
                         'vendor/lib.js')
        for value in ('0x1F', '1e5'):
            with self.subTest(value=value):
                self.course.write('app.mjs', f'export const ready = [{table}, {value}];\n')
                source = self.mit_upstream(f'var start = [{table}, {value}];\n')
                self.assertFails(self.run_check(self.edited(source)), 'app.mjs: 26 words in a row')

    def test_dotted_capital_i_before_a_copy(self):
        # "İ" is two characters in lower case, so a count taken on a slice of the page would drift
        # off the copied words. The count is taken on the words matched.
        change = self.mit_upstream(f'// {PROSE}\n')
        for pad in (0, 60, 150, 400):
            with self.subTest(pad=pad):
                self.page('<p>' + 'İ' * pad + f' {PROSE}</p>')
                self.assertFails(self.run_check(self.edited(change)), 'lessons/one/index.html (entry **/*.html): '
                                 '35 words in a row are also in vendor/lib.js')

    def test_licence_text_coverage_counts_numbers(self):
        # covered() keeps every stretch, numbers only included: a notice is licence text end to end
        # when its pieces are, so a piece made only of numbers still covers its words.
        licences = others.Corpus()
        licences.add('LICENSE', 'Some licence wording here. ' + ' '.join(['0'] * 25))
        self.assertTrue(others.covered(licences, ' '.join(['0'] * 22)))

    def test_a_run_inside_a_stretch_of_numbers(self):
        # The page's 22 zeros are in list.txt and its last 5 zeros and 15 words are in words.txt.
        # The run of numbers is left out, and the run that starts inside it is still found.
        letters = ('alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron')
        self.manual('source/m/list.txt', ' '.join(['0'] * 22) + ' and nothing else follows here\n')
        self.manual('source/m/words.txt', ' '.join(['0'] * 5) + f' {letters}\n')
        self.page('<p>' + ' '.join(['0'] * 22) + f' {letters}</p>')
        errors = self.run_check()
        self.assertFails(errors, 'lessons/one/index.html (entry **/*.html): 20 words in a row '
                         'are also in manuals/source/m/words.txt')
        self.assertNotIn('list.txt', '\n'.join(errors))


class MarksTest(unittest.TestCase):
    """others.marks on its own, for wording the fixtures do not cover."""

    def test_wording(self):
        holders = others.holder_rx(['example course'])
        for text, expected in (
                ('Copyright (C) 1998-2004 Some Body', 1),
                ('copyright 2026 Example Course', 0),
                ('options (a), (b), (c) and (d)', 0),
                ('the copyright notice is in LICENSE', 0),
                ('SPDX-License-Identifier: MIT OR Apache-2.0', 1),
                ('SPDX-License-Identifier: MIT\nimport x', 0),
                ('released under the MIT License', 0),
                ('licensed under its own terms', 1),
                ('Copyright Free Software Foundation, Inc.', 1),
                ('Copr. 1999 Some Body', 1),
                ('Copyright 2026 Example Course Fans United', 1),
                ('Copyright 2026 Example Course.', 0),
                ('Copyright 2026 Example Course\nPermission', 0),
                ('Copyright and licences', 0)):
            with self.subTest(text=text):
                self.assertEqual(len(others.marks(text, 'MIT', holders)), expected, others.marks(text, 'MIT', holders))


if __name__ == '__main__':
    unittest.main()
