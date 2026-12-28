// Copyright © 2026 Christopher Snow.
// Browser journeys on the demo (demo/): a two-lesson hash-routed course with a
// trivial protocol worker and a real multi-file release. Uses the preinstalled
// Playwright package (require('playwright')); it is not a dependency.
// SHELL_EVIDENCE sets where screenshots go (default: a temporary directory).
import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {execFileSync} from 'node:child_process';
import {mkdtemp, mkdir, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const require = createRequire(import.meta.url);
let chromium;
try { ({chromium} = require('playwright')); } catch { /* Reported by the skip below. */ }
const skip = chromium ? false : 'the playwright package is not installed';
const root = fileURLToPath(new URL('..', import.meta.url));
const evidence = process.env.SHELL_EVIDENCE || join(tmpdir(), 'shell-evidence');
const prefix = '/shell-demo/';
const types = {html: 'text/html', mjs: 'text/javascript', js: 'text/javascript', css: 'text/css', json: 'application/json', txt: 'text/plain'};

// A static server for one directory at a Pages-style prefix. refuse() drops
// every connection, so a cold worker cannot reach the host while "offline".
async function serve(t) {
  let directory, refusing = false;
  const sockets = new Set();
  const server = createServer(async (request, response) => {
    if (refusing) { request.socket.destroy(); return; }
    const path = new URL(request.url, 'http://localhost').pathname;
    if (!path.startsWith(prefix)) { response.writeHead(404).end(); return; }
    const file = decodeURIComponent(path.slice(prefix.length)) || 'index.html';
    try {
      const body = await readFile(join(directory, file));
      response.writeHead(200, {'Content-Type': types[file.split('.').at(-1)] ?? 'application/octet-stream'}).end(body);
    } catch { response.writeHead(404).end(); }
  });
  server.on('connection', socket => { sockets.add(socket); socket.on('close', () => sockets.delete(socket)); });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => { for (const socket of sockets) socket.destroy(); server.close(); });
  return {
    url: `http://127.0.0.1:${server.address().port}${prefix}`,
    use(dir) { directory = dir; },
    refuse(value) { refusing = value; if (value) for (const socket of sockets) socket.destroy(); },
  };
}
async function buildDemo(directory, variant) {
  const output = execFileSync(process.execPath, ['demo/build.mjs', directory, '--variant', variant], {cwd: root, encoding: 'utf8'});
  return JSON.parse(await readFile(join(directory, 'release.json'), 'utf8')).id + (output ? '' : '');
}
// Full Chromium (channel "chromium", new headless), as the source course's tests
// use: the headless-shell build accepts Background Fetch but never completes it.
// nativeDownloads: false disables Background Fetch to exercise the foreground path.
async function launch(t, {nativeDownloads = true} = {}) {
  const args = nativeDownloads ? [] : ['--disable-blink-features=BackgroundFetch'];
  let browser;
  try { browser = await chromium.launch({channel: 'chromium', args}); }
  catch { browser = await chromium.launch({executablePath: '/opt/pw-browsers/chromium', args}); }
  t.after(() => browser.close());
  return browser;
}
const runner = page => page.evaluate(() => {
  const r = window.shellDemoCodeRunner;
  return r && {state: r.state, boots: r.boots, completedRuns: r.completedRuns, wasmBytes: r.wasmBytes, reason: r.reason, idleMs: r.idleMs};
});
const badge = page => page.locator('#code-runner-open .lab-header-badge').getAttribute('data-badge');
async function run(page, program) {
  await page.locator('#source').fill(program);
  await page.locator('#run').click();
  await page.waitForFunction(() => !document.querySelector('#run').disabled && document.querySelector('#run-status').textContent !== 'Starting…' && !document.querySelector('#run-status').textContent.endsWith('…'), null, {timeout: 30000});
  return page.locator('#run-output').textContent();
}
const focused = page => page.evaluate(() => document.activeElement?.id || document.activeElement?.tagName);

let built;
async function demo(t) {
  if (!built) {
    const directory = await mkdtemp(join(tmpdir(), 'shell-demo-'));
    built = {directory, a: await buildDemo(join(directory, 'a'), 'A'), b: await buildDemo(join(directory, 'b'), 'B')};
  }
  return built;
}
test.after(async () => { if (built) await rm(built.directory, {recursive: true, force: true}); });

test('header Start prepares without running; the introduction appears once; Run reuses the environment across hash routes', {skip, timeout: 120000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  const browser = await launch(t), context = await browser.newContext({viewport: {width: 1280, height: 900}});
  const page = await context.newPage(), errors = [];page.on('pageerror', error => errors.push(error.message));
  await page.goto(server.url + '#one');
  await page.locator('#code-runner-open .lab-runner-label').waitFor();
  assert.equal(await badge(page), 'neutral');
  await page.locator('#code-runner-open').click();
  await page.locator('#code-runner-dialog').waitFor();
  assert.equal((await runner(page)).state, 'stopped', 'opening the panel does not start the environment');
  await page.locator('[data-runner-start]').click();
  const intro = page.locator('#code-runner-intro-dialog');
  await page.waitForFunction(() => document.querySelector('#code-runner-intro-dialog').open);
  assert.ok(await intro.evaluate(node => node.matches(':modal')), 'native modal introduction');
  assert.match(await intro.locator('[data-intro-status]').textContent(), /^The code runner is starting\. This does not run your program\.$|ready/);
  await page.waitForFunction(() => window.shellDemoCodeRunner.state === 'ready');
  assert.equal(await intro.locator('[data-intro-status]').textContent(), 'The runner is ready. Choose Back to lesson, then Run in an editor.');
  let state = await runner(page);
  assert.equal(state.completedRuns, 0, 'preparation is not a run');assert.equal(state.reason, 'Ready to compile and run your code.');
  assert.equal(await page.locator('#run-output').isHidden(), true, 'preparation leaves the console unchanged');
  await page.keyboard.press('Escape');
  assert.equal(await intro.evaluate(node => node.open), false);
  assert.equal(await focused(page), 'code-runner-open', 'focus returns to the header control');
  assert.equal(await page.evaluate(() => localStorage.getItem('shell-demo:code-runner-intro:1')), '1');
  assert.equal(await badge(page), 'ready');
  assert.equal(await run(page, 'print one'), 'one');
  assert.equal(await intro.evaluate(node => node.open), false, 'Start → Ready → Run does not repeat the introduction');
  await page.evaluate(() => { location.hash = '#two'; });
  await page.locator('h1', {hasText: 'Lesson two'}).waitFor();
  assert.equal(await run(page, 'print two\nprint'), 'two\nHello from the demo runtime');
  state = await runner(page);
  assert.deepEqual([state.boots, state.completedRuns, state.state], [1, 2, 'ready'], 'one environment for both lessons');
  await page.locator('#code-runner-open').click();
  assert.equal(await page.locator('[data-runner-memory]').textContent(), '16.0 MiB');
  assert.match(await page.locator('[data-runner-time]').textContent(), /^\d+\.\d s$/);
  await page.keyboard.press('Escape');
  // A program error keeps the environment; it is not an infrastructure failure.
  assert.equal(await run(page, 'fail bad input'), 'bad input');
  assert.equal(await badge(page), 'ready');
  await page.reload();
  await page.locator('#source').waitFor();
  assert.equal(await run(page, 'print again'), 'again');
  assert.equal(await intro.evaluate(node => node.open), false, 'acknowledgement survives reload');
  assert.deepEqual(errors, []);
  await context.close();
});

test('keyboard: introduction focus cycle and return, panel Escape, recovery dialog Escape', {skip, timeout: 120000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  const browser = await launch(t), context = await browser.newContext({viewport: {width: 1280, height: 900}});
  const page = await context.newPage();
  await page.goto(server.url + '#one');
  await page.locator('#source').fill('sleep 300\nprint first');
  await page.locator('#run').focus();await page.keyboard.press('Enter');
  const intro = page.locator('#code-runner-intro-dialog');
  await page.waitForFunction(() => document.querySelector('#code-runner-intro-dialog').open);
  assert.equal(await focused(page), 'runner-intro-title', 'the heading takes focus first');
  await page.keyboard.press('Tab');assert.equal(await page.evaluate(() => document.activeElement.hasAttribute('data-intro-back')), true);
  await page.keyboard.press('Tab');assert.equal(await page.evaluate(() => document.activeElement.hasAttribute('data-intro-settings')), true);
  await page.keyboard.press('Tab');assert.equal(await page.evaluate(() => document.activeElement.hasAttribute('data-intro-back')), true, 'Tab stays inside the dialog');
  await page.locator('#run-output').filter({hasText: 'first'}).waitFor();
  assert.equal(await intro.evaluate(node => node.open), true, 'the run finished behind the open introduction');
  await page.keyboard.press('Escape');
  assert.equal(await intro.evaluate(node => node.open), false);
  assert.equal(await page.evaluate(() => localStorage.getItem('shell-demo:code-runner-intro:1')), '1', 'Escape acknowledges');
  // Known limitation kept from the source (see extraction report): the introduction
  // returns focus to the element focused when it opened (here Stop, now hidden),
  // checking only isConnected, so focus falls back to the document body. The
  // source course avoids it because its editor is an iframe (focus goes to #source).
  assert.equal(await focused(page), 'BODY');
  await page.locator('#code-runner-open').focus();await page.keyboard.press('Enter');
  await page.locator('#code-runner-dialog').waitFor();
  assert.equal(await page.evaluate(() => document.activeElement.hasAttribute('data-runner-close')), true);
  assert.equal(await page.locator('#code-runner-open').getAttribute('aria-expanded'), 'true');
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('#code-runner-dialog').isHidden(), true);
  assert.equal(await focused(page), 'code-runner-open');
  assert.equal(await page.locator('#code-runner-open').getAttribute('aria-expanded'), 'false');
  // A missing runtime file is an infrastructure failure with its own dialog.
  await page.locator('#source').fill('missing-runtime');await page.locator('#run').click();
  const recovery = page.locator('#runtime-recovery-dialog');
  await page.waitForFunction(() => document.querySelector('#runtime-recovery-dialog').open);
  assert.equal(await recovery.getAttribute('role'), 'alertdialog');
  assert.ok(await recovery.evaluate(node => node.matches(':modal')));
  assert.match(await recovery.locator('#runtime-recovery-description').textContent(), /^If the connection was lost, choose “Stay on page”, then Run to try again\./);
  assert.equal(await badge(page), 'unavailable');
  await page.keyboard.press('Escape');
  assert.equal(await recovery.evaluate(node => node.open), false, 'Escape stays on the lesson');
  assert.notEqual(await focused(page), 'BODY');
  assert.equal(await run(page, 'print recovered'), 'recovered', 'the next run starts a fresh environment');
  await context.close();
});

test('idle timeout releases the environment after the chosen interval; Free memory releases it now', {skip, timeout: 120000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  const browser = await launch(t), context = await browser.newContext();
  await context.addInitScript(() => localStorage.setItem('shell-demo:code-runner-intro:1', '1'));
  await context.clock.install();
  const page = await context.newPage();
  await page.goto(server.url + '#one');
  assert.equal(await run(page, 'print a'), 'a');
  await page.locator('#code-runner-open').click();
  await page.locator('#code-runner-timeout').selectOption('5');
  assert.equal(await page.evaluate(() => localStorage.getItem('shell-demo:code-runner-idle-minutes')), '5');
  await page.keyboard.press('Escape');
  await page.clock.fastForward('04:50');
  assert.equal((await runner(page)).state, 'ready');
  await page.clock.fastForward('00:11');
  let state = await runner(page);
  assert.equal(state.state, 'stopped');assert.equal(state.wasmBytes, 0);
  assert.equal(state.reason, 'Stopped after 5 minutes without a run. Your code and results are kept.');
  assert.equal(await badge(page), 'neutral');
  assert.equal(await page.locator('#run-output').textContent(), 'a', 'the previous result is kept');
  assert.equal(await run(page, 'print b'), 'b');
  assert.equal((await runner(page)).boots, 2);
  await page.locator('#code-runner-open').click();
  await page.locator('[data-runner-free]').click();
  state = await runner(page);
  assert.equal(state.state, 'stopped');assert.equal(await page.locator('[data-runner-memory]').textContent(), '0.0 MiB');
  assert.equal(await page.locator('[data-runner-free]').isHidden(), true);
  assert.equal(await page.locator('[data-runner-start]').isVisible(), true);
  assert.equal(await page.locator('#source').inputValue(), 'print b', 'freeing memory keeps the editor');
  await context.close();
});

for (const nativeDownloads of [true, false])
test(`save offline copy, reload with the host refused, staged update and two-tab restart, then remove (${nativeDownloads ? 'Background Fetch' : 'foreground transfer'})`, {skip, timeout: 240000}, async t => {
  const {directory, a, b} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  const browser = await launch(t, {nativeDownloads}), context = await browser.newContext({viewport: {width: 1280, height: 900}});
  await context.addInitScript(() => localStorage.setItem('shell-demo:code-runner-intro:1', '1'));
  const one = await context.newPage();
  await one.goto(server.url + '#one');
  await one.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
  await one.locator('#app-status-open').click();
  const status = one.locator('#version-status');
  await one.locator('#download-update', {hasText: 'Save offline copy'}).waitFor({timeout: 30000});
  await one.locator('#download-update').click();
  await status.filter({hasText: 'Downloaded and ready to use offline.'}).waitFor({timeout: 60000});
  assert.equal(await one.locator('#app-status-open .lab-header-badge').getAttribute('data-badge'), 'saved');
  await one.keyboard.press('Escape');
  assert.equal(await focused(one), 'app-status-open');
  // Offline: the browser is offline and the host refuses connections.
  server.refuse(true);await context.setOffline(true);
  await one.reload();
  await one.locator('h1', {hasText: 'Lesson one'}).waitFor();
  assert.equal(await one.locator('meta[name="gpu-release"]').getAttribute('content'), a);
  assert.equal(await run(one, 'print offline'), 'offline', 'a cold environment starts from the saved copy');
  await one.evaluate(() => { location.hash = '#two'; });await one.locator('h1', {hasText: 'Lesson two'}).waitFor();
  await one.evaluate(() => { location.hash = '#one'; });await one.locator('h1', {hasText: 'Lesson one'}).waitFor();
  // Publish B and reconnect. Two tabs hold different work.
  server.use(join(directory, 'b'));server.refuse(false);await context.setOffline(false);
  await one.locator('#source').fill('print tab one work');
  await one.locator('details#notes-one > summary').click();
  const two = await context.newPage();
  await two.goto(server.url + '#two');
  await two.locator('h1', {hasText: 'Lesson two'}).waitFor();
  assert.equal(await two.locator('#variant').textContent(), 'Release B', 'normal online visits read the published release');
  await two.locator('#source').fill('print tab two work');
  await one.locator('#app-status-open').click();
  await one.locator('#app-status-details > summary').click();
  await one.locator('#check-update').click();
  await status.filter({hasText: 'Update available'}).waitFor({timeout: 30000});
  assert.equal(await one.locator('#download-update').textContent(), 'Update offline copy');
  await one.locator('#download-update').click();
  await status.filter({hasText: 'Update downloaded and checked'}).waitFor({timeout: 60000});
  assert.equal(await one.locator('meta[name="gpu-release"]').getAttribute('content'), a, 'staging does not replace the open lesson');
  await one.locator('#restart-update').click();
  for (const page of [one, two]) await page.waitForFunction(id => document.querySelector('meta[name="gpu-release"]')?.content === id && document.querySelector('#source'), b, {timeout: 30000});
  assert.equal(await one.locator('#variant').textContent(), 'Release B');
  assert.equal(new URL(one.url()).hash, '#one');assert.equal(new URL(two.url()).hash, '#two');
  assert.equal(await one.locator('#source').inputValue(), 'print tab one work');
  assert.equal(await two.locator('#source').inputValue(), 'print tab two work');
  assert.equal(await one.locator('details#notes-one').evaluate(node => node.open), true, 'the per-tab snapshot restores disclosures');
  assert.equal(await one.locator('#run-output').isHidden(), true, 'restart never reruns code');
  // Remove the saved copy; learner work and preferences stay.
  await one.locator('#app-status-open').click();
  await one.locator('#version-status').filter({hasText: 'Downloaded and ready to use offline.'}).waitFor({timeout: 30000});
  if (!await one.locator('#app-status-details').evaluate(node => node.open)) await one.locator('#app-status-details > summary').click();
  await one.locator('#remove-offline').click();
  await one.locator('#confirm-remove').click();
  await one.locator('#app-status-error', {hasText: 'Downloaded files removed.'}).waitFor({timeout: 30000});
  const after = await one.evaluate(async () => ({
    caches: (await caches.keys()).filter(name => name.startsWith('shell-demo:')),
    registration: Boolean(await navigator.serviceWorker.getRegistration()),
    draft: localStorage.getItem('shell-demo:draft:one'),
    intro: localStorage.getItem('shell-demo:code-runner-intro:1'),
  }));
  assert.deepEqual(after, {caches: [], registration: false, draft: 'print tab one work', intro: '1'});
  await context.close();
});

test('header at 360 px and desktop, light and dark: labels, full targets, no overflow; screenshots', {skip, timeout: 120000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  await mkdir(evidence, {recursive: true});
  const browser = await launch(t);
  for (const [width, height] of [[360, 780], [1280, 800]]) for (const theme of ['light', 'dark']) {
    const context = await browser.newContext({viewport: {width, height}, colorScheme: theme, reducedMotion: 'reduce'});
    await context.addInitScript(() => localStorage.setItem('shell-demo:code-runner-intro:1', '1'));
    const page = await context.newPage();
    await page.goto(server.url + '#one');
    await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
    assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), theme);
    for (const [selector, label] of [['#code-runner-open', 'Code runner'], ['#manuals-open', 'Manuals'], ['#app-status-open', 'Settings']]) {
      const control = page.locator(selector), box = await control.boundingBox();
      assert.ok(box.width >= (width < 900 ? 44 : 48) && box.height >= 48, `${selector} is a full target`);
      assert.equal((await control.locator('.lab-header-label,.lab-runner-label').textContent()).trim(), label);
      const text = await control.locator('.lab-header-label,.lab-runner-label').boundingBox();
      assert.equal(text.width > 1, width >= 900, 'labels show from 900 px; below that the name and tooltip carry them');
      assert.match(await control.getAttribute('title'), RegExp(label));
    }
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no horizontal page scrolling');
    await run(page, 'print screenshot');
    await page.screenshot({path: join(evidence, `page-${width}-${theme}.png`)});
    await page.locator('#code-runner-open').click();
    const panel = await page.locator('#code-runner-dialog').boundingBox();
    assert.ok(panel.x >= 0 && panel.x + panel.width <= width, 'the runner panel fits the viewport');
    await page.screenshot({path: join(evidence, `runner-panel-${width}-${theme}.png`)});
    await page.keyboard.press('Escape');
    await page.locator('#app-status-open').click();
    await page.locator('#app-status-dialog').waitFor();
    await page.screenshot({path: join(evidence, `app-status-${width}-${theme}.png`)});
    await page.keyboard.press('Escape');
    await context.close();
  }
});

// Manuals: a NEW component (not extracted), mounted by the demo from its configuration.
test('the demo keeps a theme that its own button stored before Settings', {skip, timeout: 60000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  const browser = await launch(t), context = await browser.newContext({colorScheme: 'light'}), page = await context.newPage();
  await context.addInitScript(() => localStorage.setItem('shell-demo-theme', 'dark'));
  await page.goto(server.url + '#one');
  await page.waitForFunction(() => document.querySelector('#settings-theme'));
  assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'dark');
  assert.equal(await page.locator('#settings-theme :checked').getAttribute('value'), 'dark');
  await context.close();
});
const manualsTools = page => page.locator('#manuals-dialog .manuals-list > li h3').allTextContents();
test('Manuals: absent without references; follows the hash route; keyboard open and dismissal; runInTerminal gets the exact command', {skip, timeout: 120000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  const browser = await launch(t), context = await browser.newContext({viewport: {width: 1280, height: 900}});
  await context.addInitScript(() => localStorage.setItem('shell-demo:code-runner-intro:1', '1'));
  const page = await context.newPage(), errors = [];page.on('pageerror', error => errors.push(error.message));

  await page.goto(server.url + '?manuals=0#one');
  await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
  assert.equal(await page.locator('#manuals-open, #manuals-dialog').count(), 0, 'no control and no panel without references');

  await page.goto(server.url + '#one');
  await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
  const open = page.locator('#manuals-open'), panel = page.locator('#manuals-dialog');
  assert.deepEqual(await page.locator('.site-nav > button').evaluateAll(nodes => nodes.map(node => node.id)),
    ['code-runner-open', 'manuals-open', 'app-status-open'], 'order: Code runner, Manuals, Settings');
  assert.equal(await open.getAttribute('aria-label'), 'Manuals');
  assert.equal(await open.getAttribute('aria-expanded'), 'false');
  assert.equal(await open.locator('svg').getAttribute('data-symbol'), 'menu_book');

  // Keyboard: focus the control, open with Enter, dismiss with Escape, focus returns.
  await open.focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('#manuals-dialog').matches(':popover-open'));
  assert.equal(await open.getAttribute('aria-expanded'), 'true');
  assert.equal(await page.evaluate(() => document.activeElement.matches('[data-manuals-close]')), true, 'focus moves into the panel');
  assert.equal(await panel.evaluate(node => node.matches(':modal')), false, 'nonmodal');
  assert.deepEqual(await manualsTools(page), ['ls', 'demo-run']);
  const lab = panel.locator('li[data-tool="demo-run"] .manuals-lab');
  assert.equal((await lab.textContent()).trim(), 'Lab implementation. Options not implemented: --trace, --profile');
  assert.equal(await panel.locator('li[data-tool="demo-run"] a').count(), 0, 'no documentation link when none is configured');
  const docs = panel.locator('li[data-tool="ls"] a');
  assert.equal(await docs.getAttribute('href'), 'https://www.gnu.org/software/coreutils/manual/html_node/ls-invocation.html');
  assert.equal(await docs.getAttribute('target'), '_blank');
  assert.equal(await panel.locator('li[data-tool="ls"] .runner-setting-note').textContent(), 'Checked against GNU coreutils 9.4');
  await page.keyboard.press('Escape');
  assert.equal(await panel.evaluate(node => node.matches(':popover-open')), false);
  assert.equal(await open.getAttribute('aria-expanded'), 'false');
  assert.equal(await focused(page), 'manuals-open', 'focus returns to the Manuals control');

  // runInTerminal is called with the exact command.
  await open.click();
  await panel.locator('li[data-tool="ls"] [data-run-command]').click();
  assert.equal(await page.locator('#terminal-log').textContent(), '$ ls --help\n');
  await panel.locator('li[data-tool="demo-run"] [data-run-command]').click();
  assert.equal(await page.locator('#terminal-log').textContent(), '$ ls --help\n$ demo-run --help\n');
  await panel.locator('[data-manuals-close]').click();
  assert.equal(await focused(page), 'manuals-open', 'Close returns focus too');

  // The panel follows the route; a lesson without references shows the empty state.
  await page.evaluate(() => { location.hash = '#two'; });
  await page.locator('h1', {hasText: 'Lesson two'}).waitFor();
  await open.click();
  assert.deepEqual(await manualsTools(page), ['sleep']);
  assert.equal(await panel.locator('li[data-tool="sleep"] [data-run-command] code').textContent(), 'man sleep');
  await page.keyboard.press('Escape');
  await page.evaluate(() => { location.hash = '#three'; });
  await page.locator('h1', {hasText: 'Lesson three'}).waitFor();
  await open.click();
  assert.equal(await manualsTools(page).then(list => list.length), 0);
  assert.equal(await panel.locator('[data-manuals-empty]').textContent(), 'This lesson has no tool references.');
  // A route change while the panel is open closes it and re-renders for the new lesson.
  await page.evaluate(() => { location.hash = '#one'; });
  await page.locator('h1', {hasText: 'Lesson one'}).waitFor();
  assert.equal(await panel.evaluate(node => node.matches(':popover-open')), false);
  await open.click();
  assert.deepEqual(await manualsTools(page), ['ls', 'demo-run']);
  await page.keyboard.press('Escape');

  // Without runInTerminal, commands are copyable text and no command is sent.
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await page.goto(server.url + '?terminal=0#one');
  await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
  await open.click();
  assert.equal(await panel.locator('[data-run-command]').count(), 0);
  assert.equal(await panel.locator('li[data-tool="ls"] code[data-command]').textContent(), 'ls --help');
  await panel.locator('li[data-tool="ls"] [data-copy-command]').click();
  await page.locator('[data-manuals-status]', {hasText: 'Copied.'}).waitFor();
  assert.equal(await page.evaluate(() => navigator.clipboard.readText()), 'ls --help');
  assert.equal(await page.locator('#terminal-log').isHidden(), true);
  assert.deepEqual(errors, []);
});

test('Manuals as a short reference: the calls of the lesson, all calls, a call with its example, and a search in a long list', {skip, timeout: 120000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  await mkdir(evidence, {recursive: true});
  const browser = await launch(t);
  for (const [width, theme] of [[360, 'light'], [1280, 'dark']]) {
    const context = await browser.newContext({viewport: {width, height: 780}, colorScheme: theme, reducedMotion: 'reduce'});
    await context.addInitScript(() => localStorage.setItem('shell-demo:code-runner-intro:1', '1'));
    const page = await context.newPage(), errors = [];page.on('pageerror', error => errors.push(error.message));
    const open = page.locator('#manuals-open'), panel = page.locator('#manuals-dialog'), names = () => panel.locator('.manuals-call > summary code').allTextContents();
    const pressed = () => panel.locator('.manuals-which button').evaluateAll(nodes => nodes.map(node => node.getAttribute('aria-pressed') === 'true'));
    await page.goto(server.url + '?manuals=calls#one');
    await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
    await open.click();
    assert.deepEqual([await names(), await pressed()], [['ls'], [true, false]]);
    assert.equal(await panel.locator('[data-manuals-search]').count(), 0, 'a short list has no search');
    await panel.locator('[data-manuals-all]').click();
    assert.deepEqual([await names(), await pressed()], [['ls', 'wc', 'sleep seconds'], [false, true]]);
    assert.deepEqual(await panel.locator('[data-manuals-list] > h3').allTextContents(), ['Look at files', 'Wait']);
    await panel.locator('[data-call=ls] summary').click();
    assert.equal(await panel.locator('[data-call=ls] pre').innerText(), 'ls -l');
    assert.equal(await panel.locator('[data-call=ls] a').getAttribute('target'), '_blank');
    assert.match(await panel.locator('[data-call=ls]').innerText(), /First used in lesson one/);
    for (const control of await panel.locator('button, a, summary').all()) if (await control.isVisible()) assert.ok((await control.boundingBox()).height >= 44, 'targets are at least 44 px high');
    const box = await panel.boundingBox();
    assert.ok(box.x >= 0 && box.x + box.width <= width && await panel.evaluate(node => node.scrollWidth <= node.clientWidth), 'the panel fits');
    await page.goto(server.url + '?manuals=calls&count=25#home');await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);await open.click();await panel.locator('[data-manuals-all]').click();
    const inside = async () => { const box = await panel.boundingBox(), {height} = page.viewportSize(); return box.y >= 0 && box.y + box.height <= height; };
    const long = await panel.boundingBox(), above = await open.boundingBox();
    assert.ok(long.y >= above.y + above.height && long.y + long.height <= 780, 'a long reference stays below the header and inside the window');
    await page.keyboard.press('Escape');
    // From the lesson's short list to all calls, and with calls opened, the panel stays inside the window.
    await page.goto(server.url + '?manuals=calls&count=25#one');await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
    for (const height of [780, 600, 375, 256]) {
      await page.setViewportSize({width, height}); await open.click(); await panel.locator('[data-manuals-here]').click(); await panel.locator('[data-manuals-all]').click();
      for (const id of ['ls', 'sleep']) await panel.locator(`[data-call=${id}] summary`).click();
      assert.ok(await inside(), `inside a window ${height} px high`);
      const room = await panel.evaluate(node => { const top = node.querySelector('.manuals-top'); return node.clientHeight - (getComputedStyle(top).position === 'sticky' ? top.offsetHeight : 0); });
      assert.ok(room >= Math.min(200, height * .5), `room for the calls at ${height} px: ${room}`);
      // Backwards by keyboard, no call is behind the part that stays.
      await panel.locator('.manuals-limits summary').focus();
      for (let i = 0; i < 12; i++) {
        await page.keyboard.press('Shift+Tab');
        const hidden = await panel.evaluate(node => { const top = node.querySelector('.manuals-top'), now = document.activeElement; if (top.contains(now) || getComputedStyle(top).position !== 'sticky') return false; return now.getBoundingClientRect().bottom <= top.getBoundingClientRect().bottom + 20; });
        assert.equal(hidden, false, `the focus shows at ${height} px`);
      }
      await page.keyboard.press('Escape');
    }
    await page.setViewportSize({width, height: 780});
    await page.evaluate(() => { document.body.style.minHeight = '3000px'; scrollTo(0, 1500); document.querySelector('#manuals-open').click(); });
    assert.ok(await inside(), 'it is in view when the header is not');
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 740, height: 300}); await page.evaluate(() => scrollTo(0, 0)); await open.click();
    assert.ok(await inside(), 'it fits a phone on its side');
    await page.keyboard.press('Escape'); await page.setViewportSize({width, height: 780});
    await page.screenshot({path: join(evidence, `manuals-calls-${width}-${theme}.png`)});
    // Another lesson starts with its own calls again. One without calls says so.
    await page.evaluate(() => { location.hash = '#three'; });
    await page.locator('h1', {hasText: 'Lesson three'}).waitFor();
    await open.click();
    assert.deepEqual([await names(), await pressed()], [[], [true, false]]);
    assert.match(await panel.locator('[data-manuals-empty]').textContent(), /uses no calls from this list/);
    assert.equal(await panel.locator('[data-manuals-here]').innerText(), 'In this chapter', 'the words can follow the page');
    // Text at twice the size on a narrow phone: Close stays inside the panel.
    if (width === 360) {
      await page.setViewportSize({width: 320, height: 640}); await page.addStyleTag({content: 'html{font-size:200%}'});
      assert.ok(await panel.evaluate(node => node.querySelector('[data-manuals-close]').getBoundingClientRect().right <= node.getBoundingClientRect().right), 'Close is inside the panel');
      await page.setViewportSize({width, height: 780});
    }

    await page.goto(server.url + '?manuals=calls&count=25#one');
    await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
    await open.focus(); await page.keyboard.press('Enter');
    assert.equal(await page.evaluate(() => document.activeElement.matches('[data-manuals-close]')), true, 'the search does not take the focus, so a phone opens no keyboard');
    const search = panel.getByLabel('Search all calls');
    await search.fill('Counts LINES');
    assert.deepEqual([await names(), await pressed()], [['wc'], [false, false]]);
    assert.equal(await panel.locator('[data-manuals-status]').textContent(), '1 call found.');
    await search.fill('directory');
    assert.deepEqual(await names(), ['ls'], 'the other words of a call count too');
    await search.fill('scanf');
    assert.deepEqual(await names(), []);
    assert.match(await panel.locator('[data-manuals-list]').innerText(), /official manuals:[^]*GNU coreutils manual/);
    assert.equal(await panel.locator('[data-manuals-status]').textContent(), 'No call found.', 'a screen reader hears it');
    await page.screenshot({path: join(evidence, `manuals-search-${width}-${theme}.png`)});
    await panel.locator('[data-manuals-here]').click();
    assert.deepEqual([await names(), await pressed(), await search.inputValue()], [['ls'], [true, false], '']);
    await page.keyboard.press('Escape');
    assert.equal(await panel.evaluate(node => node.matches(':popover-open')), false);
    assert.deepEqual(errors, []);
    await context.close();
  }
});

test('Manuals at 360 px and desktop, light and dark: panel fits; screenshots', {skip, timeout: 120000}, async t => {
  const {directory} = await demo(t), server = await serve(t);server.use(join(directory, 'a'));
  await mkdir(evidence, {recursive: true});
  const browser = await launch(t);
  for (const [width, height] of [[360, 780], [1280, 800]]) for (const theme of ['light', 'dark']) {
    const context = await browser.newContext({viewport: {width, height}, colorScheme: theme, reducedMotion: 'reduce'});
    await context.addInitScript(() => localStorage.setItem('shell-demo:code-runner-intro:1', '1'));
    const page = await context.newPage();
    await page.goto(server.url + '#one');
    await page.waitForFunction(() => !document.querySelector('#app-status-open').disabled);
    assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), theme);
    const open = page.locator('#manuals-open');
    await open.click();
    const panel = page.locator('#manuals-dialog'), box = await panel.boundingBox();
    assert.ok(box.x >= 0 && box.x + box.width <= width, 'the Manuals panel fits the viewport');
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no horizontal page scrolling');
    for (const control of await panel.locator('button, a').all()) {
      const size = await control.boundingBox();
      assert.ok(size.height >= 44, 'panel targets are at least 44 px high');
    }
    const colours = await panel.evaluate(node => [getComputedStyle(node).backgroundColor, getComputedStyle(node).color]);
    assert.notEqual(colours[0], colours[1]);
    await page.screenshot({path: join(evidence, `manuals-${width}-${theme}.png`)});
    await page.keyboard.press('Escape');
    await context.close();
  }
});

test('a lesson change during and after a quiet start opens no introduction', {skip, timeout: 60000}, async t => {
  const {directory} = await demo(t), server = await serve(t);
  server.use(join(directory, 'a'));
  const browser = await launch(t), page = await browser.newPage();
  await page.goto(server.url + '#one');
  await page.waitForFunction(() => window.shellDemoCodeRunner);
  await page.evaluate(async () => {
    const {machineBackend} = await import('./backends.mjs');
    const runner = window.shellDemoCodeRunner;
    window.built = [];
    runner.makeWorker = machineBackend(() => ({
      async boot() { await new Promise(resolve => { window.finishBoot = resolve; }); },
      preparation: {
        fingerprint: () => '0'.repeat(64),
        async build(id) { window.built.push(id); return id; },
        verify: (id, receipt) => id === receipt,
      },
      async exec({source}) { return {stdout: source}; },
      destroy() {},
    }));
    runner.prepareLesson('one');
    runner.start({quiet: true});
  });
  const intro = () => page.locator('#code-runner-intro-dialog[open]').count();
  const settled = () => page.waitForFunction(() => window.shellDemoCodeRunner.state === 'ready' && !window.shellDemoCodeRunner.busy);
  // During the start, the learner moves to another lesson; its preparation follows the start.
  await page.waitForFunction(() => window.finishBoot);
  await page.evaluate(() => window.shellDemoCodeRunner.prepareLesson('two'));
  await page.evaluate(() => window.finishBoot());
  await page.waitForFunction(() => window.built.includes('two'));
  await settled();
  assert.equal(await intro(), 0, 'not after a lesson change during the start');
  // After it, a new lesson prepares at once.
  await page.evaluate(() => window.shellDemoCodeRunner.prepareLesson('three'));
  await page.waitForFunction(() => window.built.includes('three'));
  await settled();
  assert.equal(await intro(), 0, 'not after a lesson change once ready');
  await page.locator('#run').click();
  await page.locator('#code-runner-intro-dialog').waitFor({state: 'visible'});
});

test('a lesson reports preparation in the header and queues the edited source on one machine', {skip, timeout: 60000}, async t => {
  const {directory} = await demo(t), server = await serve(t);
  server.use(join(directory, 'a'));
  const browser = await launch(t), page = await browser.newPage();
  await page.goto(server.url + '#one');
  await page.waitForFunction(() => window.shellDemoCodeRunner);
  await page.evaluate(async () => {
    const {machineBackend} = await import('./backends.mjs');
    const runner = window.shellDemoCodeRunner;
    window.calls = [];
    runner.makeWorker = machineBackend(() => ({
      async boot() { window.calls.push('boot'); },
      preparation: {
        fingerprint: () => '0'.repeat(64),
        async build(id, {stage}) {
          window.calls.push(id);
          stage('Installing the sample library…', 'starting');
          await new Promise(resolve => { window.finishInstall = resolve; });
          return id;
        },
        verify: (id, receipt) => id === receipt,
      },
      async exec({source}) { window.calls.push(source); return {stdout: source}; },
      destroy() {},
    }));
    runner.prepareLesson('sample');
  });
  assert.deepEqual(await page.evaluate(() => window.calls), []);
  await page.locator('#code-runner-open').click();
  await page.locator('[data-runner-start]').click();
  await page.waitForFunction(() => window.finishInstall);
  assert.equal(await page.locator('[data-intro-status]').textContent(), 'Installing the sample library…');
  await page.keyboard.press('Escape');
  assert.match(await page.locator('#code-runner-summary').textContent(), /Installing the sample library/);
  await page.locator('#source').fill('edited');
  await page.locator('#run').click();
  assert.deepEqual(await page.evaluate(() => window.calls), ['boot', 'sample']);
  await page.evaluate(() => window.finishInstall());
  await page.waitForFunction(() => document.querySelector('#run-output').textContent === 'edited');
  assert.deepEqual(await page.evaluate(() => window.calls), ['boot', 'sample', 'edited']);
});

test('with browser storage blocked the demo still starts, runs and opens Settings', {skip, timeout: 60000}, async t => {
  const {directory} = await demo(t), host = await serve(t);
  host.use(join(directory, 'a'));
  const browser = await launch(t), page = await browser.newPage(), errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  await page.addInitScript(() => { for (const name of ['localStorage', 'sessionStorage', 'indexedDB', 'caches'])
    Object.defineProperty(window, name, {configurable: true, get() { throw new DOMException('The operation is insecure.', 'SecurityError'); }}); });
  await page.goto(host.url);
  await page.locator('#run:not([disabled])').click();
  await page.locator('[data-intro-back]').click();
  await page.waitForFunction(() => document.querySelector('#run-output').textContent.trim());
  await page.click('#app-status-open');
  await page.locator('#settings-theme').getByRole('radio', {name: 'Dark', exact: true}).check();
  assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'dark');
  assert.deepEqual(errors, []);
});
