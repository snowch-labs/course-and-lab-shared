// SPDX-License-Identifier: MIT
// Export work and Import work (work-file.mjs), in a browser on the runtime fixture.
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
const settings = async page => { await page.click('#app-status-open'); await page.waitForSelector('#app-status-dialog[open]'); };
const stored = (page, key) => page.evaluate(key => localStorage.getItem(key), key);
const note = page => page.textContent('#work-file-note');
const mount = page => page.evaluate(async () => {
  window.kept = true;
  const {mountWorkFile} = await import('./work-file.mjs');
  mountWorkFile({appId: 'runtime-test', name: 'Runtime test', isWork: (key, value) => key.startsWith('runtime-test:lesson:') && value !== 'again',
    count: keys => new Set(keys.map(key => key.replace(/:plain$/, ''))).size, workKept: () => window.kept,
    merge: (key, here, inFile) => inFile === 'throw' ? null.x : key.endsWith(':own') ? [...new Set([...here.split(' '), ...inFile.split(' ')])].join(' ') : null});
});
const start = async (t, options, storage = WORK) => {
  const page = await open(t, options, storage), url = await serve(t);
  await page.goto(url);
  await mount(page);
  await settings(page);
  return page;
};
const give = (page, data, name = 'work.json') => page.setInputFiles('#work-file-input', {name, mimeType: 'application/json',
  buffer: Buffer.from(typeof data === 'string' ? data : JSON.stringify(data))});
const file = (work, more = {}) => ({kind: 'course-work', schema: 1, course: 'runtime-test', name: 'Runtime test', exportedAt: '2026-12-24T00:00:00Z', work, ...more});
const saysNote = (page, words) => page.waitForFunction(words => document.querySelector('#work-file-note').textContent.includes(words), words);

test('Export writes this course\'s work and nothing else, and the same file brings it back', {skip, timeout: 60_000}, async t => {
  const page = await start(t);
  const [download] = await Promise.all([page.waitForEvent('download'), page.click('#work-file-export')]);
  assert.match(download.suggestedFilename(), /^runtime-test-work-\d{4}-\d\d-\d\d\.json$/);
  const text = await readFile(await download.path(), 'utf8'), data = JSON.parse(text);
  assert.deepEqual(Object.keys(data.work), Object.keys(WORK).filter(key => key.startsWith('runtime-test:lesson:')));
  assert.equal(await note(page), `Look in your downloads for the file ${download.suggestedFilename()}. It has your work in 3 lessons.`);
  await give(page, text);
  await saysNote(page, 'already here');
  // The learner clears the browser's data for the site.
  await page.evaluate(() => { localStorage.clear(); localStorage.setItem('test-seeded', '1'); });
  await Promise.all([page.waitForEvent('load'), give(page, text)]);
  for (const key of Object.keys(data.work)) assert.equal(await stored(page, key), WORK[key]);
  assert.equal(await stored(page, 'runtime-test:theme'), null, 'a setting is not work');
  await mount(page);
  assert.equal(await page.textContent('.work-file-notice'), 'The work in 3 lessons came in from the file.');
});

test('work that is here already is replaced only when the learner says so', {skip, timeout: 60_000}, async t => {
  const other = file({'runtime-test:lesson:1.1': '{"done":true}', 'runtime-test:lesson:1.2': '{"code":"from the file"}', 'runtime-test:lesson:2.1': '{"code":"new"}'});
  const page = await start(t);
  await give(page, other);
  await page.waitForSelector('#work-file-question:visible');
  assert.equal(await page.textContent('#work-file-question'),
    'Your work here and in the file is different in 1 lesson. Which do you want to keep? If you use the work in the file, your work here in that lesson is lost. The file also has work in 1 lesson that you have not started here. It comes in either way.');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'work-file-here', 'the answer that loses nothing here has the focus');
  await page.click('#work-file-cancel');
  assert.equal(await stored(page, 'runtime-test:lesson:2.1'), null, 'Cancel changes nothing');
  await give(page, other);
  await page.waitForSelector('#work-file-question:visible');
  await Promise.all([page.waitForEvent('load'), page.click('#work-file-here')]);
  assert.equal(await stored(page, 'runtime-test:lesson:1.2'), '{"code":"x"}');
  assert.equal(await stored(page, 'runtime-test:lesson:2.1'), '{"code":"new"}');
  await mount(page);
  await settings(page);
  await give(page, other);
  await page.waitForSelector('#work-file-question:visible');
  await Promise.all([page.waitForEvent('load'), page.click('#work-file-use')]);
  assert.equal(await stored(page, 'runtime-test:lesson:1.2'), '{"code":"from the file"}');
});

test('an entry that can hold both keeps both, without a question', {skip, timeout: 60_000}, async t => {
  const own = 'runtime-test:lesson:own', page = await start(t, {}, {...WORK, [own]: 'one two'});
  await give(page, file({[own]: 'two'}));
  await saysNote(page, 'already here');
  await Promise.all([page.waitForEvent('load'), give(page, file({[own]: 'two three'}))]);
  assert.equal(await stored(page, own), 'one two three');
  await mount(page); await settings(page);
  await give(page, file({[own]: 'throw'}));
  await saysNote(page, 'could not be imported');
  // Beside a question it comes in with either answer.
  await give(page, file({[own]: 'four', 'runtime-test:lesson:1.2': '{"code":"z"}'}));
  await page.waitForSelector('#work-file-here:visible');
  await Promise.all([page.waitForEvent('load'), page.click('#work-file-here')]);
  assert.deepEqual([await stored(page, own), await stored(page, 'runtime-test:lesson:1.2')], ['one two three four', WORK['runtime-test:lesson:1.2']]);
});

test('a file that is not this course\'s work changes nothing and says why', {skip, timeout: 60_000}, async t => {
  const page = await start(t);
  const before = await page.evaluate(() => JSON.stringify({...localStorage}));
  for (const [data, words] of [['no JSON', 'no exported work'], ['null', 'no exported work'], [{work: {}}, 'no exported work'], [file({}), 'no exported work'], [file(null), 'no exported work'],
    [file({'runtime-test:lesson:9': 'x'}, {schema: 2}), 'no exported work'],
    [file({'another-course:lesson:1': 'x', 'runtime-test:theme': 'light', 'runtime-test:lesson:7': {code: 1}}), 'no exported work'],
    [file({'runtime-test:lesson:9': 'x'}, {course: 'another', name: '<b>Other</b> course'}), 'from <b>Other</b> course, not from Runtime test']]) {
    await page.evaluate(() => { document.querySelector('#work-file-note').textContent = ''; });
    await give(page, data);
    await saysNote(page, words);
  }
  assert.equal(await page.evaluate(() => JSON.stringify({...localStorage})), before);
});

test('without room for all of the file nothing changes, and without work there is nothing to export', {skip, timeout: 60_000}, async t => {
  const page = await start(t);
  await page.evaluate(() => { const set = Storage.prototype.setItem; let left = 1;
    Storage.prototype.setItem = function (key, value) { if (this === localStorage && value.startsWith('big') && left-- <= 0) throw new DOMException('full', 'QuotaExceededError'); return set.call(this, key, value); }; });
  await give(page, file({'runtime-test:lesson:8': 'big 8', 'runtime-test:lesson:9': 'big 9'}));
  await saysNote(page, 'could not be imported');
  assert.equal(await stored(page, 'runtime-test:lesson:8'), null);
  const empty = await start(t, {}, {});
  await empty.click('#work-file-export');
  assert.equal(await note(empty), 'There is no work to export yet.');
});

test('an import without room gives back every earlier lesson, however large', {skip, timeout: 60_000}, async t => {
  const long = 'x'.repeat(4000), page = await start(t, {}, {'runtime-test:lesson:1': long, 'runtime-test:lesson:2': 'short'});
  // Fill the storage up to its real end, with room for a little more.
  await page.evaluate(() => { let size = 1_000_000, at = 0;
    while (size >= 1) { try { localStorage.setItem('fill' + at, 'f'.repeat(size)); at++; } catch { size = Math.floor(size / 2); } }
    localStorage.removeItem('fill' + (at - 1)); });
  await give(page, file({'runtime-test:lesson:1': 'little', 'runtime-test:lesson:2': 'y'.repeat(3500), 'runtime-test:lesson:3': 'z'.repeat(9000)}));
  await page.waitForSelector('#work-file-question:visible');
  await page.click('#work-file-use');
  await saysNote(page, 'could not be imported');
  assert.equal(await stored(page, 'runtime-test:lesson:1'), long);
  assert.equal(await stored(page, 'runtime-test:lesson:2'), 'short');
  assert.equal(await stored(page, 'runtime-test:lesson:3'), null);
});

test('work that another tab saves while the question is open stays', {skip, timeout: 60_000}, async t => {
  const page = await start(t), both = file({'runtime-test:lesson:1.2': 'file', 'runtime-test:lesson:2.1': 'file'});
  for (const [button, key] of [['here', 'runtime-test:lesson:2.1'], ['use', 'runtime-test:lesson:1.2']]) {
    await give(page, both);
    await page.waitForSelector('#work-file-question:visible');
    await page.evaluate(key => localStorage.setItem(key, 'the other tab'), key);
    await page.click('#work-file-' + button);
    await saysNote(page, 'has changed since the question');
    assert.equal(await stored(page, key), 'the other tab');
  }
});

test('typing that the browser could not save stops both buttons', {skip, timeout: 60_000}, async t => {
  const page = await start(t);
  await give(page, file({'runtime-test:lesson:1.2': 'file'}));
  await page.waitForSelector('#work-file-question:visible');
  await page.evaluate(() => { window.kept = false; });
  await page.click('#work-file-use');
  await saysNote(page, 'is not saved in this browser');
  assert.equal(await stored(page, 'runtime-test:lesson:1.2'), WORK['runtime-test:lesson:1.2']);
  for (const id of ['export', 'import']) {
    await page.evaluate(() => { document.querySelector('#work-file-note').textContent = ''; });
    await page.click('#work-file-' + id);
    await saysNote(page, 'Copy your code first');
  }
});

test('the row fits a small phone with large text, and works by keyboard', {skip, timeout: 60_000}, async t => {
  const page = await start(t, {viewport: {width: 320, height: 640}});
  await page.addStyleTag({content: 'html { font-size: 200%; }'});
  await give(page, file({'runtime-test:lesson:1.2': 'other'}));
  await page.waitForSelector('#work-file-question:visible');
  assert.equal(await page.evaluate(() => { const box = document.querySelector('#app-status-dialog'); return box.scrollWidth > box.clientWidth; }), false);
  for (const id of ['here', 'use', 'cancel']) assert.ok((await page.locator('#work-file-' + id).boundingBox()).height >= 44, id);
  await page.focus('#work-file-cancel');
  await page.keyboard.press('Enter');
  assert.equal(await page.isVisible('#work-file-export'), true);
  assert.equal(await page.evaluate(() => document.activeElement.id), 'work-file-import');
});
