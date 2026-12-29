// SPDX-License-Identifier: MIT
// The Settings part of a course of small pages that pins no runtime
// (course-offline.mjs), with its machine among the course's own files. The
// service worker, the browser's storage and the HTTP server are real.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {randomBytes} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {listCourseFiles} from '../src/course-files.mjs';

const require = createRequire(import.meta.url);
let playwright = null;
try { playwright = require('playwright'); } catch { /* Reported by the skip below. */ }
const src = fileURLToPath(new URL('../src', import.meta.url));
const types = {html: 'text/html; charset=utf-8', mjs: 'text/javascript', js: 'text/javascript', css: 'text/css', json: 'application/json', gz: 'application/gzip'};
const shell = Object.fromEntries(await Promise.all(['course-files.mjs', 'course-copy.mjs', 'course-worker.js', 'course-offline.mjs', 'course-offline.css'].map(async name =>
  ['shell/' + name, await readFile(join(src, name))])));
const MACHINE = 'machine/lab.bin.gz';
const machine = randomBytes(2_400_000);

async function course() {
  const page = (title, up) => `<!doctype html><html lang="en"><meta charset="utf-8"><title>${title}</title><link rel="stylesheet" href="${up}shell/course-offline.css">
<h1>${title}</h1><button id="app-status-open" type="button">Settings</button>
<dialog id="app-status-dialog"><h2>Settings</h2><button id="close" type="button">Close</button></dialog>
<script type="module" src="${up}app.mjs"></script></html>`;
  const text = {
    'index.html': page('Contents', './'),
    'lessons/1-1/index.html': page('Lesson 1', '../../'),
    'app.mjs': `import {mountCourseCopy} from './shell/course-copy.mjs';
import {mountCourseOffline} from './shell/course-offline.mjs';
if (location.search === '?no-storage') Object.defineProperty(window, 'caches', {value: undefined});
globalThis.stops = 0;
globalThis.copy = mountCourseCopy({appId: 'net', root: new URL('./', import.meta.url), pauseMs: 10, stallMs: 700});
globalThis.part = mountCourseOffline({copy, appId: 'net', stop: () => { globalThis.stops++; }});
document.querySelector('#app-status-open').onclick = () => document.querySelector('#app-status-dialog').showModal();
document.querySelector('#close').onclick = () => document.querySelector('#app-status-dialog').close();`,
  };
  const files = {...Object.fromEntries(Object.entries(text).map(([name, body]) => [name, Buffer.from(body)])), ...shell, [MACHINE]: machine};
  const list = await listCourseFiles(files, {runtime: false});
  return {list, files: {...files, 'course-files.json': Buffer.from(JSON.stringify(list)),
    'sw.js': Buffer.from("self.COURSE_ID = 'net';\nimportScripts('shell/course-worker.js');\n")}};
}

// trickle: path -> ms between each tenth of the file. stall: path -> ms of silence after the first tenth.
async function serve(t) {
  const site = {files: {}, mode: 'up', fail: new Map(), trickle: new Map(), stall: new Map()};
  const server = createServer(async (request, response) => {
    const url = new URL(request.url, 'http://localhost');
    if (site.mode === 'refuse') return request.socket.destroy();
    if (!url.pathname.startsWith('/course/')) return response.writeHead(404).end();
    let path = url.pathname.slice('/course/'.length);
    if (path === '' || path.endsWith('/')) path += 'index.html';
    if (site.fail.get(path) > 0) {
      site.fail.set(path, site.fail.get(path) - 1);
      return response.writeHead(503).end('busy');
    }
    const body = site.files[path];
    if (!body) return response.writeHead(404).end('Not found');
    response.writeHead(200, {'Content-Type': types[path.split('.').pop()], 'Content-Length': body.length});
    const gap = site.trickle.get(path), silence = site.stall.get(path);
    if (gap === undefined && silence === undefined) return response.end(body);
    const tenth = Math.ceil(body.length / 10);
    for (let at = 0; at < body.length && !response.destroyed; at += tenth) {
      response.write(body.subarray(at, at + tenth));
      await new Promise(resolve => setTimeout(resolve, at === 0 && silence !== undefined ? silence : gap ?? 0));
    }
    response.end();
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => { server.closeAllConnections(); server.close(); });
  site.url = `http://127.0.0.1:${server.address().port}/course/`;
  site.go = mode => { site.mode = mode; if (mode === 'refuse') server.closeAllConnections(); };
  return site;
}

const part = name => `#course-offline [data-part="${name}"]`;
const said = page => page.textContent(part('status'));
const shown = (page, name) => page.isVisible(part(name));
const open = async page => {
  await page.waitForFunction(() => globalThis.part);
  await page.click('#app-status-open');
  await page.waitForFunction(() => globalThis.part.state.saved !== null || globalThis.part.state.problem);
};
const finished = page => page.waitForFunction(() => !globalThis.part.state.busy && globalThis.part.state.message);

test('a course without a runtime lists its machine as its own file, and says so', async () => {
  const {list} = await course();
  assert.equal(list.runtime, null);
  assert.ok(list.files.some(file => file.path === MACHINE && file.bytes === machine.length));
  await assert.rejects(listCourseFiles({'index.html': Buffer.from('x'), 'runtime.json': Buffer.from('{}')}, {runtime: false}), /runtime\.json/);
  await assert.rejects(listCourseFiles({'index.html': Buffer.from('x')}), /does not pin/, 'a course with a runtime still needs its pin');
});

const start = async t => {
  let browser;
  try { browser = await playwright.chromium.launch({channel: 'chromium'}); }
  catch { browser = await playwright.chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  const context = await browser.newContext(), errors = [];
  context.on('page', page => page.on('pageerror', error => errors.push(String(error))));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  return context;
};
const skip = playwright ? false : 'the playwright package is not installed';

test('chromium: Save saves every lesson and the machine, a slow file finishes, and the course opens without a connection', {skip, timeout: 90_000}, async t => {
  const context = await start(t), site = await serve(t), {files, list} = await course();
  site.files = files;
  // The machine takes three seconds in all, more than four times the limit for silence.
  site.trickle.set(MACHINE, 300);
  const page = await context.newPage();
  await page.goto(site.url + 'lessons/1-1/');
  await open(page);
  assert.equal(await said(page), 'This course is not saved on this device.');
  assert.equal(await page.textContent(part('size')), `About ${(list.bytes / 1e6).toFixed(1)} MB to download.`);
  assert.equal(await shown(page, 'remove'), false, 'nothing to remove yet');
  await page.click(part('save'));
  await page.waitForSelector(part('bar') + ':not([hidden])');
  assert.equal(await page.evaluate(() => document.activeElement.dataset.part), 'status', 'the focus leaves the button that went');
  // The bar moves while the one large file arrives.
  await page.waitForFunction(selector => document.querySelector(selector).value > 0 &&
    document.querySelector(selector).value < document.querySelector(selector).max, part('bar'));
  assert.match(await said(page), /^Saving the lessons and their machine: [\d.]+ MB of 2\.\d MB\./);
  await finished(page);
  assert.equal(await said(page), 'Every lesson and its machine are saved on this device, and every file was checked.');
  await page.waitForFunction(([one, two]) => document.querySelector(one).textContent === document.querySelector(two).textContent,
    [part('announcement'), part('status')]);
  assert.equal(await shown(page, 'save'), false);
  assert.equal(await shown(page, 'remove'), true);
  assert.equal(await page.getAttribute('#app-status-open', 'data-offline-state'), 'saved');
  // Opened again, it says what is here.
  await page.click('#close');
  await open(page);
  assert.equal(await said(page), 'Every lesson and its machine are saved on this device. You can use this course without a connection.');
  site.go('refuse');
  const other = await context.newPage();
  await other.goto(site.url);
  assert.equal(await other.textContent('h1'), 'Contents');
  const bytes = await other.evaluate(async path => (await (await fetch(path)).arrayBuffer()).byteLength, MACHINE);
  assert.equal(bytes, machine.length, 'the machine comes from the saved copy');
  assert.equal(await other.getAttribute('#app-status-open', 'data-offline-state'), 'saved', 'the header knows without the network');
});

test('chromium: a failed save keeps what is here, says so, and a second Save finishes it', {skip, timeout: 90_000}, async t => {
  const context = await start(t), site = await serve(t), {files} = await course();
  site.files = files;
  // The machine stops after its first tenth, every time: no download ends.
  site.stall.set(MACHINE, 5000);
  const page = await context.newPage();
  await page.goto(site.url);
  await open(page);
  const before = await page.evaluate(() => copy.missingBytes());
  await page.click(part('save'));
  await finished(page);
  assert.match(await said(page), /^Some files could not be saved, so this course does not work without a connection yet\. The files already saved stay here\./);
  assert.equal(await page.evaluate(() => part.state.saved), 'partial');
  assert.equal(await page.evaluate(() => copy.missingBytes()), machine.length, 'only the machine is still missing');
  assert.ok(machine.length < before);
  assert.equal(await page.textContent(part('save')), 'Save again to finish');
  assert.equal(await page.textContent(part('size')), `About ${(machine.length / 1e6).toFixed(1)} MB to download.`);
  assert.equal(await page.getAttribute('#app-status-open', 'data-offline-state'), 'none');
  // Closed and opened again, the part says the copy is not complete.
  await page.click('#close');
  await open(page);
  assert.equal(await said(page), 'The saved copy of this course is not complete. Save again to finish it. The files already here stay.');
  site.stall.clear();
  await page.click(part('save'));
  await finished(page);
  assert.equal(await page.evaluate(() => part.state.saved), 'complete');
});

test('chromium: Remove asks first, stops the machine, and leaves the learner’s work', {skip, timeout: 90_000}, async t => {
  const context = await start(t), site = await serve(t), {files} = await course();
  site.files = files;
  const page = await context.newPage();
  await page.goto(site.url);
  await open(page);
  await page.click(part('save'));
  await finished(page);
  await page.evaluate(() => localStorage.setItem('net:work', 'mine'));
  await page.click(part('remove'));
  assert.equal(await page.evaluate(() => document.activeElement.dataset.part), 'confirm');
  assert.equal(await shown(page, 'remove'), false);
  await page.click(part('cancel'));
  assert.equal(await page.evaluate(() => document.activeElement.dataset.part), 'remove', 'Keep the course goes back to Remove');
  assert.equal(await page.evaluate(() => stops), 0);
  await page.click(part('remove'));
  await page.click(part('confirm'));
  await finished(page);
  assert.equal(await said(page), 'The saved course was removed.');
  assert.equal(await page.evaluate(() => stops), 1);
  assert.deepEqual(await page.evaluate(async () => (await caches.keys()).filter(name => name.startsWith('net:'))), []);
  assert.equal(await page.evaluate(() => localStorage.getItem('net:work')), 'mine');
  assert.equal(await page.evaluate(() => part.state.saved), 'none');
  assert.equal(await shown(page, 'save'), true);
  assert.equal(await page.getAttribute('#app-status-open', 'data-offline-state'), 'none');
});

test('chromium: without a connection, or without storage, the part says why it cannot save', {skip, timeout: 60_000}, async t => {
  const context = await start(t), site = await serve(t), {files} = await course();
  site.files = files;
  const page = await context.newPage();
  await page.goto(site.url);
  await page.waitForFunction(() => globalThis.copy && navigator.serviceWorker.controller !== undefined);
  await page.evaluate(() => copy.updated);
  site.go('refuse');
  await context.setOffline(true);
  await open(page);
  assert.equal(await said(page), 'There is no connection, so the course cannot be saved now.');
  assert.equal(await shown(page, 'save'), false);
  assert.equal(await shown(page, 'retry'), true);
  await context.setOffline(false);
  site.go('up');
  await page.click(part('retry'));
  await page.waitForFunction(() => globalThis.part.state.saved === 'none');
  assert.equal(await shown(page, 'save'), true);
  const bare = await context.newPage();
  await bare.goto(site.url + '?no-storage');
  await open(bare);
  assert.equal(await said(bare), 'This browser cannot save the course for use without a connection.');
  assert.equal(await shown(bare, 'save'), false);
  assert.equal(await shown(bare, 'retry'), false);
});
