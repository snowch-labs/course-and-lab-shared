# SPDX-License-Identifier: MIT
"""Tests of check.py: a passing fixture, and each way the check fails."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402

REPORT = check.REPORT + '#report-a-concern'
NOTICE = f'GPL-2.0 tools in this folder. Report a missing source: {REPORT}\n'
PAGE = '<!doctype html><title>x</title><a href="{up}LICENSE.txt">Licence</a> <a href="{report}">Report</a>'
PASS = [sys.executable, '-c', 'pass']
GIT = ['-c', 'user.name=t', '-c', 'user.email=t@example.invalid']


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Fixture:
    """A small course: a site with pages, a licence, a GPL bundle with its notice, an upstream
    script and a manual set; its inventory, and a source release inventory."""

    def __init__(self, root):
        self.root = Path(root)
        self.site = self.root / 'site'
        self.files = {
            'index.html': PAGE.format(up='', report=REPORT),
            'lessons/one/index.html': PAGE.format(up='../../', report=REPORT),
            'LICENSE.txt': 'MIT License\n',
            'app.mjs': 'export const x = 1;\n',
            'tools/NOTICE.txt': NOTICE,
            'tools/tools.tar.gz': b'\x1f\x8b\x08binary',
            'vendor/lib.js': 'function lib() {}\n',
            'manuals/pages/ls.1.html': '<p>ls</p><footer>notice</footer>',
            'manuals/NOTICE.md': 'Notices\n',
        }
        for name, data in self.files.items():
            path = self.site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data if isinstance(data, bytes) else data.encode())
        # The manual set as the course commits it: the same files, with the tool's inputs.
        listed = {}
        for name in self.files:
            if name.startswith('manuals/'):
                committed = self.root / name
                committed.parent.mkdir(parents=True, exist_ok=True)
                committed.write_bytes((self.site / name).read_bytes())
                listed[name[len('manuals/'):]] = digest(committed.read_bytes())
        (self.root / 'manuals/checksums.json').write_text(json.dumps({'format': 1, 'sha256': listed}))
        (self.root / 'manuals/pages.json').write_text('{}')
        (self.root / 'manuals/packages.lock').write_text('')
        (self.root / 'LICENSE').write_text('MIT License\n\nCopyright (c) 2026 Example Course\n')
        (self.root / 'build.py').write_text('# builds the site\n')
        (self.root / 'lessons').mkdir()
        (self.root / 'lessons/one.md').write_text('# One\n')
        self.inventory = {
            'schema': 1,
            'notices': ['LICENSE.txt', 'tools/NOTICE.txt'],
            'manual_sets': {'manuals': 'manuals/checksums.json'},
            'files': {
                'LICENSE.txt': {'licence': 'MIT', 'origin': 'course'},
                'app.mjs': {'licence': 'MIT', 'origin': 'course'},
                '**/*.html': {'licence': 'MIT', 'origin': 'generated', 'inputs': ['build.py', 'lessons/*.md']},
                'tools/NOTICE.txt': {'licence': 'MIT', 'origin': 'course'},
                'tools/tools.tar.gz': {
                    'origin': 'upstream', 'sha256': digest(self.files['tools/tools.tar.gz']),
                    'upstream': {'name': 'tools', 'version': '1.0', 'url': 'https://example.org/tools-1.0.tar.gz'},
                    'notice': 'tools/NOTICE.txt',
                    'parts': [
                        {'name': 'grep 3.8', 'licence': 'GPL-3+', 'source': ['release:grep-3.8.tar']},
                        {'name': 'zlib 1.2', 'licence': 'Zlib'},
                    ]},
                'vendor/lib.js': {
                    'licence': 'MPL-2.0', 'origin': 'upstream', 'sha256': digest(self.files['vendor/lib.js'].encode()),
                    'upstream': {'url': 'https://example.org/lib.js'}, 'source': ['self']},
            },
        }
        self.sources = {
            'release': {'repository': 'snowch-labs/course', 'tag': 'source-2026-12-30', 'target': '0' * 40},
            'assets': {'grep-3.8.tar': {'size': 10, 'sha256': 'a' * 64}},
        }

    def write(self, name, data):
        path = self.site / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        return path

    def run(self, inventory=None, sources='default', base_path=''):
        return check.check_site(self.site, self.inventory if inventory is None else inventory, self.root,
                                self.sources if sources == 'default' else sources, base_path)


class CheckSiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.course = Fixture(self.tmp.name)
        self.tool = check.MANUAL_CHECK
        check.MANUAL_CHECK = PASS

    def tearDown(self):
        check.MANUAL_CHECK = self.tool
        self.tmp.cleanup()

    def edited(self, change):
        inventory = copy.deepcopy(self.course.inventory)
        change(inventory)
        return inventory

    def assertFails(self, errors, *fragments):
        self.assertTrue(errors, 'expected the check to fail')
        joined = '\n'.join(errors)
        for fragment in fragments:
            self.assertIn(fragment, joined)

    def test_passing_fixture(self):
        self.assertEqual(self.course.run(), [])

    # Every served file has exactly one entry.

    def test_unlisted_file(self):
        self.course.write('extra.woff2', b'font')
        self.assertFails(self.course.run(), 'extra.woff2: served, but the inventory does not list it')

    def test_hidden_file_is_served_too(self):
        self.course.write('.nojekyll', '')
        self.assertFails(self.course.run(), '.nojekyll: served, but the inventory does not list it')

    def test_entry_that_matches_nothing(self):
        inventory = self.edited(lambda i: i['files'].update({'gone.js': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.course.run(inventory), 'gone.js: in the inventory, but the site serves no such file')

    def test_two_patterns_match(self):
        inventory = self.edited(lambda i: i['files'].update({'lessons/': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.course.run(inventory), 'lessons/one/index.html: matches more than one pattern')

    def test_symbolic_link(self):
        (self.course.site / 'link.txt').symlink_to(self.course.site / 'LICENSE.txt')
        (self.course.site / 'out.txt').symlink_to('/etc/hostname')
        self.assertFails(self.course.run(), 'link.txt: a symbolic link', 'out.txt: a symbolic link')

    # Entries.

    def test_no_licence(self):
        inventory = self.edited(lambda i: i['files']['app.mjs'].pop('licence'))
        self.assertFails(self.course.run(inventory), 'app.mjs: no licence')

    def test_licence_not_spdx(self):
        inventory = self.edited(lambda i: i['files']['app.mjs'].update(licence='MIT and BSD'))
        self.assertFails(self.course.run(inventory), 'app.mjs: licence "MIT and BSD" is not an SPDX expression')

    def test_unknown_licence(self):
        inventory = self.edited(lambda i: i['files']['app.mjs'].update(licence='NOASSERTION'))
        self.assertFails(self.course.run(inventory), 'app.mjs: licence NOASSERTION is not known')

    def test_no_origin(self):
        inventory = self.edited(lambda i: i['files']['app.mjs'].pop('origin'))
        self.assertFails(self.course.run(inventory), 'app.mjs: origin must be one of')

    def test_upstream_without_url(self):
        inventory = self.edited(lambda i: i['files']['vendor/lib.js'].pop('upstream'))
        self.assertFails(self.course.run(inventory), 'vendor/lib.js: an upstream file needs "upstream"')

    def test_upstream_without_sha256(self):
        inventory = self.edited(lambda i: i['files']['vendor/lib.js'].pop('sha256'))
        self.assertFails(self.course.run(inventory), 'vendor/lib.js: needs its "sha256"')

    def test_changed_bytes(self):
        self.course.write('vendor/lib.js', 'function lib() { return 2; }\n')
        self.assertFails(self.course.run(), 'vendor/lib.js: its SHA-256 is not the one in the inventory')

    def test_generated_without_inputs(self):
        inventory = self.edited(lambda i: i['files']['**/*.html'].pop('inputs'))
        self.assertFails(self.course.run(inventory), '**/*.html: a generated file needs "inputs"')

    def test_generated_input_missing(self):
        inventory = self.edited(lambda i: i['files']['**/*.html'].update(
            inputs=['nothere.py', 'docs/*.md', '../outside.py']))
        self.assertFails(self.course.run(inventory), 'input nothere.py does not exist',
                         'input docs/*.md matches no file', "input '../outside.py' must be a path in the course")

    def test_unknown_fields(self):
        inventory = self.edited(lambda i: (i.update(extra=1), i['files']['app.mjs'].update(licnece='MIT')))
        self.assertFails(self.course.run(inventory), 'inventory: unknown field "extra"',
                         'app.mjs: unknown field "licnece"')

    def test_wrong_schema(self):
        self.assertFails(self.course.run({'files': {}}), 'must be an object with "schema": 1')

    # Sources (B1, S5, S6).

    def test_copyleft_without_source(self):
        inventory = self.edited(lambda i: i['files']['vendor/lib.js'].pop('source'))
        self.assertFails(self.course.run(inventory), 'vendor/lib.js (copyleft): needs its source')

    def test_copyleft_part_without_source(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][0].pop('source'))
        self.assertFails(self.course.run(inventory), 'part grep 3.8, under GPL-3+ (copyleft): needs its source')

    def test_part_with_unknown_licence_needs_source(self):
        for licence in ('NOASSERTION', 'not machine-readable: see the copyright file', 'permissive',
                        'LicenseRef-mystery', 'Expat', 'BSD-3-clause and MIT-like'):
            with self.subTest(licence=licence):
                inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][1].update(
                    licence=licence))
                self.assertFails(self.course.run(inventory), f'part zlib 1.2, under {licence}', 'needs its source')

    def test_permissive_part_with_empty_source(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][1].update(source=[]))
        self.assertEqual(self.course.run(inventory), [])
        inventory['files']['tools/tools.tar.gz']['parts'][0]['source'] = []
        self.assertFails(self.course.run(inventory), 'part grep 3.8, under GPL-3+ (copyleft): needs its source')

    def test_part_with_unknown_licence_passes_with_source(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][1].update(
            licence='not machine-readable: see the copyright file', source=['release:grep-3.8.tar']))
        self.assertEqual(self.course.run(inventory), [])

    def test_entry_with_unknown_licence_needs_source(self):
        inventory = self.edited(lambda i: i['files']['app.mjs'].update(licence='LicenseRef-course'))
        self.assertFails(self.course.run(inventory), 'app.mjs (LicenseRef-course is not a licence the check knows')

    def test_permissive_licences_need_no_source(self):
        for licence in ('MIT', 'BSD-3-Clause', 'Apache-2.0 WITH LLVM-exception', '(MIT OR Apache-2.0)', 'zlib',
                        'CC-BY-SA-4.0'):
            with self.subTest(licence=licence):
                inventory = self.edited(lambda i: i['files']['app.mjs'].update(licence=licence))
                self.assertEqual(self.course.run(inventory), [])

    def test_source_not_in_release_inventory(self):
        self.course.sources['assets'] = {}
        self.assertFails(self.course.run(), 'its source release:grep-3.8.tar is not pinned')

    def test_source_release_asset_without_pin(self):
        self.course.sources['assets']['grep-3.8.tar'] = {'size': 10}
        self.assertFails(self.course.run(), 'asset grep-3.8.tar needs its size and SHA-256')

    def test_release_source_needs_the_inventory(self):
        self.assertFails(self.course.run(sources=None), 'needs the source release inventory')

    def test_release_source_by_group(self):
        self.course.sources['sources'] = {'debian:grep 3.8-5': {'assets': ['grep-3.8.tar']}}
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][0].update(
            source=['release:debian:grep 3.8-5']))
        self.assertEqual(self.course.run(inventory), [])

    def test_site_source_must_be_pinned(self):
        self.course.write('tools/grep-3.8.tar', b'grep-3.8/'.ljust(257, b'\0') + b'ustar'.ljust(255, b'\0'))
        inventory = self.edited(lambda i: (
            i['files']['tools/tools.tar.gz']['parts'][0].update(source=['site:tools/grep-3.8.tar']),
            i['files'].update({'tools/grep-3.8.tar': {
                'licence': 'GPL-3.0-or-later', 'origin': 'upstream', 'upstream': {'url': 'https://example.org/'},
                'notice': 'tools/NOTICE.txt', 'source': ['self']}})))
        self.assertFails(self.course.run(inventory), 'tools/grep-3.8.tar: needs its "sha256"',
                         'its source site:tools/grep-3.8.tar needs its own entry with its sha256',
                         '"self" is only for text that people wrote')

    def test_source_file_shipped_in_the_site(self):
        self.course.write('tools/grep-3.8.tar.xz', b'source')
        entry = {'licence': 'GPL-3.0-or-later', 'origin': 'source', 'sha256': digest(b'source')}
        inventory = self.edited(lambda i: (
            i['files']['tools/tools.tar.gz']['parts'][0].update(source=['site:tools/grep-3.8.tar.xz']),
            i['files'].update({'tools/grep-3.8.tar.xz': entry})))
        self.assertEqual(self.course.run(inventory), [])
        inventory['files']['tools/tools.tar.gz']['parts'][0]['source'] = ['release:grep-3.8.tar']
        self.assertFails(self.course.run(inventory), 'tools/grep-3.8.tar.xz: a source file that no entry names')
        inventory['files']['tools/*.tar.xz'] = inventory['files'].pop('tools/grep-3.8.tar.xz')
        self.assertFails(self.course.run(inventory), 'tools/*.tar.xz: a pattern cannot cover')

    def test_self_is_not_for_binaries(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][0].update(source=['self']))
        self.assertFails(self.course.run(inventory), '"self" is only for text that people wrote')

    def test_self_is_not_for_generated_or_minified_code(self):
        self.course.write('vendor/lib.min.js', 'function a(){}\n')
        self.course.write('vendor/long.js', 'var a=' + '1+' * 1500 + '1;\n')
        self.course.write('vendor/made.js', 'made();\n')
        inventory = self.edited(lambda i: i['files'].update({
            'vendor/lib.min.js': {'licence': 'GPL-2.0-only', 'origin': 'upstream', 'sha256': digest(b'function a(){}\n'),
                                  'upstream': {'url': 'https://example.org/'}, 'source': ['self']},
            'vendor/long.js': {'licence': 'GPL-2.0-only', 'origin': 'upstream',
                               'sha256': digest(('var a=' + '1+' * 1500 + '1;\n').encode()),
                               'upstream': {'url': 'https://example.org/'}, 'source': ['self']},
            'vendor/made.js': {'licence': 'GPL-2.0-only', 'origin': 'generated', 'inputs': ['build.py'],
                               'sha256': digest(b'made();\n'), 'source': ['self']}}))
        self.assertFails(self.course.run(inventory), 'vendor/lib.min.js (copyleft): "self" is only for text that people '
                         'wrote and edit, not minified code', 'vendor/long.js (copyleft): "self"',
                         'vendor/made.js (copyleft): "self" is only for text that people wrote and edit, not generated')

    def test_every_copyleft_family_needs_source(self):
        for licence in ('GPL-2.0-only', 'LGPL-2.1-or-later', 'AGPL-3.0-only', 'MPL-2.0', 'EPL-2.0', 'CDDL-1.0',
                        'EUPL-1.2', 'OSL-3.0', 'CPL-1.0', 'GFDL-1.3-only', 'MIT OR GPL-2.0-only', 'CECILL-2.1',
                        'SSPL-1.0', 'CPAL-1.0', 'NPOSL-3.0', 'Parity-7.0.0', 'copyleft-next-0.3.1',
                        'CERN-OHL-S-2.0', 'CERN-OHL-W-2.0', 'SPL-1.0', 'SISSL', 'LiLiQ-R-1.1', 'LiLiQ-Rplus-1.1',
                        'eCos-2.0', 'IPL-1.0', 'Ms-RL', 'APSL-2.0', 'RPL-1.5', 'Sleepycat'):
            with self.subTest(licence=licence):
                self.assertTrue(check.copyleft(licence))
                inventory = self.edited(lambda i: (i['files']['vendor/lib.js'].update(licence=licence),
                                                   i['files']['vendor/lib.js'].pop('source')))
                self.assertFails(self.course.run(inventory), '(copyleft): needs its source')
        for licence in ('MIT', 'BSD-3-Clause', 'Apache-2.0', 'ISC', 'Zlib', 'CC-BY-4.0', 'CC-BY-SA-4.0',
                        'CERN-OHL-P-2.0', 'MS-PL', 'ODbL-1.0'):
            self.assertFalse(check.copyleft(licence), licence)

    def test_licence_text_must_be_a_listed_notice(self):
        self.course.write('COPYING', 'GNU GENERAL PUBLIC LICENSE\n')
        inventory = self.edited(lambda i: i['files'].update(
            {'COPYING': {'licence': 'GPL-2.0-only', 'origin': 'licence-text'}}))
        self.assertFails(self.course.run(inventory), 'COPYING: has an entry of origin licence-text, but it is not one')
        inventory['notices'].append('COPYING')
        self.assertEqual(self.course.run(inventory), [])

    def test_part_needs_a_name_and_licence(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][1].pop('name'))
        self.assertFails(self.course.run(inventory), 'tools/tools.tar.gz: part None: no name')
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][1].update(licence=' '))
        self.assertFails(self.course.run(inventory), 'tools/tools.tar.gz: part zlib 1.2: no licence')

    def test_parts_give_their_own_source(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz'].update(source=['release:grep-3.8.tar']))
        self.assertFails(self.course.run(inventory), 'with parts, each part gives its own source')

    # Patterns (S4).

    def test_pattern_cannot_cover_copyleft(self):
        inventory = self.edited(lambda i: i['files'].update({'vendor/*.js': i['files'].pop('vendor/lib.js')}))
        self.assertFails(self.course.run(inventory), 'vendor/*.js: a pattern cannot cover')

    def test_pattern_cannot_take_the_site_root(self):
        for pattern in ('**', '*', '**/*', '*.*', '**/*.*', '/'):
            with self.subTest(pattern=pattern):
                inventory = self.edited(lambda i: i['files'].update(
                    {pattern: {'licence': 'MIT', 'origin': 'course'}}))
                self.assertFails(self.course.run(inventory), f'{pattern}: a pattern that takes any file at the top')

    def test_course_pattern_cannot_cover_binaries_or_minified_code(self):
        self.course.write('art/a.wasm', b'\0asm')
        self.course.write('art/b.dat', b'\xff\xfe\0')
        self.course.write('art/c.min.js', 'a();\n')
        self.course.write('art/d.png', b'\x89PNG\r\n\x1a\n\0\0')
        self.course.write('art/f.png', b'\x7fELF\2\1\1\0')
        self.course.write('art/e.svg', '<svg/>')
        inventory = self.edited(lambda i: i['files'].update({'art/': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.course.run(inventory), 'art/a.wasm: an archive or a program, under the pattern art/',
                         'art/b.dat: not text, under the pattern art/', 'art/c.min.js: minified code',
                         'art/f.png: an archive or a program, under the pattern art/')
        joined = '\n'.join(self.course.run(inventory))
        self.assertNotIn('art/d.png', joined)
        self.assertNotIn('art/e.svg', joined)

    def test_course_archives_may_share_a_generated_pattern(self):
        for name in ('a', 'b'):
            self.course.write(f'nets/{name}.tar.gz', b'\x1f\x8b' + name.encode())
        inventory = self.edited(lambda i: i['files'].update(
            {'nets/*.tar.gz': {'licence': 'MIT', 'origin': 'generated', 'inputs': ['build.py']}}))
        self.assertEqual(self.course.run(inventory), [])
        inventory['files']['nets/*.tar.gz'] = {'licence': 'MIT', 'origin': 'course'}
        self.assertFails(self.course.run(inventory), 'nets/a.tar.gz: an archive or a program, under the pattern')
        inventory['files']['nets/*.tar.gz'] = {'licence': 'MIT', 'origin': 'upstream',
                                               'upstream': {'url': 'https://example.org/'}}
        self.assertFails(self.course.run(inventory), 'nets/*.tar.gz: a pattern cannot cover')

    def test_upstream_text_may_share_a_pattern(self):
        self.course.write('vendor/other.js', 'function other() {}\n')
        inventory = self.edited(lambda i: i['files'].update({'vendor/o*.js': {
            'licence': 'MIT', 'origin': 'upstream', 'upstream': {'url': 'https://example.org/other/'}}}))
        self.assertEqual(self.course.run(inventory), [])
        inventory['files']['vendor/o*.js']['sha256'] = digest(b'function other() {}\n')
        self.assertFails(self.course.run(inventory), 'vendor/o*.js: a pattern cannot cover')

    # Notices and the reporting route (B2, M1, M2, M6, M7).

    def test_bundle_without_notice(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz'].pop('notice'))
        self.assertFails(self.course.run(inventory), 'tools/tools.tar.gz: a bundle needs "notice"')

    def test_bundle_notice_without_report(self):
        self.course.write('tools/NOTICE.txt', 'GPL tools.\n')
        self.assertFails(self.course.run(), 'its notice tools/NOTICE.txt does not give the reporting route')

    def test_bundle_notice_in_another_folder(self):
        self.course.write('NOTICE.txt', NOTICE)
        inventory = self.edited(lambda i: (i['files']['tools/tools.tar.gz'].update(notice='NOTICE.txt'),
                                           i['files'].update({'NOTICE.txt': {'licence': 'MIT', 'origin': 'course'}})))
        self.assertFails(self.course.run(inventory), 'its notice NOTICE.txt is not in the same folder')

    def test_page_without_notice_link(self):
        self.course.write('lessons/one/index.html', f'<a href="{REPORT}">Report</a>')
        self.assertFails(self.course.run(), "lessons/one/index.html: links none of the course's notices")

    def test_page_without_report_route(self):
        self.course.write('index.html', '<a href="./LICENSE.txt">Licence</a>')
        self.assertFails(self.course.run(), 'index.html: cannot reach the reporting route')

    def test_xhtml_pages_count(self):
        self.course.write('lessons/two.xhtml', '<a href="../LICENSE.txt">Licence</a>')
        inventory = self.edited(lambda i: i['files'].update(
            {'lessons/two.xhtml': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.course.run(inventory), 'lessons/two.xhtml: cannot reach the reporting route')

    def test_page_reaches_report_through_a_notice(self):
        self.course.write('index.html', '<a href="./tools/NOTICE.txt">Notices</a>')
        self.assertEqual(self.course.run(), [])

    def test_links_from_the_root_resolve_against_the_base_path(self):
        self.course.write('lessons/one/index.html', f'<a href="/course/LICENSE.txt">L</a><a href="{REPORT}">R</a>')
        self.assertEqual(self.course.run(base_path='/course/'), [])
        self.assertFails(self.course.run(base_path='/other/'), "lessons/one/index.html: links none of the course's")
        self.assertFails(self.course.run(), "lessons/one/index.html: links none of the course's")

    def test_report_route_on_another_branch_does_not_count(self):
        other = REPORT.replace('/blob/main/', '/blob/old/')
        self.course.write('index.html', f'<a href="LICENSE.txt">L</a><a href="{other}">R</a>')
        self.assertFails(self.course.run(), 'index.html: cannot reach the reporting route')

    def test_exempt_pages_need_a_reason_and_a_match(self):
        inventory = self.edited(lambda i: i.update(exempt_pages={'lessons/one/index.html': 'redirect',
                                                                 'nothing/*.html': 'A page that is only a redirect'}))
        self.assertFails(self.course.run(inventory), 'exempt_pages lessons/one/index.html: give the reason',
                         'exempt_pages nothing/*.html: matches no served page')

    def test_exemption_cannot_cover_most_pages(self):
        inventory = self.edited(lambda i: i.update(exempt_pages={'**/*.html': 'Every page here is only a redirect'}))
        self.assertFails(self.course.run(inventory), 'exempt_pages: exempt 2 of 2 pages')
        reason = 'This page is only a redirect to a lesson'
        inventory = self.edited(lambda i: i.update(exempt_pages={'index.html': reason,
                                                                 'lessons/one/index.html': reason}))
        self.assertFails(self.course.run(inventory), 'exempt_pages: exempt 2 of 2 pages')
        inventory['exempt_pages'].pop('index.html')
        self.assertEqual(self.course.run(inventory), [])

    def test_notice_not_served(self):
        inventory = self.edited(lambda i: i['notices'].append('NOTICE.md'))
        self.assertFails(self.course.run(inventory), 'notice NOTICE.md: the site does not serve it')

    def test_notice_must_be_utf8_text(self):
        self.course.write('LICENSE.txt', b'MIT License \xa9 \xff\xfe\n')
        self.assertFails(self.course.run(), 'notice LICENSE.txt: not a UTF-8 text file')

    def test_notice_only_on_a_bundle_or_embedded_file(self):
        for key in ('app.mjs', 'vendor/lib.js'):
            with self.subTest(key=key):
                inventory = self.edited(lambda i: i['files'][key].update(notice='LICENSE.txt'))
                self.assertFails(self.course.run(inventory), f'{key}: only a bundle with others\' work in it, '
                                 'or a file that a page embeds, has "notice"')

    # Manual sets (S3).

    def test_manual_set_file_not_in_checksums(self):
        self.course.write('manuals/pages/cat.1.html', '<p>cat</p>')
        self.assertFails(self.course.run(), 'manuals/pages/cat.1.html: in the manual set folder manuals, but neither')

    def test_manual_set_file_changed(self):
        self.course.write('manuals/NOTICE.md', 'Changed\n')
        self.assertFails(self.course.run(), 'manuals/NOTICE.md: its SHA-256 is not the one in manuals/checksums.json')

    def test_manual_set_file_missing(self):
        (self.course.site / 'manuals/NOTICE.md').unlink()
        self.assertFails(self.course.run(), 'manuals/NOTICE.md: listed in manuals/checksums.json, but the site')

    def test_manual_set_committed_file_differs(self):
        (self.course.root / 'manuals/NOTICE.md').write_text('Other\n')
        self.assertFails(self.course.run(), "manuals/NOTICE.md: the course's manuals/NOTICE.md is not the file")

    def test_manual_set_must_be_built_by_the_tool(self):
        (self.course.root / 'manuals/pages.json').unlink()
        self.assertFails(self.course.run(), 'manual set manuals: pages.json missing beside manuals/checksums.json')

    def test_manual_set_tool_check_must_pass(self):
        check.MANUAL_CHECK = [sys.executable, '-c', 'print("ls.1: no notice"); raise SystemExit(1)']
        self.assertFails(self.course.run(), 'manual set manuals: platform/manuals/check.py: ls.1: no notice')

    def test_manual_set_holds_text_only(self):
        binary = b'\x7fELF\0'
        self.course.write('manuals/pages/tool.bin', binary)
        (self.course.root / 'manuals/pages/tool.bin').write_bytes(binary)
        listing = self.course.root / 'manuals/checksums.json'
        data = json.loads(listing.read_text())
        data['sha256']['pages/tool.bin'] = digest(binary)
        listing.write_text(json.dumps(data))
        self.assertFails(self.course.run(), 'manuals/pages/tool.bin: a manual set holds text only')

    def test_manual_set_listing_outside_the_course(self):
        inventory = self.edited(lambda i: i['manual_sets'].update(manuals='../elsewhere/checksums.json'))
        self.assertFails(self.course.run(inventory), 'manual set manuals: give the path of its checksums.json')


class SpdxTest(unittest.TestCase):
    def test_expressions(self):
        for good in ('MIT', 'GPL-2.0-or-later', 'GPL-2.0+', '(MIT OR Apache-2.0) AND BSD-3-Clause',
                     'GPL-2.0-only WITH Linux-syscall-note', 'LicenseRef-course-notice'):
            self.assertIsNone(check.spdx_problem(good), good)
        for bad in ('', 'MIT and BSD', '(MIT', 'MIT OR', 'MIT WITH', 'MIT BSD', 'MIT)'):
            self.assertIsNotNone(check.spdx_problem(bad), bad)

    def test_needs_source(self):
        self.assertIsNone(check.needs_source('MIT OR Apache-2.0'))
        self.assertEqual(check.needs_source('GPL-2.0-only'), 'copyleft')
        self.assertIn('not an SPDX expression', check.needs_source('see the copyright file'))
        self.assertIn('NOASSERTION is not a licence the check knows', check.needs_source('NOASSERTION'))


class LinkTest(unittest.TestCase):
    def test_resolve(self):
        files = {'index.html', 'LICENSE.txt', 'a/b/index.html', 'a/NOTICE.txt'}
        self.assertEqual(check.resolve('a/b/index.html', '../../LICENSE.txt', files), 'LICENSE.txt')
        self.assertEqual(check.resolve('a/b/index.html', '../NOTICE.txt#x', files), 'a/NOTICE.txt')
        self.assertEqual(check.resolve('a/b/index.html', '../../', files), 'index.html')
        self.assertEqual(check.resolve('index.html', 'a/b/', files), 'a/b/index.html')
        self.assertEqual(check.resolve('index.html', '/c/a/NOTICE.txt', files, '/c/'), 'a/NOTICE.txt')
        self.assertEqual(check.resolve('index.html', '/c/', files, '/c/'), 'index.html')
        self.assertIsNone(check.resolve('index.html', '/a/NOTICE.txt', files, '/c/'))
        self.assertIsNone(check.resolve('index.html', '/a/NOTICE.txt', files))
        self.assertIsNone(check.resolve('index.html', '../../etc/passwd', files))
        self.assertIsNone(check.resolve('index.html', 'https://example.org/LICENSE.txt', files))
        self.assertIsNone(check.resolve('index.html', '#top', files))


def shared_clone(tmp, rules, on_main=True):
    """A git clone of "shared" with rules.json, its commit on origin/main or not."""
    git = Path(tmp) / 'shared'
    (git / 'conformance').mkdir(parents=True)
    (git / 'conformance/rules.json').write_text(json.dumps(rules))
    subprocess.run(['git', 'init', '-q', str(git)], check=True)
    subprocess.run(['git', '-C', str(git), *GIT, 'add', '.'], check=True)
    subprocess.run(['git', '-C', str(git), *GIT, 'commit', '-qm', 'r'], check=True)
    if on_main:
        subprocess.run(['git', '-C', str(git), 'update-ref', 'refs/remotes/origin/main', 'HEAD'], check=True)
    rev = subprocess.run(['git', '-C', str(git), 'rev-parse', 'HEAD'], capture_output=True, text=True,
                         check=True).stdout.strip()
    return git, rev


class ConformanceTest(unittest.TestCase):
    RULES = {'schema': 1, 'conditions': {}, 'retired': [], 'rules': [
        {'id': 'LC-1', 'document': 'd', 'section': 's', 'applies_when': []}]}

    def test_runs_shared_validator(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'CONFORMANCE.json'
            path.write_text(json.dumps({'schema': 1, 'shared_revision': 'x', 'profile': {}, 'answers': {}}))
            errors = check.check_conformance(path)
        self.assertTrue(any('shared_revision must be the 40-character' in e for e in errors))
        self.assertTrue(any('has no answer' in e for e in errors))

    def test_reads_rules_of_the_pinned_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            git, rev = shared_clone(tmp, self.RULES)
            path = Path(tmp) / 'CONFORMANCE.json'
            answers = {'schema': 1, 'shared_revision': rev, 'profile': {},
                       'answers': {'LC-1': {'verdict': 'meets', 'evidence': 'ok'}}}
            path.write_text(json.dumps(answers))
            self.assertEqual(check.check_conformance(path, git), [])
            answers['shared_revision'] = 'f' * 40
            path.write_text(json.dumps(answers))
            self.assertIn("is not a commit on shared's main", check.check_conformance(path, git)[0])

    def test_pinned_revision_must_be_on_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            git, rev = shared_clone(tmp, self.RULES, on_main=False)
            subprocess.run(['git', '-C', str(git), *GIT, 'commit', '-q', '--allow-empty', '-m', 'main'], check=True)
            subprocess.run(['git', '-C', str(git), 'update-ref', 'refs/remotes/origin/main', 'HEAD'], check=True)
            subprocess.run(['git', '-C', str(git), 'checkout', '-q', '--detach', rev], check=True)
            subprocess.run(['git', '-C', str(git), *GIT, 'commit', '-q', '--allow-empty', '-m', 'side'], check=True)
            side = subprocess.run(['git', '-C', str(git), 'rev-parse', 'HEAD'], capture_output=True, text=True,
                                  check=True).stdout.strip()
            path = Path(tmp) / 'CONFORMANCE.json'
            path.write_text(json.dumps({'schema': 1, 'shared_revision': side, 'profile': {},
                                        'answers': {'LC-1': {'verdict': 'meets', 'evidence': 'ok'}}}))
            self.assertIn("is not a commit on shared's main", check.check_conformance(path, git)[0])


class MainTest(unittest.TestCase):
    def test_inventory_missing_or_not_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'site').mkdir()
            for content, message in ((None, 'inventory: '), ('{"schema": 1,', 'is not JSON'),
                                     (b'\xff\xfe{}', 'is not JSON')):
                with self.subTest(message=message):
                    inventory = Path(tmp) / 'served-files.json'
                    if content is None:
                        inventory.unlink(missing_ok=True)
                    else:
                        inventory.write_bytes(content if isinstance(content, bytes) else content.encode())
                    errors = io.StringIO()
                    with contextlib.redirect_stderr(errors), contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(check.main(['--course', tmp, '--site', 'site']), 1)
                    self.assertIn(message, errors.getvalue())
                    if content is None:
                        self.assertIn('served-files.json does not exist', errors.getvalue())

    def test_paths_stay_in_the_course(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'site').mkdir()
            (Path(tmp) / 'out').symlink_to('/etc')
            for args in (['--site', '../elsewhere'], ['--site', 'site', '--inventory', '/etc/passwd'],
                         ['--site', 'out'], ['--site', 'site', '--base-path', 'nope']):
                with self.subTest(args=args), self.assertRaises(SystemExit):
                    check.main(['--course', tmp, *args])

    def test_exit_status_and_messages(self):
        tool, check.MANUAL_CHECK = check.MANUAL_CHECK, PASS
        try:
            with tempfile.TemporaryDirectory() as tmp:
                course = Fixture(tmp)
                (course.root / 'served-files.json').write_text(json.dumps(course.inventory))
                (course.root / 'sources.json').write_text(json.dumps(course.sources))
                out, errors = io.StringIO(), io.StringIO()
                args = ['--course', tmp, '--site', 'site', '--sources', 'sources.json']
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors):
                    self.assertEqual(check.main(args), 0)
                self.assertIn('served files match the inventory', out.getvalue())
                course.write('stray.bin', b'\0')
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors):
                    self.assertEqual(check.main(args), 1)
                self.assertIn('error: stray.bin: served, but the inventory does not list it', errors.getvalue())
                self.assertIn('not a legal opinion', errors.getvalue())
        finally:
            check.MANUAL_CHECK = tool


if __name__ == '__main__':
    unittest.main()
