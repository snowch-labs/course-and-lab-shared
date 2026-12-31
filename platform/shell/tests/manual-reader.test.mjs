// SPDX-License-Identifier: MIT
// Unit tests of manual-reader.mjs on the fixture set (tests/fixtures/manual-set):
// the index, `man NAME` and its replies.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {findPage, manCommand, manReply, nearPages, pageEntry, readManualSet} from '../src/manual-reader.mjs';

const base = 'https://example.org/course/manuals/';
const data = JSON.parse(await readFile(new URL('./fixtures/manual-set/index.json', import.meta.url), 'utf8'));
const set = readManualSet(data, base);

test('the set knows each page by id, by file and, for a manual page, by name', () => {
  assert.deepEqual(set.pages.map(page => [page.id, page.kind, page.title]), [
    ['ip.8', 'man', 'ip(8)'], ['ip-route.8', 'man', 'ip-route(8)'], ['ping.8', 'man', 'ping(8)'],
    ['demo-guide', 'document', 'The demo course guide, chapter 1'], ['src-count.c', 'source', 'src/count.c'], ['figures', 'document', 'The demo course guide, figures'], ['rules.1', 'man', 'rules(1)'], ['lost.1', 'man', 'lost(1)'],
    ...['trailing', 'hidden', 'styled', 'scripted', 'tiny', 'handlers'].map(name => [`${name}.1`, 'man', `${name}(1)`])]);
  assert.equal(set.byFile.get(base + 'pages/ip-route.8.html'), 'ip-route.8');
  assert.deepEqual(set.names.get('nonotice'), ['lost.1'], 'an alias names its page');
  assert.equal(set.names.has('demo-guide'), false, 'only manual pages have names for man');
});

test('a page entry is checked: kind, id, file inside the set, and a name for a manual page', () => {
  assert.equal(pageEntry({id: 'x', file: 'pages/x.html', kind: 'source', path: 'kernel/proc.c'}).title, 'kernel/proc.c');
  assert.equal(pageEntry({id: 'x', file: 'pages/x.html', name: 'x'}).title, 'x', 'a manual page without a section');
  assert.throws(() => pageEntry({id: 'x', file: 'pages/x.html', kind: 'book'}), /kind must be/);
  assert.throws(() => pageEntry({id: 'x', file: '../x.html', name: 'x'}), /inside the set/);
  assert.equal(pageEntry({id: 'x', file: 'source/dnsmasq-2.90-4~deb12u2/x.html', kind: 'source'}).file, 'source/dnsmasq-2.90-4~deb12u2/x.html', 'Debian names have ~');
  for (const file of ['x.html~', '~x/x.html', 'x~/x.html']) assert.throws(() => pageEntry({id: 'x', file, name: 'x'}), /inside the set/, file);
  assert.throws(() => pageEntry({id: 'x', file: 'pages/x.html'}), /needs a name/);
  assert.throws(() => readManualSet({pages: [data.pages[0], data.pages[0]]}, base), /twice/);
});

test('man finds a page by name, by name and section, and by id', () => {
  const id = line => { const found = manCommand(set, line); return found?.page?.id ?? found?.kind ?? null; };
  assert.deepEqual(['man ip-route', 'man 8 ip', 'man ip.8', 'man ip(8)', 'man -a ping', '  man ping  ', 'man 1 ip', 'man', 'ls', 'manual ip', 'man demo-guide'].map(id),
    ['ip-route.8', 'ip.8', 'ip.8', 'ip.8', 'ping.8', 'ping.8', 'unknown', 'which', null, null, 'unknown']);
  assert.equal(findPage(set, 'nonotice'), 'lost.1');
  assert.deepEqual(['man IP', 'man PING', "man 'ip(8)'", 'man "ip-route"', 'man 8 IP-ROUTE'].map(id), ['ip.8', 'ping.8', 'ip.8', 'ip-route.8', 'ip-route.8'], 'as man-db: any case, and a quoted name');
  assert.equal(manCommand(set, 'man ping | grep -c').kind, 'piped');
  assert.equal(manCommand(set, 'man ping | grep -c').page.id, 'ping.8');
});

test('a page whose name starts with an underscore, such as _exit(2), is found', () => {
  const one = readManualSet({...data, pages: [{id: '_exit.2', file: 'pages/_exit.2.html', name: '_exit', section: '2'}]}, base);
  assert.equal(one.byFile.get(new URL('pages/_exit.2.html', base).href), '_exit.2');
  for (const line of ['man _exit', 'man 2 _exit', 'man _exit.2', "man '_exit(2)'"]) assert.equal(manCommand(one, line).page?.id, '_exit.2', line);
});

test('a name that is not a page gets the pages with names near it', () => {
  assert.deepEqual(nearPages(set, 'ip-rout').map(page => page.id), ['ip.8', 'ip-route.8']);
  assert.deepEqual(nearPages(set, 'pong').map(page => page.id), ['ping.8']);
  assert.deepEqual(nearPages(set, 'tcpdump'), []);
});

test('the terminal says where the page opened, or what there is instead', () => {
  assert.match(manReply(manCommand(set, 'man ip-route')), /^ip-route\(8\) is open in Manuals/);
  assert.equal(manReply(manCommand(set, 'man pong')), 'No manual page for pong in this course. Pages with a similar name: ping(8). Manuals lists every page.');
  assert.match(manReply(manCommand(set, 'man ping | less')), /cannot go through a pipe.*ping\(8\) is open there now/);
  assert.match(manReply(manCommand(set, 'man')), /^Which page\?/);
  assert.match(manReply({kind: 'failed'}), /did not load/);
  assert.equal(manReply(manCommand(set, 'man ping'), {page: page => `Opened ${page.id}.`}), 'Opened ping.8.', 'a course can give its own words');
});

test('the list of a course\'s files takes the folder names of a manual set\'s sources, and still no path out', async () => {
  const {listCourseFiles, readCourseFiles} = await import('../src/course-files.mjs');
  const list = await listCourseFiles({'index.html': Buffer.from('x'), 'manuals/source/iputils-20221126-1+deb12u1/installed/ping.8': Buffer.from('y'),
    'runtime.json': Buffer.from(JSON.stringify({runtimes: [{tag: 'runtime-v1', runtime_url: 'https://example.org/runtime/v1/'}]}))});
  assert.ok(list.files.some(file => file.path.includes('+deb12u1')));
  for (const path of ['../x', './x', '.hidden/x', 'a/../x', 'a//x', '/x']) {
    assert.throws(() => readCourseFiles({...list, files: [...list.files, {path, bytes: 0, sha256: list.files[0].sha256}]}), /course-files\.json/, path);
  }
});
