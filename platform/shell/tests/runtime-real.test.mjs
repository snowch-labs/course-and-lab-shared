// SPDX-License-Identifier: MIT
// The shell's runtime hook against the real frame, worker and machine of a
// published runtime-linux release, in headless Chrome: v0.2.0-rc.1, or
// v0.2.0-rc.2 or rc.3, which keep files as the learner goes. Too large for CI (a
// version folder is about 300 MB), so it runs only when RUNTIME_LINUX_ROOT
// names the release's extracted offline archive: the folder that holds
// SHA256SUMS and runtime-linux/<version>/. The version is the one whose
// SHA256SUMS digest is in RELEASES. The test checks every file of the version
// folder against that SHA256SUMS, and SHA256SUMS against the release's
// published digest, before it starts.
//
//   RUNTIME_LINUX_ROOT=/path/runtime-linux-v0.2.0-rc.1 npm run test:real
//
// With rc.2, RUNTIME_LINUX_OLD_ROOT names rc.1's archive too, for the move of
// a learner who saved rc.1.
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
const root = process.env.RUNTIME_LINUX_ROOT, oldRoot = process.env.RUNTIME_LINUX_OLD_ROOT;
const skip = !root ? 'RUNTIME_LINUX_ROOT is not set' : !chromium ? 'the playwright package is not installed' : false;

// By the SHA-256 of each release's SHA256SUMS asset, which the offline archive
// carries at its top. bytes: the whole version, from offline-manifest.json.
// keeps: the frame keeps files as the learner goes, and has add-on sets.
const sources = supplement => [
  ['complete-corresponding-source.tar.gz', 790_303_732, 'ad14eda8be42ba91b8c35626e9b8aba6dd160884ef2262201fd6e680023a7613'],
  ['supplement-source.tar', 1_925_120, '4809c7701eeba802940b56fb32c64a71f289663b6cef13c675ecfa973dafd2d3'],
  ['supplement-README.md', 9_573, '411b5ee02668bf4ede6304f2f4a1269cd382caf7fc2a4c287a307b209b5525ec'],
  ['runtime-linux-source.tar.gz', ...supplement],
];
const RELEASES = {
  '12873290dd0247b23503826975e2b0ff72e34b5f19874ea53a013d7d9fcd3f60': {version: 'v0.2.0-rc.1', keeps: false,
    bytes: 316_485_922, saveFiles: '1,214',
    archive: [1_110_272_000, '3b02911da7f8a287733f2f6c4b8c77929fb674fe59f5724ca135772c91d39e3d'],
    sources: sources([174_164, '3dc347f2c1ed4fa1a4ce416471b7f11b62eb3b149804bbffe06c76cf9914c85e'])},
  'a5094a956354e3b22fe6dc8ca1e9379020094350e1eafb61735e5a4edaf4141f': {version: 'v0.2.0-rc.2', keeps: true,
    bytes: null, saveFiles: '599',
    archive: [1_110_814_720, '907988ee22e72b85f597dde73ba39aed1ca4e84a6a8f08c24bb2718ba8dda84d'],
    sources: sources([206_856, '5c2c5a593969e88b32012160fe25d11448e57be7e1f43607b6b4fece44aa6dbd'])},
  // lateNotices: a page that starts nothing keeps nothing, also at a later visit.
  '9ecf7f8c662b3898bf092a24f8b3e9ebef479fed4881173207475d7d03904c91': {version: 'v0.2.0-rc.3', keeps: true, lateNotices: true,
    bytes: null, saveFiles: '601',
    archive: [1_111_214_080, '307870b9c1890aa1fd05ab2aec5427c0eeed1c390766377578b742b1c29ccdd3'],
    sources: sources([275_353, '1711ef9ec9b5f6ab27c64259d95381f469823493aa35a2138eef5864fa97aeaf'])},
};
const sumsDigest = skip ? null : createHash('sha256').update(await readFile(join(root, 'SHA256SUMS'))).digest('hex');
const RELEASE = RELEASES[sumsDigest] ?? {version: 'unknown'};
const VERSION = RELEASE.version, OLD = 'v0.2.0-rc.1';
const shell = fileURLToPath(new URL('..', import.meta.url));
const fixture = join(shell, 'tests/fixtures/runtime-real');
const types = {html: 'text/html; charset=utf-8', mjs: 'text/javascript', js: 'text/javascript', css: 'text/css',
  json: 'application/json', wasm: 'application/wasm', txt: 'text/plain; charset=utf-8'};
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');

async function checkRelease() {
  assert.ok(Object.hasOwn(RELEASES, sumsDigest), 'SHA256SUMS is the asset of a release this test knows');
  const sums = await readFile(join(root, 'SHA256SUMS'));
  const rows = sums.toString().trim().split('\n').map(line => line.split(/\s+/))
    .filter(([, name]) => name.startsWith(`runtime-linux/${VERSION}/`));
  assert.ok(rows.length > 1000);
  for (const [digest, name] of rows) assert.equal(sha256(await readFile(join(root, name))), digest, name);
  return rows.length;
}

// The fixture page's source rows and settings for the release under test.
function fillPage(html, RELEASE, VERSION) {
  const TAG = 'runtime-linux-' + VERSION;
  const asset = 'https://github.com/snowch-labs/runtime-linux/releases/download/' + TAG + '/';
  const rows = RELEASE.sources.map(([name, size, digest]) =>
    `<li><a href="${asset}${name}">${name}</a>, ${size.toLocaleString('en')} bytes. SHA-256 <code>${digest}</code></li>`);
  const settings = {label: 'runtime-linux ' + VERSION, bytes: RELEASE.bytes,
    archive: {url: `${asset}${TAG}-offline.tar`, size: RELEASE.archive[0], sha256: RELEASE.archive[1]}};
  return html.replaceAll('__VERSION__', VERSION).replace('__SOURCE_ROWS__', rows.join('\n'))
    .replace('__SETTINGS__', JSON.stringify(settings));
}

// /course/ serves the fixture page with the shell's modules beside it.
// /runtime-linux/ serves the release's version folder and a status.json.
// state.runtimeOnline false refuses every runtime request, as an unreachable
// host; state.missing answers 404 for the paths it holds.
// state.pin is the version the course uses; the site serves both.
async function serve(t) {
  const roots = {[VERSION]: join(root, 'runtime-linux', VERSION), ...(oldRoot ? {[OLD]: join(oldRoot, 'runtime-linux', OLD)} : {})};
  const state = {runtimeOnline: true, missing: new Set(), status: {state: 'hosted'}, refused: 0, runtimeBytes: 0,
    runtimeRequests: 0, asked: [], pin: VERSION};
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const send = (body, file, cache = 'no-cache') => response.writeHead(200, {
      'Content-Type': types[file.split('.').at(-1)] ?? 'application/octet-stream', 'Cache-Control': cache,
      'Content-Length': body.length}).end(body);
    try {
      if (path.startsWith('/runtime-linux/')) {
        state.runtimeRequests++;
        state.asked.push(path.split('/').slice(3).join('/') || path);
        if (!state.runtimeOnline) { state.refused++; return request.socket.destroy(); }
        if (state.missing.has(path)) return response.writeHead(404).end();
        if (path === '/runtime-linux/status.json') {
          return send(JSON.stringify({runtime: 'runtime-linux', versions: {[OLD]: {state: 'hosted'}, [VERSION]: state.status}}), path, 'no-store');
        }
        const version = path.split('/')[2], versionRoot = roots[version];
        if (!versionRoot) throw Error();
        const name = path.slice(`/runtime-linux/${version}/`.length);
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
        return send(JSON.stringify({runtimes: [{repository: 'snowch-labs/runtime-linux', tag: 'runtime-linux-' + state.pin,
          runtime_url: `${origin}/runtime-linux/${state.pin}/`}]}), name);
      }
      if (name === 'index.html') return send(Buffer.from(fillPage(await readFile(join(fixture, name), 'utf8'),
        Object.values(RELEASES).find(release => release.version === state.pin), state.pin)), name);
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
// Settings, and in it the part on Linux, which downloads nothing until asked.
async function openSettings(page) {
  await page.click('#app-status-open');
  if (await page.isVisible('#runtime-look')) await page.click('#runtime-look');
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
// The megabytes a text of the panel states.
const shown = text => Number(/(\d+) MB/.exec(text)[1]);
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

// How many files of this version the browser holds.
const stored = page => page.evaluate(async version => {
  const name = (await caches.keys()).find(key => key.startsWith('runtime http') && key.includes('/' + version + '/'));
  return !name ? 0 : (await (await caches.open(name)).keys()).length;
}, VERSION);
// The worker of v0.2.0-rc.3 keeps the notices, and then the files of this visit,
// only once Linux is quiet. Wait for that: it is no part of a save.
async function visitKept(page) {
  for (let last = -1; RELEASE.lateNotices;) {
    const now = await stored(page);
    if (now > 250 && now === last) break;
    last = now;
    await page.waitForTimeout(3000);
  }
}

test(`the shell runs real runtime-linux ${VERSION} through its frame`, {skip, timeout: 3_600_000}, async t => {
  const report = {release: 'runtime-linux-' + VERSION, checkedFiles: await checkRelease()};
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

  await visitKept(page);

  // Save for offline use from Settings, with progress in the header.
  await openSettings(page);
  await waitFor(page, () => /not saved/.test(document.querySelector('#runtime-offline-status').textContent) &&
    !document.querySelector('#runtime-save').disabled, null);
  report.sizeShown = await page.textContent('#runtime-size');
  assert.match(report.sizeShown, RELEASE.keeps ? /^About \d+ MB(?: more to save)?\.$/ : /^About 320 MB\.$/);
  assert.equal((await page.locator('#runtime-sources li').allTextContents()).at(-1),
    `Offline archive, ${RELEASE.archive[0].toLocaleString('en')} bytes. SHA-256 ${RELEASE.archive[1]}`);
  assert.equal(await page.textContent('#runtime-source-files-title'), 'Complete corresponding source for exactly this version:');
  assert.equal(await page.locator('#runtime-source-files > li').count(), 4);
  if (RELEASE.keeps) {
    report.kept = await page.textContent('#runtime-kept');
    report.addons = await page.locator('#runtime-set-list li').allTextContents();
    assert.match(await page.textContent('#runtime-remove'), /kept/);
  }
  const bytesBeforeSave = state.runtimeBytes;
  started = Date.now();
  await page.click('#runtime-save');
  await page.waitForSelector('#app-status-open .lab-header-badge[data-badge="busy"]', {state: 'attached'});
  await waitFor(page, files => new RegExp(`Saving Linux: \\d[\\d,]* of ${files} files`).test(
    document.querySelector('#runtime-offline-status').textContent), RELEASE.saveFiles);
  // Pause ends the save and keeps its files; Resume uses them.
  await page.click('#runtime-pause');
  await waitFor(page, () => /^Saving is paused at/.test(document.querySelector('#runtime-offline-status').textContent) &&
    !document.querySelector('#runtime-save').disabled, null);
  const atPause = await stored(page), sent = state.runtimeBytes;
  await page.waitForTimeout(3000);
  assert.equal(await stored(page), atPause, 'nothing more is stored');
  assert.ok(atPause < Number(RELEASE.saveFiles.replace(',', '')), 'and the save was not over');
  // The worker's own update check may still ask for its small script.
  assert.ok(state.runtimeBytes - sent < 100_000, `${state.runtimeBytes - sent} bytes after the pause`);
  report.paused = await page.textContent('#runtime-offline-status');
  assert.equal((await calls(page)).stop, freed.stop, 'Linux was not stopped');
  await page.click('#runtime-save');
  await waitFor(page, () => /every file was checked|could not be saved|no room/.test(
    document.querySelector('#runtime-offline-status').textContent), null, 1_800_000);
  report.save = {ms: Date.now() - started, bytes: state.runtimeBytes - bytesBeforeSave,
    status: await page.textContent('#runtime-offline-status')};
  assert.match(report.save.status, /every file was checked/);
  // What was sent is what was shown, which is rounded to 10 MB.
  const near = (bytes, text) => assert.ok(Math.abs(bytes / 1e6 - shown(text)) <= 6, `${bytes} bytes for "${text}"`);
  near(report.save.bytes, report.sizeShown);
  assert.equal(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'saved');
  // Nothing is wrong, so the panel offers no check. A course can still ask.
  assert.equal(await page.isHidden('#runtime-verify'), true);
  await page.evaluate(() => { void realTest.offline.verify(); });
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
  await openSettings(page);
  await page.waitForSelector('#runtime-warning:not([hidden])');
  assert.match(await page.textContent('#runtime-warning'), /withdrawn: A licence problem was found\. It will not start\./);
  assert.equal(await page.isDisabled('#runtime-save'), true);

  // Remove, after the warning.
  await page.click('#runtime-remove');
  assert.match(await page.textContent('#runtime-remove-confirmation'),
    new RegExp(`Other courses on this site that use runtime-linux ${VERSION.replaceAll('.', '\\.')} will download it again\\.`));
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
  assert.match(result.output, RELEASE.lateNotices ? /Linux could not start, because a file it needs did not arrive\./ : /Linux could not start\. Try again, or reload the page\./);
  assert.doesNotMatch(result.output, /https?:|\.mjs|\.wasm/);
  // The runner offers its reload dialog, in plain words.
  const recovery = fresh.page.locator('#runtime-recovery-dialog[open]');
  await recovery.waitFor();
  report.failedStart.dialog = (await recovery.textContent()).replace(/\s+/g, ' ').trim();
  assert.doesNotMatch(report.failedStart.dialog, /https?:|\.mjs|\.wasm/);
  // With the file back, the next run starts Linux without a reload.
  state.missing.clear();
  await fresh.page.click('#runtime-recovery-dialog [data-runtime-stay]');
  result = await build(fresh.page);
  assert.doesNotMatch(result.output, /could not/);
  assert.ok(result.output.trim().length > 0);
  report.retry = {ms: result.ms, output: result.output};
  report.freshPageErrors = [...fresh.errors];

  assert.deepEqual(errors, [], 'no page errors');
});

// An add-on from nothing: its button states the core files too, and that is
// what it downloads. The tab closes part way; the next visit carries on with
// the same sets, not with the whole version.
// The frame's files, sizes and status: the shell asks for nothing more. On a
// later visit the worker of v0.2.0-rc.2 fetches its notices for the first frame.
test(`opening Settings before any start of ${VERSION} downloads nothing, and its part on Linux no more than the list of files`,
  {skip: skip || (RELEASE.keeps ? false : 'this version does not keep files'), timeout: 120_000}, async t => {
  const {url, state} = await serve(t);
  const {page} = await newPage(await launch(t));
  const visits = [];
  const count = when => {
    visits.push({when, requests: state.runtimeRequests, bytes: state.runtimeBytes, asked: state.asked.slice(0, 12)});
    t.diagnostic(JSON.stringify(visits.at(-1)));
    Object.assign(state, {runtimeRequests: 0, runtimeBytes: 0, asked: []});
  };
  // Settings alone asks nothing. Its part on Linux does, once the learner opens
  // it. On the two later visits the worker is there from the start.
  for (let visit = 0; visit < 3; visit++) {
    if (visit) await page.reload(); else await page.goto(url);
    await page.click('#app-status-open');
    await new Promise(resolve => setTimeout(resolve, 3000));
    count('Settings');
    assert.equal(visits.pop().requests, 0, 'Settings alone');
    await page.dblclick('#runtime-look', {delay: 60});
    await waitFor(page, () => !document.querySelector('#runtime-save').disabled, null);
    await new Promise(resolve => setTimeout(resolve, visit ? 20_000 : 3000));
    count('details');
    assert.equal(await page.isChecked('#runtime-keep'), true, 'a double click on the button changes nothing');
  }
  // On some visits v0.2.0-rc.3 reads its list of files and the status twice.
  for (const {requests, bytes} of RELEASE.lateNotices ? visits : visits.slice(0, 1))
    assert.ok(requests <= 8 && bytes < 600_000, `${requests} requests, ${bytes} bytes`);
});

test(`an add-on of ${VERSION} downloads what its button says, also when the tab closes part way`,
  {skip: skip || (RELEASE.keeps ? false : 'this version has no add-ons'), timeout: 600_000}, async t => {
  const report = {};
  t.after(() => t.diagnostic(JSON.stringify(report)));
  const {url, state} = await serve(t);
  const browser = await launch(t);
  const device = await newPage(browser);
  await device.page.goto(url);
  await openSettings(device.page);
  const button = device.page.locator('[data-set-save=gdb]');
  await waitFor(device.page, () => document.querySelector('[data-set-save=gdb]')?.disabled === false, null);
  const row = await device.page.textContent('[data-set=gdb]');
  assert.match(row, /with the Linux files it needs\./);
  const bytesBefore = state.runtimeBytes;
  await device.page.click('#runtime-sets summary');
  await button.click();
  while (state.runtimeBytes - bytesBefore < 40e6) await new Promise(resolve => setTimeout(resolve, 20));
  await device.page.close();
  await new Promise(resolve => setTimeout(resolve, 3000));
  const part = state.runtimeBytes - bytesBefore;
  const again = await device.context.newPage();
  await again.goto(url);
  await waitFor(again, () => /"v0/.test(localStorage.getItem('runtime-real-test:runtime:saved')), null, 1_800_000);
  report.addon = {row, beforeClose: part, total: state.runtimeBytes - bytesBefore,
    held: await again.evaluate(async () => (await navigator.storage.estimate()).usage)};
  await openSettings(again);
  await waitFor(again, () => /: saved\./.test(document.querySelector('[data-set=gdb]')?.textContent), null);
  // A file under way when the tab closed is fetched again, so allow for it.
  assert.ok(report.addon.total / 1e6 <= shown(row) + 30, JSON.stringify(report.addon));
  report.addonLine = await again.textContent('#runtime-sets summary');
  assert.match(report.addonLine, /^Add-on tools: Clang and LLVM 14, GCC extras, GDB and Python 3\.11, and 1 more\s+Saved: GDB and Python 3\.11\.$/);
  assert.equal(await again.locator('[data-set-save]').count() > 0, true, 'the other add-ons were not saved');
});

// The course moves from rc.1 to this version, in a browser where rc.1 was
// saved. The learner sees both, and can remove either alone.
test(`a learner who saved ${OLD} moves to ${VERSION}`,
  {skip: skip || (!RELEASE.keeps || !oldRoot ? 'needs rc.2 and RUNTIME_LINUX_OLD_ROOT' : false), timeout: 900_000}, async t => {
  const report = {};
  t.after(() => t.diagnostic(JSON.stringify(report)));
  const {url, state} = await serve(t);
  const browser = await launch(t);
  const {page, errors} = await newPage(browser);
  await page.setViewportSize({width: 390, height: 740});
  const status = () => page.textContent('#runtime-offline-status');
  const caches_ = () => page.evaluate(async () => (await caches.keys()).filter(name => name.startsWith('runtime http')).map(name => name.split('/').at(-2)).sort());
  const canSave = () => waitFor(page, () => { const node = document.querySelector('#runtime-save'); return !node.hidden && !node.disabled; }, null);
  // Every line of text in the open panel, once.
  const twice = () => page.evaluate(() => {
    const lines = document.querySelector('#app-status-dialog').innerText.split('\n').map(line => line.trim()).filter(line => line.length > 12);
    return lines.filter((line, index) => lines.indexOf(line) !== index);
  });
  state.pin = OLD;
  await page.goto(url);
  await openSettings(page);
  await canSave();
  await page.click('#runtime-save');
  await waitFor(page, () => /every file was checked/.test(document.querySelector('#runtime-offline-status').textContent), null, 600_000);
  assert.deepEqual(await caches_(), [OLD]);

  state.pin = VERSION;
  await page.reload();
  const built = await build(page);
  assert.equal(built.output.trim(), 'Hello, C!');
  await visitKept(page);
  await openSettings(page);
  await page.waitForSelector('#runtime-others:not([hidden])');
  await canSave();
  await page.evaluate(() => { document.querySelector('#runtime-sources-line').open = true; });
  report.panel = {status: await status(), kept: await page.textContent('#runtime-kept'), size: await page.textContent('#runtime-size'),
    other: await page.locator('#runtime-other-list > li > span').allTextContents()};
  assert.deepEqual(await twice(), [], 'no line twice');
  assert.match(report.panel.status, /not saved/);
  assert.match(report.panel.kept, /^Linux files kept from your visits: \d+ MB\./);
  assert.equal(await page.isChecked('#runtime-keep'), true);
  assert.equal(report.panel.other.length, 1);
  assert.match(report.panel.other[0], /^Linux v0\.2\.0-rc\.1: 31\d MB\. This course does not use it\. Other courses on this site may\. $/);
  assert.equal(await page.textContent('#runtime-remove'), 'Remove kept Linux files');
  if (process.env.SHELL_EVIDENCE) {
    await page.evaluate(() => { document.querySelector('#runtime-sources-line').open = false; });
    for (const scheme of ['light', 'dark']) {
      await page.emulateMedia({colorScheme: scheme});
      for (const part of ['closed', 'add-ons']) {
        await page.evaluate(open => {
          const sets = document.querySelector('#runtime-sets');
          sets.open = open;
          if (open) sets.scrollIntoView({block: 'start'}); else document.querySelector('#app-status-dialog').scrollTop = 0;
        }, part === 'add-ons');
        await page.screenshot({path: join(process.env.SHELL_EVIDENCE, `rc1-saved-rc2-panel-${part}-390x740-${scheme}.png`)});
      }
    }
    await page.evaluate(() => { document.querySelector('#runtime-sets').open = false; });
    report.box = await page.evaluate(() => { const dialog = document.querySelector('#app-status-dialog');
      return {scroll: dialog.scrollHeight, client: dialog.clientHeight, ...Object.fromEntries(['save', 'sources-line', 'others', 'sets', 'remove']
        .map(id => [id, Math.round(document.querySelector('#runtime-' + id).getBoundingClientRect().bottom)]))}; });
  }

  // Only the old version goes; the kept files and a running Linux stay.
  const stops = (await calls(page)).stop ?? 0;
  await page.click('[data-other-remove]');
  await page.click('#runtime-other-list [data-confirm]');
  await waitFor(page, () => /v0\.2\.0-rc\.1 was removed/.test(document.querySelector('#runtime-offline-status').textContent), null);
  assert.deepEqual(await caches_(), [VERSION]);
  assert.equal(await page.isHidden('#runtime-others'), true);
  assert.equal((await calls(page)).stop ?? 0, stops, 'Linux goes on');
  assert.match(await page.textContent('#runtime-kept'), /kept from your visits: \d+ MB/);

  // Then the kept files alone.
  await page.click('#runtime-remove');
  await page.click('#runtime-confirm-remove');
  await waitFor(page, () => !document.querySelector('#runtime-others').checkVisibility() &&
    document.querySelector('#runtime-kept').hidden, null);
  assert.deepEqual(await caches_(), []);
  assert.deepEqual(errors, [], 'no page errors');
});
