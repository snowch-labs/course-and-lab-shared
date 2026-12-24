// SPDX-License-Identifier: MIT
// The end of a chapter (chapter-end.mjs), in a browser.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const require = createRequire(import.meta.url);
let chromium;
try { ({chromium} = require('playwright')); } catch { /* Reported by the skip below. */ }
const skip = chromium ? false : 'the playwright package is not installed';
const source = fileURLToPath(new URL('../src/', import.meta.url));
const KEY = 'demo:star', REPO = 'https://github.com/example-org/demo';
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>End</title>
<link rel="stylesheet" href="/course-parts.css"><main><p id="after">You have finished the chapter.</p><nav class="pager"><a href="/">Next</a></nav></main>
<script type="module">
import {mountChapterEnd} from '/chapter-end.mjs';
const query = new URL(location).searchParams, state = {done: query.has('done')};
const end = mountChapterEnd({appId: 'demo', repository: '${REPO}', chapter: 'Chapter ' + (query.get('n') || '1') + ': Start & go', after: document.querySelector('#after'), finished: () => state.done});
window.finish = () => { state.done = true; end.show(); };
</script></html>`;

async function open(t, options = {}, before) {
  const server = createServer(async (request, response) => {
    const {pathname} = new URL(request.url, 'http://localhost');
    try {
      const body = pathname === '/' ? html : await readFile(join(source, pathname.slice(1)));
      response.writeHead(200, {'Content-Type': pathname.endsWith('.mjs') ? 'text/javascript' : pathname.endsWith('.css') ? 'text/css' : 'text/html'}).end(body);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());
  let browser;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  const context = await browser.newContext({viewport: {width: 390, height: 844}, ...options});
  // No test reaches GitHub.
  const asked = [];
  await context.route('https://github.com/**', route => { asked.push(route.request().url()); return route.fulfill({contentType: 'text/html', body: 'GitHub'}); });
  if (before) await context.addInitScript(before);
  const page = await context.newPage(), errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  const go = async query => { await page.goto(`http://127.0.0.1:${server.address().port}/?${query}`); await page.waitForSelector('.chapter-end', {state: 'attached'}); };
  return {page, context, asked, go, box: () => page.isVisible('.chapter-star'), kept: () => page.evaluate(key => JSON.parse(localStorage.getItem(key)), KEY)};
}

test('The line stands there from the start, and its form names the chapter', {skip}, async t => {
  const {page, go, box, asked} = await open(t);
  await go('n=3');
  assert.equal(await box(), false, 'no question about a star before the chapter is done');
  const line = page.locator('.chapter-end > p');
  assert.equal(await line.textContent(), 'Was something in this chapter unclear? Tell us on GitHub (opens in a new tab)');
  const address = new URL(await line.locator('a').getAttribute('href'));
  assert.equal(address.origin + address.pathname, REPO + '/issues/new');
  assert.deepEqual(Object.fromEntries(address.searchParams), {template: 'unclear.yml', title: 'Unclear: Chapter 3: Start & go', chapter: 'Chapter 3: Start & go'});
  assert.deepEqual(asked, [], 'the page itself asks GitHub for nothing');
});

test('The box comes when the chapter is done, below what was there, and "No, thanks" is for good', {skip}, async t => {
  const {page, go, box, kept} = await open(t);
  await go('');
  const place = () => page.evaluate(() => [scrollY, document.querySelector('#after').getBoundingClientRect().top, document.activeElement.tagName]);
  const before = await place();
  await page.evaluate(() => finish());
  assert.equal(await box(), true);
  assert.deepEqual(await place(), before, 'nothing above moves, and the focus stays');
  await page.focus('.chapter-star button');
  await page.keyboard.press('Enter');
  assert.equal(await box(), false);
  assert.equal(await page.evaluate(() => document.activeElement.textContent.startsWith('Tell us')), true);
  assert.equal((await kept()).answered, true);
  for (const query of ['done', 'done&n=2', 'done&n=3']) { await go(query); assert.equal(await box(), false, query); }
});

test('Open GitHub opens the course\'s page in a new tab, and the box does not come back', {skip}, async t => {
  const {page, context, go, box} = await open(t);
  await go('done');
  const [tab] = await Promise.all([context.waitForEvent('page'), page.click('.chapter-star .button')]);
  await tab.waitForLoadState();
  assert.equal(tab.url(), REPO);
  assert.equal(await tab.evaluate(() => opener), null);
  await page.waitForSelector('.chapter-star', {state: 'hidden'});
  await go('done&n=2');
  assert.equal(await box(), false);
});

test('Without an answer the box shows at the end of two chapters, and then no more', {skip}, async t => {
  const {go, box} = await open(t);
  for (const [query, shown] of [['done', true], ['done', true], ['done&n=2', true], ['done&n=3', false], ['done', true]]) {
    await go(query);
    assert.equal(await box(), shown, query);
  }
});

test('An answer in one tab closes the box in the other', {skip}, async t => {
  const {page, context, go, box} = await open(t);
  await go('done');
  const other = await context.newPage();
  await other.goto(page.url());
  await page.focus('.chapter-star button');
  await other.click('.chapter-star button');
  await page.waitForSelector('.chapter-star', {state: 'hidden'});
  assert.equal(await box(), false);
  assert.equal(await page.evaluate(() => document.activeElement.textContent.startsWith('Tell us')), true, 'the learner keeps the place');
});

test('The box stays away without a connection, and where the browser keeps nothing', {skip}, async t => {
  const none = await open(t, {}, () => { Storage.prototype.setItem = () => { throw new Error('full'); }; });
  await none.go('done');
  assert.equal(await none.box(), false);
  const silent = await open(t, {}, () => { Storage.prototype.setItem = () => {}; });
  await silent.go('done');
  assert.equal(await silent.box(), false);
  const offline = await open(t, {}, () => Object.defineProperty(Navigator.prototype, 'onLine', {get: () => false}));
  await offline.go('done');
  assert.equal(await offline.box(), false);
  assert.equal(await offline.page.isVisible('.chapter-end > p'), true);
  assert.equal(await offline.kept(), null, 'a box that nobody saw does not count');
});

test('It fits a narrow phone with large text, and paper leaves it out', {skip}, async t => {
  const {page, go} = await open(t, {viewport: {width: 320, height: 700}});
  await go('done');
  await page.evaluate(() => { document.documentElement.style.fontSize = '200%'; });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 320);
  for (const part of await page.locator('.chapter-end a, .chapter-end button').all()) assert.ok((await part.boundingBox()).height >= 44);
  await page.emulateMedia({media: 'print'});
  assert.equal(await page.isVisible('.chapter-end'), false);
});
