// SPDX-License-Identifier: MIT
// The shell's runtime hook against the real runtime-linux v0.2.0-rc.1 frame,
// worker and machine, in headless Chrome. Too large for CI (the version
// folder is 303 MB), so it runs only when RUNTIME_LINUX_ROOT names the
// release's extracted offline archive: the folder that holds SHA256SUMS and
// runtime-linux/v0.2.0-rc.1/. The test checks every file of the version
// folder against that SHA256SUMS, and SHA256SUMS against the release's
// published digest, before it starts.
//
//   RUNTIME_LINUX_ROOT=/path/runtime-linux-v0.2.0-rc.1 npm run test:real
//
// Set RUNTIME_REAL_REPORT to a file name to keep the timings as JSON.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFile, stat, writeFile} from 'node:fs/promises';
import {join, normalize, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

const require = createRequire(import.meta.url);
let chromium;
try { ({chromium} = require('playwright')); } catch { /* Reported by the skip below. */ }
const root = process.env.RUNTIME_LINUX_ROOT;
const skip = !root ? 'RUNTIME_LINUX_ROOT is not set' : !chromium ? 'the playwright package is not installed' : false;

const TAG = 'runtime-linux-v0.2.0-rc.1';
const VERSION = 'v0.2.0-rc.1';
// The SHA256SUMS asset of the runtime-linux-v0.2.0-rc.1 release. The offline
// archive carries the same file at its top.
const SUMS_SHA256 = '12873290dd0247b23503826975e2b0ff72e34b5f19874ea53a013d7d9fcd3f60';
const shell = fileURLToPath(new URL('..', import.meta.url));
const fixture = join(shell, 'tests/fixtures/runtime-real');
const types = {html: 'text/html; charset=utf-8', mjs: 'text/javascript', js: 'text/javascript', css: 'text/css',
  json: 'application/json', wasm: 'application/wasm', txt: 'text/plain; charset=utf-8'};
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');

async function checkRelease() {
  const sums = await readFile(join(root, 'SHA256SUMS'));
  assert.equal(sha256(sums), SUMS_SHA256, 'SHA256SUMS is the release asset');
  const rows = sums.toString().trim().split('\n').map(line => line.split(/\s+/))
    .filter(([, name]) => name.startsWith(`runtime-linux/${VERSION}/`));
  assert.ok(rows.length > 1000);
  for (const [digest, name] of rows) assert.equal(sha256(await readFile(join(root, name))), digest, name);
  return rows.length;
}

// /course/ serves the fixture page with the shell's modules beside it.
// /runtime-linux/ serves the release's version folder and a status.json.
// state.runtimeOnline false refuses every runtime request, as an unreachable
// host; state.missing answers 404 for the paths it holds.
async function serve(t) {
  const versionRoot = join(root, 'runtime-linux', VERSION);
  const state = {runtimeOnline: true, missing: new Set(), status: {state: 'hosted'}, refused: 0, runtimeBytes: 0,
    runtimeRequests: 0};
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const send = (body, file, cache = 'no-cache') => response.writeHead(200, {
      'Content-Type': types[file.split('.').at(-1)] ?? 'application/octet-stream', 'Cache-Control': cache,
      'Content-Length': body.length}).end(body);
    try {
      if (path.startsWith('/runtime-linux/')) {
        state.runtimeRequests++;
        if (!state.runtimeOnline) { state.refused++; return request.socket.destroy(); }
        if (state.missing.has(path)) return response.writeHead(404).end();
        if (path === '/runtime-linux/status.json') {
          return send(JSON.stringify({runtime: 'runtime-linux', versions: {[VERSION]: state.status}}), path, 'no-store');
        }
        const name = path.slice(`/runtime-linux/${VERSION}/`.length);
        if (!path.startsWith(`/runtime-linux/${VERSION}/`)) throw Error();
        const file = normalize(join(versionRoot, name || 'index.html'));
        if (!file.startsWith(versionRoot + sep) || !(await stat(file)).isFile()) throw Error();
        const body = await readFile(file);
        state.runtimeBytes += body.length;
        // As GitHub Pages serves them.
        return send(body, file, 'max-age=600');
      }
      if (!path.startsWith('/course/') || path.includes('..')) throw Error();
      const name = path.slice('/course/'.length) || 'index.html';
      if (name === 'runtime.json') {
        const origin = `http://127.0.0.1:${server.address().port}`;
        return send(JSON.stringify({runtimes: [{repository: 'snowch-labs/runtime-linux', tag: TAG,
          runtime_url: `${origin}/runtime-linux/${VERSION}/`}]}), name);
      }
      try { return send(await readFile(join(fixture, name)), name); }
      catch { return send(await readFile(join(shell, 'src', name)), name); }
    } catch { if (!response.headersSent) response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());
  return {url: `http://127.0.0.1:${server.address().port}/course/`, state};
}

async function launch(t) {
  let browser;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  return browser;
}
async function newPage(browser) {
  const context = await browser.newContext();
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  return {context, page, errors};
}
const calls = page => page.evaluate(() => ({...realTest.calls}));
const frames = page => page.locator('iframe.lab-runtime-frame').count();
async function closeIntro(page) {
  const intro = page.locator('#code-runner-intro-dialog[open]');
  if (await intro.count()) await intro.getByRole('button', {name: 'Back to lesson'}).click();
}
// Build and run; resolves with the wall time from the click and the output.
async function build(page, {timeout = 300_000} = {}) {
  const before = await page.evaluate(() => realTest.done);
  const started = Date.now();
  await page.click('#build');
  await page.waitForFunction(n => realTest.done > n, before, {timeout});
  const ms = Date.now() - started;
  await closeIntro(page);
  return {ms, output: await page.textContent('#build-output'), status: await page.textContent('#build-status')};
}
async function setCompiler(page, compiler) {
  await page.locator('#tinycc').setChecked(compiler === 'tinycc');
}
async function runnerButton(page, selector) {
  if (!await page.locator('#code-runner-dialog').evaluate(node => node.matches(':popover-open'))) await page.click('#code-runner-open');
  await page.locator(selector).click();
}
async function waitFor(page, predicate, arg, timeout = 120_000) {
  await page.waitForFunction(predicate, arg, {timeout});
}

test('the shell runs real runtime-linux v0.2.0-rc.1 through its frame', {skip, timeout: 3_600_000}, async t => {
  const report = {release: TAG, checkedFiles: await checkRelease()};
  t.after(async () => {
    t.diagnostic(JSON.stringify(report));
    if (process.env.RUNTIME_REAL_REPORT) await writeFile(process.env.RUNTIME_REAL_REPORT, JSON.stringify(report, null, 2) + '\n');
  });
  const {url, state} = await serve(t);
  const browser = await launch(t);
  report.browser = browser.version();
  const {context, page, errors} = await newPage(browser);
  await page.goto(url);
  assert.equal(await frames(page), 0, 'no frame until the first build');

  // GCC, then TinyCC, from the warm snapshot.
  let result = await build(page);
  assert.equal(result.output.trim(), 'Hello, C!', result.output);
  report.firstGcc = {ms: result.ms, runtimeBytes: state.runtimeBytes};
  assert.equal(await frames(page), 1);
  let starts = await page.evaluate(() => realTest.starts);
  assert.equal(starts.length, 1);
  assert.equal(starts[0].restored, true, 'the warm snapshot restored');
  report.firstStart = starts[0];
  const bytesAfterStart = state.runtimeBytes;
  result = await build(page);
  assert.equal(result.output.trim(), 'Hello, C!');
  report.secondGcc = {ms: result.ms};
  await setCompiler(page, 'tinycc');
  result = await build(page);
  assert.equal(result.output.trim(), 'Hello, C!', result.output);
  report.tinycc = {ms: result.ms};
  result = await build(page);
  report.secondTinycc = {ms: result.ms};

  // A lesson change keeps the frame and the running Linux.
  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  result = await build(page);
  assert.equal(result.output.trim(), 'First\nSecond');
  report.nextTinycc = {ms: result.ms};
  await setCompiler(page, 'gcc');
  result = await build(page);
  assert.equal(result.output.trim(), 'First\nSecond');
  report.nextGcc = {ms: result.ms};
  assert.equal(await frames(page), 1, 'one frame across the lesson change');
  assert.equal((await calls(page)).start, 1, 'one start across the lesson change');
  report.bytesAfterFirstStart = state.runtimeBytes - bytesAfterStart;

  // Stop during a run stops Linux in the frame; the next build starts it again.
  await page.fill('#source', '#include <unistd.h>\nint main(void) { sleep(25); return 0; }');
  const before = await page.evaluate(() => realTest.done);
  await page.click('#build');
  await page.waitForFunction(() => /Running/.test(document.querySelector('#build-status').textContent), null, {timeout: 60_000});
  let started = Date.now();
  await runnerButton(page, '[data-runner-stop]');
  await waitFor(page, n => realTest.done > n, before);
  await waitFor(page, () => realTest.calls.stop >= 1, null);
  report.stopRun = {ms: Date.now() - started, reply: await page.evaluate(() => realTest.last)};
  await page.keyboard.press('Escape');
  await page.fill('#source', '#include <stdio.h>\nint main(void) { puts("Again"); return 0; }');
  result = await build(page);
  assert.equal(result.output.trim(), 'Again', result.output);
  report.afterStop = {ms: result.ms};
  assert.equal((await calls(page)).start, 2);

  // Stop startup: stop Linux while it starts.
  await runnerButton(page, '[data-runner-free]');
  await waitFor(page, () => /released/i.test(document.querySelector('[data-runner-status]').textContent), null);
  await page.keyboard.press('Escape');
  const stopsBefore = (await calls(page)).stop;
  const doneBefore = await page.evaluate(() => realTest.done);
  await page.click('#build');
  await waitFor(page, n => (realTest.calls.start ?? 0) >= n, 3);
  started = Date.now();
  await runnerButton(page, '[data-runner-stop]');
  await waitFor(page, n => realTest.done > n, doneBefore);
  await waitFor(page, n => realTest.calls.stop > n, stopsBefore);
  report.stopStartup = {ms: Date.now() - started, reply: await page.evaluate(() => realTest.last)};
  await page.keyboard.press('Escape');

  // Free memory, then the next build restores again in the same frame.
  result = await build(page);
  assert.equal(result.output.trim(), 'Again');
  report.restartAfterStopStartup = {ms: result.ms};
  await runnerButton(page, '[data-runner-free]');
  await waitFor(page, () => /released/i.test(document.querySelector('[data-runner-status]').textContent), null);
  await page.keyboard.press('Escape');
  const freed = await calls(page);
  result = await build(page);
  assert.equal(result.output.trim(), 'Again');
  report.restartAfterFree = {ms: result.ms, stopsBeforeRestart: freed.stop, starts: (await calls(page)).start};
  assert.equal(await frames(page), 1, 'still one frame');

  // Save for offline use from App status, with progress in the header.
  await page.click('#app-status-open');
  await waitFor(page, () => /not saved/.test(document.querySelector('#runtime-offline-status').textContent), null);
  assert.equal(await page.textContent('#runtime-size'), 'About 320 MB.');
  assert.match((await page.locator('#runtime-sources li').allTextContents()).at(-1),
    /Offline archive, 1,110,272,000 bytes\. SHA-256 3b02911d/);
  const bytesBeforeSave = state.runtimeBytes;
  started = Date.now();
  await page.click('#runtime-save');
  await page.waitForSelector('#app-status-open .lab-header-badge[data-badge="busy"]', {state: 'attached'});
  await waitFor(page, () => /Saving Linux: \d[\d,]* of 1,214 files/.test(document.querySelector('#runtime-progress-text').textContent), null);
  await waitFor(page, () => /every file was checked|could not be saved|no room/.test(
    document.querySelector('#runtime-offline-status').textContent), null, 1_800_000);
  report.save = {ms: Date.now() - started, bytes: state.runtimeBytes - bytesBeforeSave,
    status: await page.textContent('#runtime-offline-status'), storage: await page.textContent('#runtime-storage')};
  assert.match(report.save.status, /every file was checked/);
  assert.match(report.save.storage, /This site uses [3-9]\d\d MB of/, 'the storage line counts the saved copy');
  assert.equal(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'saved');
  await page.click('#runtime-verify');
  await waitFor(page, () => /checked and is complete|missing or damaged/.test(
    document.querySelector('#runtime-offline-status').textContent), null, 600_000);
  assert.match(await page.textContent('#runtime-offline-status'), /checked and is complete/);
  await page.click('#app-status-close');

  // Start from the saved copy with every runtime request refused.
  const cdp = await context.newCDPSession(page);
  await cdp.send('Network.clearBrowserCache');
  state.runtimeOnline = false;
  const refusedBefore = state.refused;
  await page.reload(); // The page stays on lesson two.
  await page.waitForSelector('h1');
  result = await build(page);
  assert.equal(result.output.trim(), 'First\nSecond', result.output);
  starts = await page.evaluate(() => realTest.starts);
  report.savedCopy = {ms: result.ms, start: starts.at(-1), refusedRuntimeRequests: state.refused - refusedBefore};
  assert.equal(starts.at(-1).saved, 'complete');
  assert.equal(starts.at(-1).restored, true);
  await setCompiler(page, 'tinycc');
  result = await build(page);
  assert.equal(result.output.trim(), 'First\nSecond', result.output);
  report.savedCopyTinycc = {ms: result.ms};
  await setCompiler(page, 'gcc');
  state.runtimeOnline = true;

  // A withdrawn version: the saved copy does not start, in plain words.
  state.status = {state: 'withdrawn', withdrawn: true, notice: 'A licence problem was found.'};
  await page.reload();
  await page.waitForSelector('h1');
  started = Date.now();
  result = await build(page);
  report.withdrawn = {ms: Date.now() - started, output: result.output};
  assert.match(result.output, /This version of Linux was withdrawn, so it cannot start/);
  assert.doesNotMatch(result.output, /https?:|\.mjs|\.wasm/);
  assert.equal(await page.locator('#runtime-recovery-dialog[open]').count(), 0, 'no reload offer: a reload cannot help');
  await page.click('#app-status-open');
  await page.waitForSelector('#runtime-warning:not([hidden])');
  assert.match(await page.textContent('#runtime-warning'), /withdrawn: A licence problem was found\. It will not start\./);
  assert.equal(await page.isDisabled('#runtime-save'), true);

  // Remove, after the warning.
  await page.click('#runtime-remove');
  assert.match(await page.textContent('#runtime-remove-confirmation'),
    /Other courses on this site that use runtime-linux v0\.2\.0-rc\.1 will download it again\./);
  await page.click('#runtime-confirm-remove');
  await waitFor(page, () => /was removed/.test(document.querySelector('#runtime-offline-status').textContent), null);
  assert.equal(await page.evaluate(async () => (await caches.keys()).some(name => name.startsWith('runtime '))), false);
  await page.click('#app-status-close');
  state.status = {state: 'hosted'};
  report.pageErrors = [...errors];

  // A failed start, on a fresh device: the emulator's WebAssembly is missing.
  const fresh = await newPage(browser);
  state.missing.add(`/runtime-linux/${VERSION}/v86.wasm`);
  await fresh.page.goto(url);
  result = await build(fresh.page);
  report.failedStart = {ms: result.ms, output: result.output};
  assert.match(result.output, /Linux could not start\. Reload the page to try again\./);
  assert.doesNotMatch(result.output, /https?:|\.mjs|\.wasm/);
  // The runner offers its reload dialog, in plain words.
  const recovery = fresh.page.locator('#runtime-recovery-dialog[open]');
  await recovery.waitFor();
  report.failedStart.dialog = (await recovery.textContent()).replace(/\s+/g, ' ').trim();
  assert.doesNotMatch(report.failedStart.dialog, /https?:|\.mjs|\.wasm/);
  state.missing.clear();
  report.freshPageErrors = [...fresh.errors];

  assert.deepEqual(errors, [], 'no page errors');
});
