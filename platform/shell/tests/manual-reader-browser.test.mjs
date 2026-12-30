// SPDX-License-Identifier: MIT
// Browser journeys of the manual reader (manual-reader.mjs) in the Manuals panel
// (manuals.mjs) and on its own page, on a small course of small pages with the
// fixture set (tests/fixtures/manual-set). The course saves itself with
// course-copy.mjs and course-worker.js, so "offline" is the shell's own copy:
// a server that destroys every connection. SHELL_EVIDENCE names where the
// screenshots go (default: a temporary directory).
import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {mkdir, readdir, readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, relative} from 'node:path';
import {fileURLToPath} from 'node:url';
import {listCourseFiles} from '../src/course-files.mjs';

const require = createRequire(import.meta.url);
let chromium;
try { ({chromium} = require('playwright')); } catch { /* Reported by the skip below. */ }
const skip = chromium ? false : 'the playwright package is not installed';
const evidence = process.env.SHELL_EVIDENCE || join(tmpdir(), 'shell-evidence');
const src = fileURLToPath(new URL('../src/', import.meta.url));
const fixture = fileURLToPath(new URL('./fixtures/manual-set/', import.meta.url));
const types = {html: 'text/html; charset=utf-8', mjs: 'text/javascript', js: 'text/javascript', css: 'text/css', json: 'application/json', md: 'text/markdown', txt: 'text/plain', svg: 'image/svg+xml'};

async function folder(dir, prefix) {
  const files = {};
  for (const entry of await readdir(dir, {recursive: true, withFileTypes: true})) {
    if (!entry.isFile()) continue;
    const path = join(entry.parentPath, entry.name);
    files[prefix + relative(dir, path).split('\\').join('/')] = await readFile(path);
  }
  return files;
}

const style = ['course-parts.css', 'code-runner.css', 'app-status.css', 'manuals.css', 'manual-reader.css'].map(name => `<link rel="stylesheet" href="shell/${name}">`).join('');
const index = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reader course</title>${style}
<header class="site-header"><a class="brand" href="./">Reader course</a><div class="site-nav header-actions"><button type="button" id="app-status-open" class="lab-header-control">Settings</button></div></header>
<main class="page"><h1 tabindex="-1">A lesson</h1><p>A lesson with a terminal. <a href="#two" id="to-two">Lesson two</a></p>
<p>See <a id="lesson-link" href="?manual=ping.8&amp;manual-at=c" data-manual-page="ping.8" data-manual-anchor="c">the count option of ping</a> and <a id="lesson-missing" href="#three" data-manual-page="nope.1">a page the set lacks</a>. <a id="lesson-blank" href="?manual=ip.8" target="_blank" data-manual-page="ip.8">ip(8) in a new tab</a>.</p>
<form id="term"><label for="term-input">Command</label> <input id="term-input" autocomplete="off"> <button type="submit">Run</button></form>
<pre id="term-out"></pre></main>
<script type="module" src="app.mjs"></script></html>`;
const app = `import {mountManuals} from './shell/manuals.mjs';
import {mountCourseCopy} from './shell/course-copy.mjs';
const q = new URLSearchParams(location.search), root = new URL('./', import.meta.url);
globalThis.copy = mountCourseCopy({appId: 'reader', root, pauseMs: 10});
const references = {
  one: [{tool: 'ip', version: 'iproute2 6.1.0-3', command: 'man ip', docs: 'https://manpages.debian.org/bookworm/iproute2/ip.8.en.html', page: 'ip.8'},
        {tool: 'ping', version: 'iputils 20221126', command: 'man ping', docs: 'https://manpages.debian.org/bookworm/iputils-ping/ping.8.en.html', page: 'ping.8', anchor: 'c',
         note: 'ping -c says how many requests it sends.'}],
  two: [{tool: 'nvidia-smi', version: '550', docs: 'https://docs.nvidia.com/deploy/nvidia-smi/index.html'},
        {tool: 'The demo guide', version: '1', docs: 'https://example.org/guide', page: 'demo-guide', anchor: 'tasks'},
        {tool: 'count.c', version: '1', docs: 'https://example.org/count.c', page: 'src-count.c'}],
  three: [],
  four: [{tool: 'Figures', version: '1', docs: 'https://example.org/figures', page: 'figures'}],
  five: [{tool: 'page only', version: '1', page: 'ip.8'},
         {tool: 'link only', version: '1', docs: 'https://example.org/link-only'},
         {tool: 'both', version: '1', docs: 'https://example.org/both', page: 'ping.8'}],
};
const out = document.querySelector('#term-out');
async function run(command) {
  const reply = await globalThis.manuals?.man(command);
  out.textContent += '$ ' + command + '\\n' + (reply ?? '(sent to the guest)') + '\\n';
}
const reference = {calls: [{id: 'ping', group: 'Ask for a reply', name: 'ping -c COUNT HOST', what: 'Sends COUNT requests.', example: 'ping -c 3 10.0.0.2',
  first: 'lesson 1.2', manual: 'iputils', docs: 'https://manpages.debian.org/bookworm/iputils-ping/ping.8.en.html', page: 'ping.8', anchor: 'c'}],
  manuals: [{name: 'iputils', version: '20221126', docs: 'https://github.com/iputils/iputils'}], lessons: {one: ['ping']}};
// ?links: one call with a page only, one with a link only and one with both.
if (q.has('links')) {
  const call = (id, more) => ({id, group: 'Links', name: id, what: id, example: id, first: 'lesson 1.2', manual: 'iputils', ...more});
  reference.calls = [call('page only', {page: 'ip.8'}), call('link only', {docs: 'https://example.org/link-only'}),
    call('both', {docs: 'https://example.org/both', page: 'ping.8'})];
  reference.lessons = {};
}
globalThis.manuals = mountManuals({appId: 'reader', ...(q.has('calls') ? {reference} : {references: q.get('set') === 'only' ? undefined : references}),
  set: q.get('set') === '0' ? undefined : {url: new URL('manuals/', root).href, ...(q.has('nopage') ? {} : {pageUrl: new URL('manuals/', root).href}), keepAll: q.has('keep'),
    ...(q.has('blank') ? {text: {from: () => '', goNotice: ' ', notice: '', notices: '', excerpts: ''}} : {})},
  runInTerminal: run});
document.querySelector('#term').addEventListener('submit', event => { event.preventDefault(); run(document.querySelector('#term-input').value); });`;
const own = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Manuals</title>${style.replaceAll('href="shell/', 'href="../shell/')}
<main class="page"><h1>Manuals</h1><div data-reader></div></main>
<script type="module">import {mountManualPage} from '../shell/manual-reader.mjs';
import {mountCourseCopy} from '../shell/course-copy.mjs';
globalThis.copy = mountCourseCopy({appId: 'reader', root: new URL('../', location.href), pauseMs: 10});
globalThis.reader = mountManualPage(document.querySelector('[data-reader]'), {set: './', heading: 'h2'});</script></html>`;

async function course() {
  const files = {...await folder(src, 'shell/'), ...await folder(fixture, 'manuals/'),
    'index.html': Buffer.from(index), 'app.mjs': Buffer.from(app), 'manuals/index.html': Buffer.from(own),
    'runtime.json': Buffer.from(JSON.stringify({runtimes: [{tag: 'runtime-v1', runtime_url: 'https://example.org/runtime/v1/'}]}))};
  delete files['shell/service-worker.js'];
  const list = await listCourseFiles(files);
  return {...files, 'course-files.json': Buffer.from(JSON.stringify(list)), 'sw.js': Buffer.from("self.COURSE_ID = 'reader';\nimportScripts('shell/course-worker.js');\n")};
}
async function serve(t) {
  const site = {files: await course(), mode: 'up'};
  const server = createServer((request, response) => {
    if (site.mode === 'refuse') return request.socket.destroy();
    const url = new URL(request.url, 'http://localhost');
    if (!url.pathname.startsWith('/course/')) return response.writeHead(404).end();
    let path = decodeURIComponent(url.pathname.slice('/course/'.length));
    if (path === '' || path.endsWith('/')) path += 'index.html';
    site.onRequest?.(path);
    // A response that a test holds until something has happened.
    if (site.hold?.[path]) { const held = site.hold[path]; delete site.hold[path]; return held.then(() => server.emit('request', request, response)); }
    // A body that a test gives once, in place of the file.
    if (site.once?.[path]) { const body = site.once[path]; delete site.once[path]; return response.writeHead(200, {'Content-Type': types[path.split('.').pop()] ?? 'text/plain', 'Cache-Control': 'no-cache'}).end(body); }
    const body = site.files[path], wait = site.delay?.[path];
    if (body && wait) return setTimeout(() => response.writeHead(200, {'Content-Type': types[path.split('.').pop()] ?? 'text/plain', 'Cache-Control': 'no-cache'}).end(body), wait);
    if (body) return response.writeHead(200, {'Content-Type': types[path.split('.').pop()] ?? 'text/plain', 'Cache-Control': 'no-cache'}).end(body);
    return response.writeHead(404, {'Content-Type': 'text/html'}).end('<h1>Not found</h1>');
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => { server.closeAllConnections(); server.close(); });
  site.url = `http://127.0.0.1:${server.address().port}/course/`;
  site.go = mode => { site.mode = mode; if (mode === 'refuse') server.closeAllConnections(); };
  return site;
}
async function launch(t) {
  let browser;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  return browser;
}
async function open(t, {width = 1200, height = 900, scheme = 'light'} = {}) {
  const browser = await launch(t);
  const context = await browser.newContext({viewport: {width, height}, colorScheme: scheme}), errors = [];
  context.on('page', page => page.on('pageerror', error => errors.push(String(error))));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  return context;
}
const focused = page => page.evaluate(() => {
  const node = document.activeElement;
  return node?.id || node?.dataset?.manualsClose !== undefined && 'close' || node?.className || node?.tagName;
});
const ready = page => page.waitForFunction(() => globalThis.copy && globalThis.manuals !== undefined);
const shown = page => page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-view] .manual-title'));
const title = page => page.locator('#manuals-dialog .manual-title').innerText();
const isOpen = page => page.evaluate(() => document.querySelector('#manuals-dialog')?.matches(':popover-open') ?? false);

// Per entry: the pages its Read buttons open, and where its outside links lead.
const ways = items => items.evaluateAll(nodes => nodes.map(node => [
  [...node.querySelectorAll('[data-read-page]')].map(button => button.dataset.readPage),
  [...node.querySelectorAll('a[target="_blank"]')].map(a => a.getAttribute('href'))]));
const expected = [[['ip.8'], []], [[], ['https://example.org/link-only']], [['ping.8'], ['https://example.org/both']]];

for (const [kind, address, items] of [['an entry', '#five', '.manuals-list > li'], ['a call', '?calls&links#one', '.manuals-call']])
  test(`${kind} with a page only has no outside link, one with a link only keeps it, and one with both shows both`, {skip, timeout: 60_000}, async t => {
    const site = await serve(t), context = await open(t), page = await context.newPage();
    await page.goto(site.url + address);
    await ready(page);
    const panel = page.locator('#manuals-dialog');
    await page.locator('#manuals-open').click();
    await panel.locator('[data-read-page="ping.8"]').waitFor({state: 'attached'});
    assert.deepEqual(await ways(panel.locator(items)), expected);
    if (kind === 'a call') await panel.locator('.manuals-call > summary').first().click();
    await panel.locator('[data-read-page="ip.8"]').click();
    await shown(page);
    assert.match(await title(page), /^ip\(8\)/, 'the page without a link still opens');
  });

test('an entry with a shipped page opens it whole, with its notice, its sections, find, links and option anchors', {skip, timeout: 120_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '#one');
  await ready(page);
  const control = page.locator('#manuals-open'), panel = page.locator('#manuals-dialog');
  // The control's contract: book icon, label, before Settings.
  assert.deepEqual(await page.locator('.site-nav > button').evaluateAll(nodes => nodes.map(node => node.id)), ['manuals-open', 'app-status-open']);
  assert.equal(await control.getAttribute('aria-label'), 'Manuals');
  assert.match(await control.innerHTML(), /lab-header-visual/);
  await control.focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('#manuals-dialog').matches(':popover-open'));
  assert.equal(await focused(page), 'close', 'the focus is on Close');
  assert.ok(await panel.evaluate(node => node.classList.contains('has-reader')));
  assert.deepEqual(await panel.locator('.manuals-list > li h3').allTextContents(), ['ip', 'ping']);
  // A button names the part of its page that it opens at: an option in code; without a part, "here".
  assert.deepEqual(await panel.locator('[data-read-page]').allTextContents(), ['Read ip(8) here', 'Read ping(8) at -c count']);
  assert.equal(await panel.locator('[data-read-page="ping.8"] code').textContent(), '-c count');
  assert.equal(await page.getByRole('button', {name: 'Read ping(8) at -c count', exact: true}).count(), 1, 'the accessible name has the part');
  // An entry's note, in the course's words, below the version.
  assert.equal(await panel.locator('li[data-tool="ping"] .manuals-note').textContent(), 'ping -c says how many requests it sends.');
  assert.equal(await panel.locator('li[data-tool="ip"] .manuals-note').count(), 0);
  assert.equal(await panel.locator('li[data-tool="ping"] a[target="_blank"]').getAttribute('href'), 'https://manpages.debian.org/bookworm/iputils-ping/ping.8.en.html', 'the official link stays');

  // ping(8), at its option -c.
  const read = panel.locator('[data-read-page="ping.8"]');
  await read.click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-view] .is-target'));
  assert.match(await title(page), /^ping\(8\)/);
  assert.equal(await page.evaluate(() => document.activeElement.id), 'c', 'the focus is on the option');
  assert.ok(await panel.locator('[data-manuals-home]').isHidden(), 'the list goes while a page is shown');
  // The page is whole and unchanged, and its notice ends it.
  const same = await page.evaluate(async () => {
    const body = document.querySelector('[data-manual-body]');
    const template = document.createElement('template');
    template.innerHTML = await (await fetch('manuals/pages/ping.8.html')).text();
    const all = [...body.querySelectorAll('*')];
    return {text: body.textContent === template.content.textContent, last: body.querySelector('#licence-notice').contains(all.at(-1)),
      notice: body.querySelector('#licence-notice').textContent.includes('BSD-3-Clause')};
  });
  assert.deepEqual(same, {text: true, last: true, notice: true});
  const sections = await panel.locator('.manual-contents-list a').allTextContents();
  assert.deepEqual([sections[0], sections[1], sections.at(-1)], ['NAME', 'SYNOPSIS', 'Licence and source']);
  // Find in this page marks each match, and the marks go again.
  await panel.locator('[data-manual-find] input').fill('deadline');
  await panel.locator('[data-manual-find] input').press('Enter');
  const found = await panel.locator('[data-manual-found]').textContent();
  assert.match(found, /^1 of \d+$/);
  assert.ok(await panel.locator('mark.manual-hit.is-current').isVisible());
  await panel.locator('[data-manual-find] input').fill('');
  await panel.locator('[data-manual-find] input').press('Enter');
  assert.equal(await panel.locator('mark.manual-hit').count(), 0);
  assert.equal(await page.evaluate(async () => document.querySelector('[data-manual-body]').innerHTML.includes('<mark')), false);

  // Back brings the list, with the focus where it was.
  await panel.locator('[data-manuals-back]').click();
  assert.ok(await panel.locator('[data-manuals-home]').isVisible());
  assert.equal(await page.evaluate(() => document.activeElement.dataset.readPage), 'ping.8');
  // The same page opens again.
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => /^ping\(8\)/.test(document.querySelector('#manuals-dialog .manual-title')?.innerText ?? ''));
  await panel.locator('[data-manuals-back]').click();

  // A link to another page of the set opens it here.
  await panel.locator('[data-read-page="ip.8"]').click();
  await page.waitForFunction(() => /^ip\(8\)/.test(document.querySelector('#manuals-dialog .manual-title')?.innerText ?? ''));
  const link = panel.locator('[data-manual-body] a[data-manual-page="ip-route.8"]').first();
  assert.equal(new URL(await link.getAttribute('href')).search, '?page=ip-route.8', 'it leads to the reader’s own page');
  await link.click();
  await page.waitForFunction(() => /^ip-route\(8\)/.test(document.querySelector('#manuals-dialog .manual-title')?.innerText ?? ''));

  // A search of every page leads to one option.
  await panel.locator('[data-manual-search] input').fill('via');
  await panel.locator('[data-manual-search] input').press('Enter');
  await panel.locator('.manual-results-list a').first().waitFor();
  const first = panel.locator('.manual-results-list a').first(), anchor = await first.getAttribute('data-manual-anchor');
  assert.match(await first.innerText(), /^ip-route\(8\).*\nvia /);
  await first.click();
  await page.waitForFunction(anchor => document.querySelector(`#manuals-dialog [data-manual-body] [id="${anchor}"]`)?.classList.contains('is-target'), anchor);
  assert.equal(await page.evaluate(() => document.activeElement.id), anchor);

  // Every page, in groups.
  await panel.locator('[data-manual-index]').click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText === 'All manual pages');
  assert.deepEqual(await panel.locator('.manual-group').allTextContents(), ['Commands', 'Documents', 'Source files']);
  // A page without its notice is not shown.
  await page.evaluate(() => globalThis.manuals.open('lost.1'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText === 'This page is not shown');
  assert.equal(await panel.locator('[data-manual-body]').count(), 0);

  // Escape closes and returns the focus to the control; a click outside closes.
  await page.keyboard.press('Escape');
  assert.equal(await isOpen(page), false);
  assert.equal(await focused(page), 'manuals-open');
  await control.click();
  assert.equal(await isOpen(page), true);
  await page.mouse.click(20, 500);
  assert.equal(await isOpen(page), false, 'a click outside closes the panel');

  // Lesson two: a reference with no shipped page works as before; a document and a source file open.
  await page.locator('#to-two').click();
  await control.click();
  assert.deepEqual(await panel.locator('.manuals-list > li h3').allTextContents(), ['nvidia-smi', 'The demo guide', 'count.c']);
  assert.equal(await panel.locator('li[data-tool="nvidia-smi"] [data-read-page]').count(), 0);
  // A section is named as it is, not in code.
  assert.equal(await panel.locator('[data-read-page="demo-guide"]').textContent(), 'Read The demo course guide, chapter 1 at Tasks');
  assert.equal(await panel.locator('[data-read-page="demo-guide"] code').count(), 0);
  assert.equal(await panel.locator('li[data-tool="nvidia-smi"] a').getAttribute('href'), 'https://docs.nvidia.com/deploy/nvidia-smi/index.html');
  await panel.locator('[data-read-page="demo-guide"]').click();
  await page.waitForFunction(() => /^The demo course guide/.test(document.querySelector('#manuals-dialog .manual-title')?.innerText ?? ''));
  assert.deepEqual(await panel.locator('.manual-contents-list a').allTextContents(), ['The demo course', 'Lessons', 'Tasks', 'Checks', 'Licence and source']);
  await panel.locator('[data-manuals-back]').click();
  await panel.locator('[data-read-page="src-count.c"]').click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText.startsWith('src/count.c'));
  assert.deepEqual(await panel.locator('.manual-contents-list a').allTextContents(), ['src/count.c', 'main', 'Licence and source']);
  assert.equal(await panel.locator('.source-code .line').count(), 11);
  assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('.source-code .line'), '::before').content), 'counter(line)', 'the numbers come from the style, not the text');
});

test('man NAME in a terminal opens the page, and the terminal says so', {skip, timeout: 60_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '#one');
  await ready(page);
  const input = page.locator('#term-input'), out = page.locator('#term-out');
  await input.fill('man 8 ip-route');
  await input.press('Enter');
  await shown(page);
  assert.match(await title(page), /^ip-route\(8\)/);
  assert.equal(await page.evaluate(() => document.activeElement.classList.contains('manual-title')), true, 'the focus is on the page');
  assert.match(await out.textContent(), /ip-route\(8\) is open in Manuals/);
  await page.keyboard.press('Escape');
  assert.equal(await focused(page), 'term-input', 'Escape returns to the terminal');
  await input.fill('man pong');
  await input.press('Enter');
  await page.waitForFunction(() => document.querySelector('#term-out').textContent.includes('pong'));
  assert.match(await out.textContent(), /No manual page for pong in this course\. Pages with a similar name: ping\(8\)\./);
  assert.equal(await isOpen(page), false);
  await input.fill('ls -l');
  await input.press('Enter');
  await page.waitForFunction(() => document.querySelector('#term-out').textContent.includes('(sent to the guest)'));
  // The panel's own Open in terminal sends the exact command, and man opens it.
  await page.locator('#manuals-open').click();
  await page.locator('[data-manuals-back]').click();
  await page.locator('[data-run-command="1"]').click();
  await page.waitForFunction(() => /^ping\(8\)/.test(document.querySelector('#manuals-dialog .manual-title')?.innerText ?? ''));
  assert.match(await out.textContent(), /\$ man ping\n/);
});

test('a course without a manual set is as before, and a set alone needs no references', {skip, timeout: 60_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '?set=0#one');
  await ready(page);
  await page.locator('#manuals-open').click();
  const panel = page.locator('#manuals-dialog');
  assert.equal(await panel.evaluate(node => node.className), 'code-runner-panel manuals-panel');
  assert.equal(await panel.locator('[data-read-page], [data-manual-search], .manuals-set').count(), 0);
  assert.deepEqual(await panel.locator('.manuals-list > li h3').allTextContents(), ['ip', 'ping']);
  assert.equal(await page.evaluate(() => globalThis.manuals.man('man ip')), null, 'man is left to the terminal');
  await page.goto(site.url + '?set=only#one');
  await ready(page);
  await page.locator('#manuals-open').click();
  assert.equal(await panel.locator('[data-manuals-intro], .manuals-list').count(), 0);
  assert.ok(await panel.locator('[data-manual-search]').isVisible());
  await panel.locator('[data-manual-index]').click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText === 'All manual pages');
  // A short reference of calls: a call opens its page, and its buttons go while the page is shown.
  await page.goto(site.url + '?calls#one');
  await ready(page);
  await page.locator('#manuals-open').click();
  await panel.locator('.manuals-call summary').click();
  assert.equal(await panel.locator('.manuals-call [data-read-page="ping.8"]').textContent(), 'Read ping(8) at -c count', 'a call names its part too');
  await panel.locator('.manuals-call [data-read-page="ping.8"]').click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #c.is-target'));
  assert.ok(await panel.locator('.manuals-which').isHidden());
  await panel.locator('[data-manuals-back]').click();
  assert.ok(await panel.locator('.manuals-which').isVisible());
  assert.equal(await page.evaluate(() => document.activeElement.dataset.readPage), 'ping.8');
});

for (const [width, height] of [[390, 844], [1200, 900]]) for (const scheme of ['light', 'dark']) {
  test(`at ${width} px, ${scheme}: the panel fits, does not scroll sideways, and its controls are 44 px`, {skip, timeout: 60_000}, async t => {
    const site = await serve(t), context = await open(t, {width, height, scheme}), page = await context.newPage();
    await page.goto(site.url + '#one');
    await ready(page);
    await page.locator('#manuals-open').click();
    await page.locator('[data-read-page="ip.8"]').click();
    await shown(page);
    await page.waitForTimeout(100);
    const fit = await page.evaluate(() => {
      const panel = document.querySelector('#manuals-dialog'), box = panel.getBoundingClientRect();
      const small = [...panel.querySelectorAll('button, input, .manual-contents summary, .manual-from a, .manual-contents-list a, .manual-pages a, .manual-results-list a, .manuals-own')]
        .filter(node => node.getClientRects().length && !node.closest('[hidden], details:not([open]) > :not(summary)'))
        .filter(node => node.getBoundingClientRect().height < 44).map(node => node.outerHTML.slice(0, 80));
      const head = panel.querySelector('.manuals-top').getBoundingClientRect(), name = panel.querySelector('.manual-title').getBoundingClientRect();
      return {titleInView: name.top >= head.bottom - 1 && name.bottom <= box.bottom, inside: box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight,
        sideways: panel.scrollWidth > panel.clientWidth + 1, page: document.documentElement.scrollWidth > innerWidth, small,
        theme: getComputedStyle(panel).backgroundColor};
    });
    assert.deepEqual({titleInView: fit.titleInView, inside: fit.inside, sideways: fit.sideways, page: fit.page, small: fit.small}, {titleInView: true, inside: true, sideways: false, page: false, small: []});
    await mkdir(evidence, {recursive: true});
    await page.screenshot({path: join(evidence, `manual-reader-${width}-${scheme}.png`)});
    await page.locator('#manuals-dialog .manual-contents summary').click();
    await page.screenshot({path: join(evidence, `manual-reader-${width}-${scheme}-sections.png`)});
    // A wide example scrolls inside its own box, which says so and can take the focus.
    await page.evaluate(() => globalThis.manuals.open('demo-guide'));
    await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText.startsWith('The demo'));
    await page.waitForTimeout(100);
    const wide = await page.locator('[data-manual-body] pre').evaluate(node => [node.getAttribute('role'), node.tabIndex, node.getAttribute('aria-label')]);
    if (width === 390) assert.deepEqual(wide, ['region', 0, 'Example, scrolls sideways']);
    assert.equal(await page.evaluate(() => document.querySelector('#manuals-dialog').scrollWidth > document.querySelector('#manuals-dialog').clientWidth + 1), false);
    // tbl's rules are drawn, and a licence text in the notice wraps as the copyright lines do.
    await page.evaluate(() => globalThis.manuals.open('rules.1'));
    await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] .notice-licence'));
    assert.deepEqual(await page.evaluate(() => {
      const body = document.querySelector('#manuals-dialog [data-manual-body]'), licence = body.querySelector('.notice-licence'), panel = document.querySelector('#manuals-dialog');
      return {wraps: getComputedStyle(licence).whiteSpace, sideways: licence.scrollWidth > licence.clientWidth + 1, panel: panel.scrollWidth > panel.clientWidth + 1,
        row: getComputedStyle(body.querySelector('tr.tr-rule td')).borderBottomWidth, column: getComputedStyle(body.querySelector('td.td-rule')).borderRightWidth,
        plain: getComputedStyle(body.querySelector('tr:not(.tr-rule) td:not(.td-rule)')).borderRightWidth};
    }), {wraps: 'pre-wrap', sideways: false, panel: false, row: '1px', column: '1px', plain: '0px'});
    await page.evaluate(() => globalThis.manuals.open('src-count.c'));
    await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText.startsWith('src/count.c'));
    await page.screenshot({path: join(evidence, `manual-reader-${width}-${scheme}-source.png`)});
  });
}

test('offline: pages read, and the whole set with keepAll, open from the course’s own copy; a saved copy has every page', {skip, timeout: 120_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '?keep#one');
  await ready(page);
  await page.evaluate(() => globalThis.copy.updated);
  await page.reload();
  await ready(page);
  await page.evaluate(() => globalThis.copy.updated);
  await page.locator('#manuals-open').click();
  await page.locator('[data-read-page="ip.8"]').click();
  await shown(page);
  // keepAll reads every page once; the course's worker keeps each that the list names.
  const all = () => page.evaluate(async () => {
    const name = (await caches.keys()).find(one => one.endsWith(':visited'));
    const names = name ? (await (await caches.open(name)).keys()).map(request => new URL(request.url).pathname) : [];
    return ['manuals/search.json', 'manuals/pages/demo-guide.html', 'manuals/pages/src-count.c.html', 'manuals/pages/ping.8.html'].every(path => names.some(one => one.endsWith(path)));
  });
  for (let turn = 0; turn < 100 && !await all(); turn++) await page.waitForTimeout(200);
  assert.ok(await all(), 'the worker kept the whole set');
  assert.equal(await page.evaluate(async () => (await caches.keys()).filter(name => name.includes('manual')).length), 0, 'no cache of its own');

  site.go('refuse');
  await page.goto(site.url + '?keep#two');
  await ready(page);
  await page.locator('#manuals-open').click();
  await page.locator('[data-read-page="demo-guide"]').click();
  await page.waitForFunction(() => /^The demo course guide/.test(document.querySelector('#manuals-dialog .manual-title')?.innerText ?? ''));
  await page.locator('[data-manual-search] input').fill('getchar');
  await page.locator('[data-manual-search] input').press('Enter');
  await page.locator('.manual-results-list a').first().waitFor();
  // A page that was never read, without keepAll and without a saved copy, says why it is not here.
  site.go('up');
  const fresh = await context.newPage();
  await context.clearCookies();
  await fresh.goto(site.url + '#one');
  await ready(fresh);
  await fresh.evaluate(async () => { localStorage.setItem('reader:runtime:saved', '{"version":"v1"}'); await globalThis.copy.save(); });
  site.go('refuse');
  // The reader's own page, never visited, from the saved copy.
  await fresh.goto(site.url + 'manuals/?page=ping.8#c');
  await fresh.waitForFunction(() => document.querySelector('[data-manual-body] #c.is-target'));
  assert.match(await fresh.title(), /^ping\(8\) · Manuals/);
  // The panel and every page, from the saved copy.
  await fresh.goto(site.url + '#two');
  await ready(fresh);
  await fresh.locator('#manuals-open').click();
  await fresh.locator('[data-read-page="src-count.c"]').click();
  await fresh.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText.startsWith('src/count.c'));
});

test('a page that this browser has not kept says why, without a connection', {skip, timeout: 60_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '#one');
  await ready(page);
  await page.evaluate(() => globalThis.copy.updated);
  await page.locator('#manuals-open').click();
  site.go('refuse');
  await page.evaluate(() => globalThis.manuals.open('demo-guide'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText === 'The page did not load');
  assert.match(await page.locator('#manuals-dialog [data-manual-view] p').textContent(), /save the course in Settings/);
});

test('a lesson keeps the pages its entries name, in the background: they open without a connection, and a page of another lesson does not', {skip, timeout: 90_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '#one');
  await ready(page);
  let now = [];
  const kept = () => page.evaluate(async () => {
    const name = (await caches.keys()).find(one => one.endsWith(':visited'));
    if (!name) return [];
    return (await (await caches.open(name)).keys()).map(request => new URL(request.url).pathname.replace(/^\/course\//, '')).filter(path => path.startsWith('manuals/')).sort();
  });
  // The first visit, with the panel never opened.
  const want = ['manuals/index.json', 'manuals/pages/ip.8.html', 'manuals/pages/ping.8.html'];
  for (let turn = 0; turn < 100 && want.some(path => !now.includes(path)); turn++) { await page.waitForTimeout(200); now = await kept(); }
  assert.deepEqual(await kept(), ['manuals/index.json', 'manuals/pages/ip.8.html', 'manuals/pages/ping.8.html'], 'only those pages, and no search.json');
  assert.equal(await isOpen(page), false, 'the panel stayed closed');

  // A later visit, which the worker controls: index.json is asked for once, by the reader.
  const asked = [];
  page.on('request', request => { if (new URL(request.url()).pathname.endsWith('/manuals/index.json')) asked.push(request.url()); });
  await page.reload();
  await ready(page);
  await page.waitForFunction(() => navigator.serviceWorker.controller);
  await page.evaluate(() => new Promise(resolve => requestIdleCallback(() => setTimeout(resolve, 1500), {timeout: 5000})));
  assert.equal(asked.length, 1, 'index.json once');

  site.go('refuse');
  await page.reload();
  await ready(page);
  await page.locator('#manuals-open').click();
  await page.locator('[data-read-page="ping.8"]').click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #c.is-target'));
  await page.evaluate(() => globalThis.manuals.open('demo-guide'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText === 'The page did not load');
  assert.match(await page.locator('#manuals-dialog [data-manual-view] p').textContent(), /open it once with a connection, or save the course in Settings/);
});

test('a page is refused when text follows its notice, its notice is hidden or has no size, or it has a style or a script; handlers and javascript: links are removed', {skip, timeout: 90_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '#one');
  await ready(page);
  const panel = page.locator('#manuals-dialog');
  for (const [id, why] of [['trailing.1', /no licence notice at its end/], ['hidden.1', /no licence notice at its end/], ['tiny.1', /no licence notice at its end/],
    ['styled.1', /a script, a style/], ['scripted.1', /a script, a style/], ['lost.1', /no licence notice at its end/]]) {
    await page.evaluate(id => globalThis.manuals.open(id), id);
    await page.waitForFunction(id => document.querySelector('#manuals-dialog [data-manual-view] p')?.textContent.startsWith(id.replace('.1', '(1)')), id);
    assert.equal(await title(page), 'This page is not shown', id);
    assert.match(await panel.locator('[data-manual-view] p').textContent(), why, id);
    assert.equal(await panel.locator('[data-manual-body]').count(), 0, `${id}: nothing of the page is in the course's page`);
    assert.equal(await page.evaluate(() => document.querySelectorAll('#manuals-dialog style, #manuals-dialog script').length), 0, `${id}: no style or script from the page`);
  }
  assert.equal(await page.evaluate(() => globalThis.fixtureScriptRan ?? false), false, 'the script did not run');

  await page.evaluate(() => globalThis.manuals.open('handlers.1'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #handlers'));
  assert.deepEqual(await page.evaluate(() => {
    const body = document.querySelector('#manuals-dialog [data-manual-body]');
    return [[...body.querySelectorAll('*')].flatMap(node => node.getAttributeNames()).filter(name => name.startsWith('on')), body.querySelector('#js-link').hasAttribute('href'), body.querySelector('#js-link').textContent];
  }), [[], false, 'A link']);
  await page.hover('#handlers');
  await page.click('#js-link');
  assert.equal(await page.evaluate(() => globalThis.fixtureHandlerRan ?? false), false, 'no handler ran');
});

test('a page’s images come from beside the page, and a lesson keeps them with the page for use offline', {skip, timeout: 90_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage(), asked = [];
  page.on('request', request => asked.push(new URL(request.url()).pathname));
  await page.goto(site.url + '#four');
  await ready(page);
  const kept = () => page.evaluate(async () => {
    const name = (await caches.keys()).find(one => one.endsWith(':visited'));
    return name ? (await (await caches.open(name)).keys()).map(request => new URL(request.url).pathname.replace(/^\/course\//, '')).filter(path => path.startsWith('manuals/')).sort() : [];
  });
  const want = ['manuals/index.json', 'manuals/pages/figures.html', 'manuals/source/demo-figures/figure-2x.svg', 'manuals/source/demo-figures/figure.svg'];
  let now = [];
  for (let turn = 0; turn < 100 && want.some(path => !now.includes(path)); turn++) { await page.waitForTimeout(200); now = await kept(); }
  assert.deepEqual(now, want, 'the page and both sizes of its figure, before the panel opened');

  site.go('refuse');
  await page.reload();
  await ready(page);
  await page.evaluate(() => globalThis.manuals.open('figures'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] img')?.complete);
  const image = await page.evaluate(() => { const img = document.querySelector('#manuals-dialog [data-manual-body] img'); return [new URL(img.currentSrc).pathname, img.naturalWidth > 0]; });
  assert.match(image[0], /^\/course\/manuals\/source\/demo-figures\/figure(-2x)?\.svg$/);
  assert.equal(image[1], true, 'the figure shows without a connection');
  assert.equal(asked.some(path => path.startsWith('/course/source/')), false, 'nothing was asked from beside the course page');
});

test('an anchor that is not a valid escape still shows its page; search results say they are excerpts; links without a page of the reader open the panel in a new tab', {skip, timeout: 90_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '?nopage#two');
  await ready(page);
  const panel = page.locator('#manuals-dialog');
  await page.evaluate(() => globalThis.manuals.open('demo-guide'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #to-done'));
  const done = panel.locator('#to-done');
  assert.equal(await done.getAttribute('data-manual-anchor'), '100%');
  await done.click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] [id="100%"]')?.classList.contains('is-target'));

  // Links lead to the course's page with the panel at the page, never to the bare fragment.
  const href = await panel.locator('[data-manual-body] a[data-manual-page="ping.8"]').getAttribute('href');
  assert.equal(new URL(href).pathname, '/course/');
  assert.equal(new URL(href).searchParams.get('manual'), 'ping.8');
  assert.equal(new URL(href).searchParams.get('manual-at'), 'c');
  assert.equal(new URL(href).hash, '#two', 'the lesson stays');
  const other = await context.newPage();
  await other.goto(href);
  await other.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #c.is-target'));
  assert.equal(await other.evaluate(() => document.querySelector('#manuals-dialog').matches(':popover-open')), true);
  await other.close();

  // Search results: excerpts, each with its page's licence.
  await page.locator('#manuals-dialog [data-manual-index]').click();
  await panel.locator('[data-manual-search] input').fill('via');
  await panel.locator('[data-manual-search] button[type=submit]').click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-results-list li'));
  assert.match(await panel.locator('.manual-results-note').textContent(), /excerpt of its page.*licence at its end/);
  const licence = panel.locator('.manual-results-list li').first().locator('a.manual-result-licence');
  assert.equal(await licence.getAttribute('data-manual-anchor'), 'licence-notice');
  await licence.click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #licence-notice.is-target'));
});

test('a course may put the licence lines in its own words but not leave them out', {skip, timeout: 60_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '?blank#one');
  await ready(page);
  await page.evaluate(() => globalThis.manuals.open('ip.8'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body]'));
  const panel = page.locator('#manuals-dialog');
  assert.match(await panel.locator('.manual-from').textContent(), /Its licence and source are at the end of the page\. Go to the licence/);
  assert.equal(await panel.locator('.manual-contents-list li').last().textContent(), 'Licence and source');
  await panel.locator('[data-manual-index]').click();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog .manual-title')?.innerText === 'All manual pages');
  assert.equal(await panel.locator('.manual-from a').textContent(), 'Notices and licences of these pages');
});

test('the focus: man in the terminal with the panel open, Escape back to the terminal; the list keeps the focus when the set loads; open() as a listener', {skip, timeout: 60_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  site.delay = {'manuals/index.json': 1500};
  await page.goto(site.url + '#one');
  await ready(page);
  await page.locator('#manuals-open').click();
  const run = page.locator('#manuals-dialog [data-run-command="0"]');
  await run.focus();
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-read-page="ip.8"]'), null, {timeout: 10_000});
  assert.equal(await page.evaluate(() => document.activeElement?.dataset.runCommand), '0', 'the focus stayed on the entry’s Run button');

  // The panel is open; the learner goes to the terminal by keyboard and types man.
  await page.focus('#term-input');
  assert.equal(await isOpen(page), true);
  await page.keyboard.type('man ping');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body]'));
  await page.keyboard.press('Escape');
  assert.equal(await isOpen(page), false);
  assert.equal(await focused(page), 'term-input');

  // A course that passes open straight to addEventListener.
  await page.evaluate(() => { const b = document.createElement('button'); b.id = 'mine'; b.textContent = 'Manuals'; document.querySelector('main').append(b); b.addEventListener('click', globalThis.manuals.open); });
  await page.click('#mine');
  assert.equal(await isOpen(page), true);
  assert.doesNotMatch(await page.locator('#manuals-dialog').innerText(), /No such page/);
});

test('a link in lesson text opens the panel at its page and anchor; with a key held it opens a new tab there; a page the set lacks is an ordinary link', {skip, timeout: 60_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  await page.goto(site.url + '#one');
  await ready(page);
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-read-page]'));
  await page.click('#lesson-link');
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #c.is-target'));
  assert.equal(await isOpen(page), true);
  assert.equal(new URL(page.url()).search, '', 'the plain click stayed on the lesson');
  await page.keyboard.press('Escape');
  assert.equal(await isOpen(page), false);
  assert.equal(await focused(page), 'lesson-link', 'Escape goes back to the link');

  const [tab] = await Promise.all([context.waitForEvent('page'), page.click('#lesson-link', {modifiers: ['ControlOrMeta']})]);
  await tab.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body] #c.is-target'));
  await tab.close();

  await page.click('#lesson-missing');
  await page.waitForFunction(() => location.hash === '#three');
  assert.equal(await isOpen(page), false);
});

// The kept files of the set, as the course copy's cache of visits has them.
const keptManuals = page => page.evaluate(async () => {
  const name = (await caches.keys()).find(one => one.endsWith(':visited'));
  if (!name) return [];
  return (await (await caches.open(name)).keys()).map(request => new URL(request.url).pathname.replace(/^\/course\//, '')).filter(path => path.startsWith('manuals/')).sort();
});

test('the lesson reads its pages only once the course copy has given the worker its list of files', {skip, timeout: 90_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  // The course copy's list waits until the test lets it go. Without the wait for it,
  // the reader reads the pages first, and the worker cannot keep them.
  await page.addInitScript(() => {
    let release;
    globalThis.listMay = () => release?.();
    globalThis.listHeld = false;
    globalThis.idleRan = false;
    const put = Cache.prototype.put;
    Cache.prototype.put = async function (request, ...rest) {
      if (String(request.url ?? request).endsWith('/__files__')) { globalThis.listHeld = true; await new Promise(resolve => { release = resolve; }); globalThis.listHeld = false; }
      return put.call(this, request, ...rest);
    };
    const idle = globalThis.requestIdleCallback;
    globalThis.requestIdleCallback = (work, options) => idle(deadline => { globalThis.idleRan = true; return work(deadline); }, options);
  });
  const early = [];
  let listed = false;
  site.onRequest = path => { if (/^manuals\/pages\//.test(path) && !listed) early.push(path); };
  await page.goto(site.url + '#one');
  await ready(page);
  // The list is held, the lesson's idle time has come, and the worker has the page:
  // a reader that does not wait reads the pages now.
  await page.waitForFunction(() => globalThis.listHeld && globalThis.idleRan && navigator.serviceWorker.controller, null, {timeout: 20_000});
  await page.waitForTimeout(1500);
  listed = true;
  await page.evaluate(() => globalThis.listMay());
  assert.deepEqual(early, [], 'no page was read before the list');
  const want = ['manuals/index.json', 'manuals/pages/ip.8.html', 'manuals/pages/ping.8.html'];
  let now = [];
  for (let turn = 0; turn < 100 && want.some(path => !now.includes(path)); turn++) { await page.waitForTimeout(200); now = await keptManuals(page); }
  assert.deepEqual(now, want, 'the pages are kept on the first visit');
});

test('a page that the worker did not keep is read again in the same visit', {skip, timeout: 90_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  // The first answer for ip(8) is not the file that the list names, so the worker does not keep it.
  site.once = {'manuals/pages/ip.8.html': Buffer.concat([site.files['manuals/pages/ip.8.html'], Buffer.from('\n')])};
  await page.goto(site.url + '#one');
  await ready(page);
  const want = ['manuals/index.json', 'manuals/pages/ip.8.html', 'manuals/pages/ping.8.html'];
  let now = [];
  for (let turn = 0; turn < 100 && want.some(path => !now.includes(path)); turn++) { await page.waitForTimeout(200); now = await keptManuals(page); }
  assert.equal(site.once['manuals/pages/ip.8.html'], undefined, 'the wrong answer was given');
  assert.deepEqual(now, want, 'ip(8) is kept on this visit');
});

test('when the worker claims the page while the reader loads index.json, the lesson still keeps index.json, and the panel works offline', {skip, timeout: 90_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  // The worker's script comes only once the reader has asked for index.json, and
  // index.json only once the worker has taken the page: the claim lands during the
  // fetch. index.json also waits for the course copy's own pass over what the page
  // has loaded (keepVisited), which would otherwise keep it by another way.
  let asked, taken;
  site.hold = {'sw.js': new Promise(resolve => { asked = resolve; }), 'manuals/index.json': new Promise(resolve => { taken = resolve; })};
  site.onRequest = path => { if (path === 'manuals/index.json') asked(); };
  await page.addInitScript(() => {
    const fetch = globalThis.fetch;
    globalThis.indexLoads = [];
    globalThis.fetch = (...args) => {
      const asked = fetch(...args);
      if (String(args[0]).endsWith('/manuals/index.json')) {
        const load = {before: Boolean(navigator.serviceWorker.controller)};
        globalThis.indexLoads.push(load);
        asked.then(() => { load.after = Boolean(navigator.serviceWorker.controller); }, () => {});
      }
      return asked;
    };
  });
  await page.goto(site.url + '#one');
  await ready(page);
  await page.waitForFunction(() => navigator.serviceWorker.controller, null, {timeout: 20_000});
  await page.evaluate(() => globalThis.copy.updated);
  taken();
  await page.waitForFunction(() => globalThis.indexLoads[0]?.after !== undefined, null, {timeout: 20_000});
  assert.deepEqual(await page.evaluate(() => globalThis.indexLoads[0]), {before: false, after: true}, 'the worker took the page during the reader\'s fetch');
  const kept = () => page.evaluate(async () => {
    const name = (await caches.keys()).find(one => one.endsWith(':visited'));
    return name ? (await (await caches.open(name)).keys()).map(request => new URL(request.url).pathname) : [];
  });
  let now = [];
  for (let turn = 0; turn < 150 && !['/manuals/index.json', '/manuals/pages/ping.8.html'].every(end => now.some(path => path.endsWith(end))); turn++) { await page.waitForTimeout(200); now = await kept(); }
  assert.ok(now.some(path => path.endsWith('/manuals/index.json')), 'index.json is kept');

  site.go('refuse');
  site.delay = {};
  await page.reload();
  await ready(page);
  await page.evaluate(() => globalThis.manuals.open('ping.8'));
  await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-manual-body]') || /did not load/.test(document.querySelector('#manuals-dialog')?.textContent ?? ''));
  assert.equal(await page.locator('#manuals-dialog [data-manual-body]').count(), 1, 'the page shows without a connection');
});

test('a lesson link with a target opens where it says, before and after the set has loaded', {skip, timeout: 60_000}, async t => {
  const site = await serve(t), context = await open(t), page = await context.newPage();
  site.delay = {'manuals/index.json': 2000};
  await page.goto(site.url + '#one');
  await ready(page);
  for (const when of ['before', 'after']) {
    if (when === 'after') await page.waitForFunction(() => document.querySelector('#manuals-dialog [data-read-page]'), null, {timeout: 10_000});
    const [tab] = await Promise.all([context.waitForEvent('page'), page.click('#lesson-blank')]);
    await tab.waitForLoadState();
    assert.equal(new URL(tab.url()).searchParams.get('manual'), 'ip.8', when);
    assert.equal(await isOpen(page), false, `${when}: the lesson's own page did not open the panel`);
    assert.equal(new URL(page.url()).search, '', `${when}: the lesson stayed where it was`);
    await tab.close();
  }
});
