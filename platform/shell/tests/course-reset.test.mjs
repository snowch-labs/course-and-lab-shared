// SPDX-License-Identifier: MIT
// Start the course again (course-reset.mjs), in a browser on the runtime fixture.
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
const shell = fileURLToPath(new URL('..', import.meta.url));
const fixture = join(shell, 'tests/fixtures/runtime');
const types = {html: 'text/html', mjs: 'text/javascript', css: 'text/css', json: 'application/json'};

async function serve(t) {
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const send = (body, file) => response.writeHead(200, {'Content-Type': types[file.split('.').at(-1)] ?? 'text/plain'}).end(body);
    try {
      if (path.includes('..')) throw Error();
      if (path.startsWith('/runtime-demo/')) return send(await readFile(join(fixture, path)), path);
      const name = path.slice('/course/'.length) || 'index.html';
      if (name === 'index.html') return send(await readFile(join(fixture, name)), name);
      if (name === 'runtime.json') return send((await readFile(join(fixture, name), 'utf8')).replace('__ORIGIN__', `http://127.0.0.1:${server.address().port}`), name);
      try { return send(await readFile(join(fixture, name)), name); }
      catch { return send(await readFile(join(shell, 'src', name)), name); }
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());
  return `http://127.0.0.1:${server.address().port}/course/`;
}
async function open(t, options = {}, storage = {}) {
  let browser;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  const context = await browser.newContext({viewport: {width: 390, height: 844}, ...options});
  // Written once, so that a reload shows what the page itself stored.
  await context.addInitScript(values => {
    if (localStorage.getItem('test-seeded')) return;
    for (const [key, value] of Object.entries({...values, 'test-seeded': '1'})) localStorage.setItem(key, value);
  }, storage);
  const page = await context.newPage(), errors = [];
  page.warnings = [];
  page.on('console', message => { if (message.type() === 'warning') page.warnings.push(message.text()); });
  page.on('pageerror', error => errors.push(String(error)));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  return page;
}
const WORK = {'runtime-test:lesson:1.1': '{"done":true}', 'runtime-test:lesson:1.2': '{"code":"x"}', 'runtime-test:lesson:1.3:plain': '{"code":"y"}',
  'runtime-test:theme': 'dark', 'another-course:lesson:1': '{"done":true}'};
const kept = page => page.evaluate(names => Object.fromEntries(names.map(name => [name, localStorage.getItem(name)])), Object.keys(WORK));
const settings = async page => { await page.click('#app-status-open'); await page.waitForSelector('#app-status-dialog[open]'); };
const visible = (page, id) => page.isVisible('#course-reset-' + id);
const clear = async page => {
  await settings(page);
  await page.click('#course-reset-start');
  await Promise.all([page.waitForEvent('load'), page.click('#course-reset-confirm')]);
};

test('Start the course again asks first, says how much, and clears only this course\'s work', {skip}, async t => {
  const page = await open(t, {}, WORK);
  await page.goto(await serve(t));
  await settings(page);
  assert.equal(await page.textContent('#course-reset-start'), 'Start the course again');
  await page.click('#course-reset-start');
  assert.equal(await page.textContent('#course-reset-question'), 'Start Demo Course again? This clears your code, your answers and the done marks in 3 lessons. ' +
    'Your settings, the saved files and other courses stay.');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'course-reset-cancel', 'Enter twice changes nothing');
  assert.equal(await visible(page, 'start'), false, 'one question at a time');
  await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'course-reset-start');
  assert.deepEqual(await kept(page), WORK);
  await page.click('#course-reset-start');
  await Promise.all([page.waitForEvent('load'), page.click('#course-reset-confirm')]);
  assert.deepEqual(await kept(page), {...WORK, 'runtime-test:lesson:1.1': 'again', 'runtime-test:lesson:1.2': 'again', 'runtime-test:lesson:1.3:plain': null});
  assert.equal(await page.textContent('main .course-reset-notice p'), 'Your work in Demo Course is cleared.');
  assert.equal(await page.evaluate(() => document.activeElement.closest('.course-reset-notice') !== null), true);
});

test('Undo brings all of it back, where the learner lands and later in Settings', {skip}, async t => {
  const page = await open(t, {}, WORK);
  await page.goto(await serve(t));
  await clear(page);
  await Promise.all([page.waitForEvent('load'), page.click('.course-reset-notice button')]);
  assert.deepEqual(await kept(page), WORK);
  assert.equal(await page.locator('.course-reset-notice').count(), 0);
  await clear(page);
  await page.reload();
  assert.equal(await page.locator('.course-reset-notice').count(), 0, 'the line shows once');
  await settings(page);
  assert.equal(await page.textContent('#course-reset-start'), 'Bring my work back');
  await Promise.all([page.waitForEvent('load'), page.click('#course-reset-start')]);
  assert.deepEqual(await kept(page), WORK);
  await settings(page);
  assert.equal(await page.textContent('#course-reset-start'), 'Start the course again');
});

test('Undo ends when the learner works again, and never writes over new work', {skip}, async t => {
  const page = await open(t, {}, WORK);
  await page.goto(await serve(t));
  await clear(page);
  // The line with Undo is still on the page when the new work comes.
  await page.evaluate(() => localStorage.setItem('runtime-test:lesson:1.2', '{"code":"new"}'));
  await page.click('.course-reset-notice button');
  await page.waitForFunction(() => !document.querySelector('.course-reset-notice'));
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:lesson:1.2')), '{"code":"new"}');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:lesson:1.1')), 'again');
  await settings(page);
  assert.equal(await page.textContent('#course-reset-start'), 'Start the course again');
  assert.equal(await page.evaluate(() => sessionStorage.getItem('runtime-test:cleared-work')), null);
});

test('with no work there is nothing to press, and one lesson is one lesson', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  await settings(page);
  assert.equal(await page.isVisible('#course-reset'), false);
  await page.click('#app-status-close');
  await page.evaluate(() => localStorage.setItem('runtime-test:lesson:1.1', '{"done":true}'));
  await settings(page);
  await page.click('#course-reset-start');
  assert.match(await page.textContent('#course-reset-question'), /done marks in 1 lesson\. /);
});

test('without room for the copy it says that there is no Undo, and asks once more', {skip}, async t => {
  const page = await open(t, {}, WORK);
  await page.goto(await serve(t));
  await page.evaluate(() => { const set = Storage.prototype.setItem;
    Storage.prototype.setItem = function (key, value) { if (this === sessionStorage) throw new DOMException('full', 'QuotaExceededError'); return set.call(this, key, value); }; });
  await settings(page);
  await page.click('#course-reset-start');
  await page.click('#course-reset-confirm');
  assert.match(await page.textContent('#course-reset-question'), /you cannot undo this/);
  assert.deepEqual(await kept(page), WORK);
  await Promise.all([page.waitForEvent('load'), page.click('#course-reset-confirm')]);
  assert.equal((await kept(page))['runtime-test:lesson:1.1'], 'again');
  assert.equal(await page.locator('.course-reset-notice').count(), 0);
});

test('when the browser refuses, nothing is lost and the panel says so', {skip}, async t => {
  const page = await open(t, {}, WORK);
  await page.goto(await serve(t));
  await page.evaluate(() => { const set = Storage.prototype.setItem;
    Storage.prototype.setItem = function (key, value) { if (value === 'again') throw new DOMException('full', 'QuotaExceededError'); return set.call(this, key, value); }; });
  await settings(page);
  await page.click('#course-reset-start');
  await page.click('#course-reset-confirm');
  assert.equal(await page.textContent('#course-reset-note'), 'Your work could not be cleared. Nothing changed.');
  assert.deepEqual(await kept(page), WORK);
});

for (const colorScheme of ['light', 'dark']) test(`the buttons can be tapped and nothing is cut off at 320 px, ${colorScheme}`, {skip}, async t => {
  const page = await open(t, {viewport: {width: 320, height: 640}, colorScheme}, WORK);
  await page.goto(await serve(t));
  await settings(page);
  await page.click('#course-reset-start');
  assert.deepEqual(await page.evaluate(() => { const box = document.querySelector('#app-status-dialog');
    return [box.scrollWidth <= box.clientWidth, ...['confirm', 'cancel'].map(id => document.querySelector('#course-reset-' + id).getBoundingClientRect().height >= 44)]; }), [true, true, true]);
  await Promise.all([page.waitForEvent('load'), page.click('#course-reset-confirm')]);
  assert.equal(await page.evaluate(() => document.querySelector('.course-reset-notice').getBoundingClientRect().right <= innerWidth), true);
});

test('an Undo that fails brings back all or nothing, and can be tried again', {skip}, async t => {
  const page = await open(t, {}, WORK);
  await page.goto(await serve(t));
  await clear(page);
  await page.waitForSelector('.course-reset-notice');
  const cleared = await kept(page);
  await page.evaluate(() => {
    const set = Storage.prototype.setItem;
    let writes = 0;
    window.mend = () => { Storage.prototype.setItem = set; };
    Storage.prototype.setItem = function(key, value) {
      if (this === localStorage && ++writes === 3) throw new DOMException('full', 'QuotaExceededError');
      return set.call(this, key, value);
    };
  });
  await page.click('.course-reset-notice button');
  assert.match(await page.textContent('.course-reset-notice p'), /could not be brought back/);
  assert.deepEqual(await kept(page), cleared, 'no part of it');
  // Opening Settings keeps the copy.
  await settings(page);
  assert.equal(await page.textContent('#course-reset-start'), 'Bring my work back');
  await page.evaluate(() => window.mend());
  await Promise.all([page.waitForNavigation(), page.click('#course-reset-start')]);
  assert.deepEqual(await kept(page), WORK);
});
