# SPDX-License-Identifier: MIT
"""Tests of check.py: a passing fixture, and each way the check fails."""
import copy
import hashlib
import io
import json
from pathlib import Path
import contextlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402

REPORT = check.REPORT + '#report-a-concern'
NOTICE = f'GPL-2.0 tools in this folder. Report a missing source: {REPORT}\n'
PAGE = '<!doctype html><title>x</title><a href="{up}LICENSE.txt">Licence</a> <a href="{report}">Report</a>'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Fixture:
    """A small course: a site with a page, a licence, a GPL bundle with its notice, an upstream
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
        set_digests = {n[len('manuals/'):]: digest((self.site / n).read_bytes())
                       for n in self.files if n.startswith('manuals/')}
        (self.root / 'manuals').mkdir()
        (self.root / 'manuals/checksums.json').write_text(json.dumps({'format': 1, 'sha256': set_digests}))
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

    def run(self, inventory=None, sources='default'):
        return check.check_site(self.site, self.inventory if inventory is None else inventory, self.root,
                                self.sources if sources == 'default' else sources)


class CheckSiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.course = Fixture(self.tmp.name)

    def tearDown(self):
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

    def test_unlisted_file(self):
        (self.course.site / 'extra.woff2').write_bytes(b'font')
        self.assertFails(self.course.run(), 'extra.woff2: served, but the inventory does not list it')

    def test_hidden_file_is_served_too(self):
        (self.course.site / '.nojekyll').write_text('')
        self.assertFails(self.course.run(), '.nojekyll: served, but the inventory does not list it')

    def test_entry_that_matches_nothing(self):
        inventory = self.edited(lambda i: i['files'].update({'gone.js': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.course.run(inventory), 'gone.js: in the inventory, but the site serves no such file')

    def test_two_patterns_match(self):
        inventory = self.edited(lambda i: i['files'].update({'lessons/': {'licence': 'MIT', 'origin': 'course'}}))
        self.assertFails(self.course.run(inventory), 'lessons/one/index.html: matches more than one pattern')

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
        (self.course.site / 'vendor/lib.js').write_text('function lib() { return 2; }\n')
        self.assertFails(self.course.run(), 'vendor/lib.js: its SHA-256 is not the one in the inventory')

    def test_generated_without_inputs(self):
        inventory = self.edited(lambda i: i['files']['**/*.html'].pop('inputs'))
        self.assertFails(self.course.run(inventory), '**/*.html: a generated file needs "inputs"')

    def test_generated_input_missing(self):
        inventory = self.edited(lambda i: i['files']['**/*.html'].update(inputs=['nothere.py', 'docs/*.md']))
        self.assertFails(self.course.run(inventory), 'input nothere.py does not exist',
                         'input docs/*.md matches no file')

    def test_copyleft_without_source(self):
        inventory = self.edited(lambda i: i['files']['vendor/lib.js'].pop('source'))
        self.assertFails(self.course.run(inventory), 'vendor/lib.js: copyleft, with no source')

    def test_copyleft_part_without_source(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][0].pop('source'))
        self.assertFails(self.course.run(inventory), 'part grep 3.8, under GPL-3+: copyleft, with no source')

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
        (self.course.site / 'tools/grep-3.8.tar').write_bytes(b'source')
        inventory = self.edited(lambda i: (
            i['files']['tools/tools.tar.gz']['parts'][0].update(source=['site:tools/grep-3.8.tar']),
            i['files'].update({'tools/grep-3.8.tar': {
                'licence': 'GPL-3.0-or-later', 'origin': 'upstream', 'upstream': {'url': 'https://example.org/'},
                'notice': 'tools/NOTICE.txt', 'source': ['self']}})))
        self.assertFails(self.course.run(inventory), 'tools/grep-3.8.tar: needs its "sha256"',
                         'its source site:tools/grep-3.8.tar needs its own entry with its sha256',
                         '"self" is only for a text file')

    def test_site_source_passes_when_pinned(self):
        (self.course.site / 'tools/grep-3.8.tar').write_bytes(b'source')
        inventory = self.edited(lambda i: (
            i['files']['tools/tools.tar.gz']['parts'][0].update(source=['site:tools/grep-3.8.tar']),
            i['files'].update({'tools/grep-3.8.tar': {
                'licence': 'GPL-3.0-or-later', 'origin': 'upstream', 'upstream': {'url': 'https://example.org/'},
                'sha256': digest(b'source'), 'notice': 'tools/NOTICE.txt',
                'source': ['site:tools/grep-3.8.tar']}})))
        self.assertEqual(self.course.run(inventory), [])

    def test_source_file_shipped_in_the_site(self):
        (self.course.site / 'tools/grep-3.8.tar.xz').write_bytes(b'source')
        entry = {'licence': 'GPL-3.0-or-later', 'origin': 'source', 'sha256': digest(b'source')}
        inventory = self.edited(lambda i: (
            i['files']['tools/tools.tar.gz']['parts'][0].update(source=['site:tools/grep-3.8.tar.xz']),
            i['files'].update({'tools/grep-3.8.tar.xz': entry})))
        self.assertEqual(self.course.run(inventory), [])
        inventory['files']['tools/tools.tar.gz']['parts'][0]['source'] = ['release:grep-3.8.tar']
        self.assertFails(self.course.run(inventory), 'tools/grep-3.8.tar.xz: a source file that no entry names')
        inventory['files']['tools/*.tar.xz'] = inventory['files'].pop('tools/grep-3.8.tar.xz')
        self.assertFails(self.course.run(inventory), 'tools/*.tar.xz: a pattern cannot cover')

    def test_course_archives_may_share_a_pattern(self):
        for name in ('a', 'b'):
            (self.course.site / 'nets').mkdir(exist_ok=True)
            (self.course.site / f'nets/{name}.tar.gz').write_bytes(b'\x1f\x8b' + name.encode())
        inventory = self.edited(lambda i: i['files'].update(
            {'nets/*.tar.gz': {'licence': 'MIT', 'origin': 'generated', 'inputs': ['build.py']}}))
        self.assertEqual(self.course.run(inventory), [])
        inventory['files']['nets/*.tar.gz'].update(origin='upstream', upstream={'url': 'https://example.org/'})
        self.assertFails(self.course.run(inventory), 'nets/*.tar.gz: a pattern cannot cover')

    def test_upstream_text_may_share_a_pattern(self):
        (self.course.site / 'vendor/other.js').write_text('function other() {}\n')
        inventory = self.edited(lambda i: i['files'].update({'vendor/o*.js': {
            'licence': 'MIT', 'origin': 'upstream', 'upstream': {'url': 'https://example.org/other/'}}}))
        self.assertEqual(self.course.run(inventory), [])
        inventory['files']['vendor/o*.js']['sha256'] = digest(b'function other() {}\n')
        self.assertFails(self.course.run(inventory), 'vendor/o*.js: a pattern cannot cover a file pinned by SHA-256')

    def test_self_is_not_for_binaries(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz']['parts'][0].update(source=['self']))
        self.assertFails(self.course.run(inventory), '"self" is only for a text file')

    def test_pattern_cannot_cover_copyleft(self):
        inventory = self.edited(lambda i: i['files'].update({'vendor/*.js': i['files'].pop('vendor/lib.js')}))
        self.assertFails(self.course.run(inventory), 'vendor/*.js: a pattern cannot cover')

    def test_every_copyleft_family_needs_source(self):
        for licence in ('GPL-2.0-only', 'LGPL-2.1-or-later', 'AGPL-3.0-only', 'MPL-2.0', 'EPL-2.0', 'CDDL-1.0',
                        'EUPL-1.2', 'OSL-3.0', 'CPL-1.0', 'GFDL-1.3-only', 'MIT OR GPL-2.0-only',
                        'CECILL-2.1', 'SSPL-1.0'):
            with self.subTest(licence=licence):
                inventory = self.edited(lambda i: (i['files']['vendor/lib.js'].update(licence=licence),
                                                   i['files']['vendor/lib.js'].pop('source')))
                self.assertFails(self.course.run(inventory), 'copyleft, with no source')
        for licence in ('MIT', 'BSD-3-Clause', 'Apache-2.0', 'ISC', 'Zlib', 'CC-BY-4.0', 'CC-BY-SA-4.0'):
            self.assertFalse(check.copyleft(licence), licence)

    def test_licence_text_is_not_code(self):
        (self.course.site / 'COPYING').write_text('GNU GENERAL PUBLIC LICENSE\n')
        inventory = self.edited(lambda i: i['files'].update(
            {'COPYING': {'licence': 'GPL-2.0-only', 'origin': 'licence-text'}}))
        self.assertEqual(self.course.run(inventory), [])

    def test_bundle_without_notice(self):
        inventory = self.edited(lambda i: i['files']['tools/tools.tar.gz'].pop('notice'))
        self.assertFails(self.course.run(inventory), 'tools/tools.tar.gz: a bundle needs "notice"')

    def test_bundle_notice_without_report(self):
        (self.course.site / 'tools/NOTICE.txt').write_text('GPL tools.\n')
        self.assertFails(self.course.run(), 'its notice tools/NOTICE.txt does not give the reporting route')

    def test_page_without_notice_link(self):
        (self.course.site / 'lessons/one/index.html').write_text(f'<a href="{REPORT}">Report</a>')
        self.assertFails(self.course.run(), "lessons/one/index.html: links none of the course's notices")

    def test_page_without_report_route(self):
        (self.course.site / 'index.html').write_text('<a href="./LICENSE.txt">Licence</a>')
        self.assertFails(self.course.run(), 'index.html: cannot reach the reporting route')

    def test_page_reaches_report_through_a_notice(self):
        (self.course.site / 'index.html').write_text('<a href="./tools/NOTICE.txt">Notices</a>')
        self.assertEqual(self.course.run(), [])

    def test_report_route_on_another_branch_does_not_count(self):
        other = REPORT.replace('/blob/main/', '/blob/old/')
        (self.course.site / 'index.html').write_text(f'<a href="LICENSE.txt">L</a><a href="{other}">R</a>')
        self.assertFails(self.course.run(), 'index.html: cannot reach the reporting route')

    def test_exempt_pages_need_a_reason_and_a_match(self):
        inventory = self.edited(lambda i: i.update(exempt_pages={'lessons/one/index.html': 'redirect',
                                                                 'nothing/*.html': 'A page that is only a redirect'}))
        self.assertFails(self.course.run(inventory), 'exempt_pages lessons/one/index.html: give the reason',
                         'exempt_pages nothing/*.html: matches no served page')

    def test_notice_not_served(self):
        inventory = self.edited(lambda i: i['notices'].append('NOTICE.md'))
        self.assertFails(self.course.run(inventory), 'notice NOTICE.md: the site does not serve it')

    def test_manual_set_file_not_in_checksums(self):
        (self.course.site / 'manuals/pages/cat.1.html').write_text('<p>cat</p>')
        self.assertFails(self.course.run(), 'manuals/pages/cat.1.html: in the manual set folder manuals, but neither')

    def test_manual_set_file_changed(self):
        (self.course.site / 'manuals/NOTICE.md').write_text('Changed\n')
        self.assertFails(self.course.run(), 'manuals/NOTICE.md: its SHA-256 is not the one in manuals/checksums.json')

    def test_manual_set_file_missing(self):
        (self.course.site / 'manuals/NOTICE.md').unlink()
        self.assertFails(self.course.run(), 'manuals/NOTICE.md: listed in manuals/checksums.json, but the site does not serve it')

    def test_symbolic_link(self):
        (self.course.site / 'link.txt').symlink_to(self.course.site / 'LICENSE.txt')
        self.assertFails(self.course.run(), 'link.txt: a symbolic link')

    def test_unknown_fields(self):
        inventory = self.edited(lambda i: (i.update(extra=1), i['files']['app.mjs'].update(licnece='MIT')))
        self.assertFails(self.course.run(inventory), 'inventory: unknown field "extra"',
                         'app.mjs: unknown field "licnece"')

    def test_wrong_schema(self):
        self.assertFails(self.course.run({'files': {}}), 'must be an object with "schema": 1')


class SpdxTest(unittest.TestCase):
    def test_expressions(self):
        for good in ('MIT', 'GPL-2.0-or-later', 'GPL-2.0+', '(MIT OR Apache-2.0) AND BSD-3-Clause',
                     'GPL-2.0-only WITH Linux-syscall-note', 'LicenseRef-course-notice'):
            self.assertIsNone(check.spdx_problem(good), good)
        for bad in ('', 'MIT and BSD', '(MIT', 'MIT OR', 'MIT WITH', 'MIT BSD', 'MIT)'):
            self.assertIsNotNone(check.spdx_problem(bad), bad)


class LinkTest(unittest.TestCase):
    def test_resolve(self):
        files = {'index.html', 'LICENSE.txt', 'a/b/index.html', 'a/NOTICE.txt'}
        self.assertEqual(check.resolve('a/b/index.html', '../../LICENSE.txt', files), 'LICENSE.txt')
        self.assertEqual(check.resolve('a/b/index.html', '../NOTICE.txt#x', files), 'a/NOTICE.txt')
        self.assertEqual(check.resolve('a/b/index.html', '../../', files), 'index.html')
        self.assertEqual(check.resolve('index.html', 'a/b/', files), 'a/b/index.html')
        self.assertIsNone(check.resolve('index.html', '../../etc/passwd', files))
        self.assertIsNone(check.resolve('index.html', 'https://example.org/LICENSE.txt', files))
        self.assertIsNone(check.resolve('index.html', '#top', files))


class ConformanceTest(unittest.TestCase):
    def test_runs_shared_validator(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'CONFORMANCE.json'
            path.write_text(json.dumps({'schema': 1, 'shared_revision': 'x', 'profile': {}, 'answers': {}}))
            errors = check.check_conformance(path)
        self.assertTrue(any('shared_revision must be the 40-character' in e for e in errors))
        self.assertTrue(any('has no answer' in e for e in errors))

    def test_reads_rules_of_the_pinned_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            git = Path(tmp) / 'shared'
            (git / 'conformance').mkdir(parents=True)
            rules = {'schema': 1, 'conditions': {}, 'retired': [], 'rules': [
                {'id': 'LC-1', 'document': 'd', 'section': 's', 'applies_when': []}]}
            (git / 'conformance/rules.json').write_text(json.dumps(rules))
            env = ['-c', 'user.name=t', '-c', 'user.email=t@example.invalid']
            subprocess.run(['git', 'init', '-q', str(git)], check=True)
            subprocess.run(['git', '-C', str(git), *env, 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(git), *env, 'commit', '-qm', 'r'], check=True)
            rev = subprocess.run(['git', '-C', str(git), 'rev-parse', 'HEAD'], capture_output=True, text=True,
                                 check=True).stdout.strip()
            path = Path(tmp) / 'CONFORMANCE.json'
            answers = {'schema': 1, 'shared_revision': rev, 'profile': {},
                       'answers': {'LC-1': {'verdict': 'meets', 'evidence': 'ok'}}}
            path.write_text(json.dumps(answers))
            self.assertEqual(check.check_conformance(path, git), [])
            answers['shared_revision'] = 'f' * 40
            path.write_text(json.dumps(answers))
            self.assertIn('is not a commit of shared', check.check_conformance(path, git)[0])


class MainTest(unittest.TestCase):
    def test_paths_stay_in_the_course(self):
        with self.assertRaises(SystemExit):
            check.main(['--course', '.', '--site', '../elsewhere'])
        with self.assertRaises(SystemExit):
            check.main(['--course', '.', '--site', 'site', '--inventory', '/etc/passwd'])

    def test_exit_status_and_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            course = Fixture(tmp)
            (course.root / 'served-files.json').write_text(json.dumps(course.inventory))
            (course.root / 'sources.json').write_text(json.dumps(course.sources))
            out, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors):
                self.assertEqual(check.main(['--course', tmp, '--site', 'site', '--sources', 'sources.json']), 0)
            self.assertIn('served files match the inventory', out.getvalue())
            (course.site / 'stray.bin').write_bytes(b'\0')
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors):
                self.assertEqual(check.main(['--course', tmp, '--site', 'site', '--sources', 'sources.json']), 1)
            self.assertIn('error: stray.bin: served, but the inventory does not list it', errors.getvalue())
            self.assertIn('not a legal opinion', errors.getvalue())


if __name__ == '__main__':
    unittest.main()
