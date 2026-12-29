// SPDX-License-Identifier: MIT
// Browser journeys for a course on a runtime frame (runtime-frame.mjs and
// runtime-offline.mjs): a two-lesson page (fixtures/runtime) and a fake
// runtime frame that speaks the runtime frame protocol. Uses the preinstalled
// Playwright package; skips if it is missing.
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

// /course/ serves the fixture page with the shell's modules beside it, as a
// course copies them; /runtime-demo/ serves the fake runtime folder.
async function serve(t) {
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const send = (body, file) => response.writeHead(200, {'Content-Type': types[file.split('.').at(-1)] ?? 'text/plain'}).end(body);
    try {
      if (path.startsWith('/runtime-demo/') && !path.includes('..')) return send(await readFile(join(fixture, path)), path);
      if (!path.startsWith('/course/') || path.includes('..')) throw Error();
      const name = path.slice('/course/'.length) || 'index.html';
      if (name === 'runtime.json') {
        const origin = `http://127.0.0.1:${server.address().port}`;
        return send((await readFile(join(fixture, name), 'utf8')).replace('__ORIGIN__', origin), name);
      }
      try { return send(await readFile(join(fixture, name)), name); }
      catch { return send(await readFile(join(shell, 'src', name)), name); }
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());
  return `http://127.0.0.1:${server.address().port}/course/`;
}
async function open(t) {
  let browser;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  const page = await (await browser.newContext()).newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  return page;
}
// The runtime's frame, once its address has loaded and its script has run. The
// iframe is in the page a little before either, which shows on a busy machine.
async function runtimeFrame(page) {
  for (const end = Date.now() + 30_000; Date.now() < end; await page.waitForTimeout(20)) {
    const frame = page.frames().find(item => item.url().endsWith('/frame.html'));
    if (!frame) continue;
    await frame.waitForFunction(() => globalThis.holding);
    return frame;
  }
  throw new Error('the runtime frame did not load');
}
// Settings, and in it the part on Linux, which downloads nothing until asked.
async function openSettings(page) {
  await page.click('#app-status-open');
  if (!await page.isVisible('#runtime-look')) return;
  await page.click('#runtime-look');
  // Nothing else shows for a moment, for the second tap of a double tap.
  await page.waitForTimeout(800);
}
// The part on Linux before its button is pressed: the line, the button and the warning.
const firstLook = page => page.evaluate(() => ['offline-status', 'look', 'warning'].map(name => {
  const node = document.querySelector('#runtime-' + name);
  return node.checkVisibility() ? node.textContent : '';
}));
const frameCounts = async page => (await runtimeFrame(page)).evaluate(() => ({...counts}));
async function build(page) {
  await page.click('#build');
  await page.waitForFunction(() => /Finished|error/.test(document.querySelector('#build-status').textContent));
  // The runner's first-start introduction opens on the first start.
  const intro = page.locator('#code-runner-intro-dialog[open]');
  if (await intro.count()) await intro.getByRole('button', {name: 'Back to lesson'}).click();
  return page.textContent('#build-output');
}

test('lessons build through one frame that a lesson change keeps; Free memory stops it', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  assert.equal(await page.locator('iframe').count(), 0, 'no frame until the first build');
  assert.match(await build(page), /ran: cc main\.c < int main.*one \*\/\nran: \.\/program/);
  assert.equal(await page.locator('iframe.lab-runtime-frame').count(), 1);
  const frame = page.locator('iframe.lab-runtime-frame');
  assert.equal(await frame.getAttribute('aria-hidden'), 'true');
  assert.notEqual(await frame.evaluate(node => getComputedStyle(node).display), 'none');

  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  assert.match(await build(page), /two \*\//);
  assert.deepEqual(await frameCounts(page), {start: 1, stop: 0, run: 4, save: 0}, 'one start for both lessons');
  assert.equal(await page.locator('iframe').count(), 1);

  await page.click('#code-runner-open');
  await page.click('[data-runner-free]');
  await page.waitForFunction(() => /released/i.test(document.querySelector('[data-runner-status]').textContent));
  // The panel shows "released" at once; the frame's stop follows over the port.
  await (await runtimeFrame(page)).waitForFunction(() => counts.stop === 1);
  assert.equal((await frameCounts(page)).stop, 1, 'Free memory stops the runtime');
  await page.keyboard.press('Escape');
  await build(page);
  assert.equal((await frameCounts(page)).start, 2, 'the next build starts it again in the same frame');
  assert.equal(await page.locator('iframe').count(), 1);
});

test('an rc.2-shaped frame: builds run, and the runner shows the emulator memory it reports', {skip}, async t => {
  const page = await open(t);
  const url = await serve(t);
  await page.goto(url);
  await page.evaluate(() => localStorage.setItem('fake-runtime-mode', 'rc2'));
  await page.goto(url + '?rc2');
  assert.match(await build(page), /ran: \.\/program/);
  await page.click('#code-runner-open');
  await page.waitForFunction(() => /288\.0 MiB/.test(document.querySelector('[data-runner-memory]').textContent));
});

test('Linux that stops by itself while idle: the runner says so, and the next build starts it again', {skip}, async t => {
  const page = await open(t);
  const url = await serve(t);
  await page.goto(url);
  await page.evaluate(() => localStorage.setItem('fake-runtime-mode', 'crash-idle'));
  await page.goto(url + '?crash-idle');
  assert.match(await build(page), /ran: \.\/program/);
  await page.waitForFunction(() => /stopped unexpectedly/.test(document.querySelector('[data-runner-status]').textContent));
  assert.doesNotMatch(await page.textContent('[data-runner-status]'), /https?:/);
  assert.match(await build(page), /ran: \.\/program/);
  assert.equal((await frameCounts(page)).start, 2);
});

test('Settings saves the runtime on a click, with progress in the header, and removes it after a warning', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await openSettings(page);
  await page.waitForFunction(() => /not saved/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.equal(await page.textContent('#runtime-size'), 'About 320 MB.');
  // The source items beside Save (RRC-8, RRC-15).
  const items = await page.locator('#runtime-sources li').allTextContents();
  assert.ok(items.some(text => /notices/.test(text)) && items.some(text => /^Complete source for the demo system \(source\.tar\.gz\), 12 bytes/.test(text)));
  assert.ok(items.some(text => /release/.test(text)) && items.some(text => /Report/.test(text)));
  assert.match(items.at(-1), /Offline archive, 1,110,272,000 bytes\. SHA-256 3b02/);
  // The source files, and only they, sit under the contract's line.
  assert.deepEqual(await page.evaluate(() => {
    const files = document.querySelector('#runtime-source-files');
    const line = document.getElementById(files.getAttribute('aria-labelledby'));
    return [line.textContent, line.nextElementSibling === files, [...files.children].map(row => row.textContent),
      [...document.querySelector('#runtime-sources').children].map(row => row.querySelector('a').textContent)];
  }), ['Complete corresponding source for exactly this version:', true,
    ['Complete source for the demo system (source.tar.gz), 12 bytes (0.0 KB). SHA-256 4d48'],
    ['Runtime notices, licences and build instructions', 'Complete source for the demo system (source.tar.gz)', 'runtime-demo v0.0.1 release and offline archive',
      'Report missing source or a licence concern', 'Offline archive']]);
  assert.match(await page.textContent('#runtime-clearing'), /every course’s offline copy, saved and kept Linux files, and your work in every course\.$/);

  await page.click('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState === 'busy');
  await page.waitForSelector('#app-status-open .lab-header-badge[data-badge="busy"]', {state: 'attached'});
  await page.waitForFunction(() => /Saving Linux: \d+ of 30 files/.test(document.querySelector('#runtime-offline-status').textContent));
  await page.waitForFunction(() => /every file was checked/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.equal(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'saved');
  assert.equal(await page.isHidden('#runtime-progress-bar'), true);

  await page.click('#runtime-remove');
  assert.match(await page.textContent('#runtime-remove-confirmation'),
    /Your code and progress are kept\. Other courses on this site that use the same version of Linux will download it again\./);
  await page.click('#runtime-confirm-remove');
  await page.waitForFunction(() => /was removed/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.equal(await page.evaluate(() => localStorage.getItem('fake-runtime-saved')), null);

  // A save that no click started is refused by the frame, in plain words.
  await page.evaluate(() => setTimeout(() => document.querySelector('#runtime-save').click(), 6000));
  await page.waitForFunction(() => /Saving needs a click/.test(document.querySelector('#runtime-offline-status').textContent),
    null, {timeout: 15000});
  assert.equal(await page.evaluate(() => localStorage.getItem('fake-runtime-saved')), null);
});

// Each state of a save: what the learner sees, and that there is one of each.
const panel = page => page.evaluate(() => {
  const section = document.querySelector('#runtime-status'), seen = node => node.checkVisibility();
  const line = section.querySelector('#runtime-sources-line');
  return {status: section.querySelector('#runtime-offline-status').textContent, size: section.querySelector('#runtime-size').textContent,
    main: [...section.querySelectorAll('#runtime-save,#runtime-pause,#runtime-retry')].filter(seen).map(node => node.textContent + (node.disabled ? ' (off)' : '')),
    bars: [...section.querySelectorAll('progress')].filter(seen).length, tick: seen(section.querySelector('#runtime-saved-icon')),
    more: [...section.querySelectorAll('#runtime-verify,#runtime-remove')].filter(seen).map(node => node.textContent),
    said: section.innerText.split('Save Linux for offline use').length - 1,
    line: [line.open, seen(line), line.previousElementSibling.matches('.status-actions')],
    badge: document.querySelector('#app-status-open .lab-header-badge')?.dataset.badge ?? null, name: document.querySelector('#app-status-open').getAttribute('aria-label')};
});
const whole = [false, true, true];
async function savePage(t, {width = 390, scheme = 'light', storage = {}} = {}) {
  const page = await open(t);
  await page.setViewportSize({width, height: 740});
  await page.emulateMedia({colorScheme: scheme});
  await page.goto(await serve(t));
  await page.evaluate(entries => { localStorage.clear(); for (const [key, value] of Object.entries(entries)) localStorage.setItem(key, value); }, storage);
  await page.reload();
  await openSettings(page);
  return page;
}
const canSave = page => page.waitForFunction(() => { const node = document.querySelector('#runtime-save'); return !node.hidden && !node.disabled; });
const savedFiles = page => page.evaluate(() => Number(localStorage.getItem('fake-files')));

for (const width of [320, 390]) for (const scheme of ['light', 'dark'])
  test(`a save is one state at a time: not saved, saving, paused, resumed, saved, ${width} px, ${scheme}`, {skip}, async t => {
    const page = await savePage(t, {width, scheme});
    await canSave(page);
    assert.deepEqual(await panel(page), {status: 'Linux is not saved on this device. Lessons download it when they start.', size: 'About 320 MB.',
      main: ['Save Linux for offline use'], bars: 0, tick: false, more: [], said: 1, line: whole, badge: null, name: 'Settings'});

    await page.click('#runtime-save');
    await page.waitForFunction(() => /Saving Linux: [5-9] of 30/.test(document.querySelector('#runtime-offline-status').textContent));
    const saving = await panel(page);
    assert.match(saving.status, /^Saving Linux: \d+ of 30 files, about 320 MB in all\. You can close this and keep working\.$/);
    assert.deepEqual({...saving, status: ''}, {status: '', size: '', main: ['Pause saving'], bars: 1, tick: false, more: [], said: 0, line: whole,
      badge: 'busy', name: 'Settings: saving for offline use'});
    assert.equal(await page.getAttribute('#runtime-progress-bar', 'aria-label'), 'Saving Linux');
    assert.equal(await page.locator('#runtime-status label:has-text("Saving"), #runtime-status label[for="runtime-progress-bar"]').count(), 0);

    await page.click('#runtime-pause');
    await canSave(page);
    const paused = await panel(page), files = await savedFiles(page);
    assert.match(paused.status, /^Saving is paused at \d+ of 30 files\. The files already here stay\.$/);
    assert.deepEqual([paused.main, paused.bars, paused.tick, paused.badge], [['Resume saving'], 0, false, 'paused']);
    await page.waitForTimeout(400);
    assert.equal(await savedFiles(page), files, 'it has really stopped');
    // It stays paused when Settings closes and opens.
    await page.click('#app-status-close');
    await openSettings(page);
    await canSave(page);
    assert.deepEqual([(await panel(page)).status, (await panel(page)).main], [paused.status, ['Resume saving']]);

    await page.click('#runtime-save');
    await page.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 0);
    assert.ok(await page.evaluate(count => Number(localStorage.getItem('fake-files')) >= count, files), 'the files already here are used');
    // Closing Settings does not stop it, and the header shows it goes on.
    await page.click('#app-status-close');
    assert.equal((await panel(page)).badge, 'busy');
    await page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState === 'saved');
    await openSettings(page);
    // The choices show once the device is read again.
    await page.waitForSelector('#runtime-status:not([data-settling])');
    assert.deepEqual(await panel(page), {status: 'Linux is saved on this device.', size: '317 MB.', main: [], bars: 0, tick: true,
      more: ['Remove saved Linux files'], said: 0, line: whole, badge: null, name: 'Settings: Linux is saved on this device'});
    assert.equal(await page.evaluate(() => { const node = document.querySelector('#app-status-dialog'); return node.scrollWidth <= node.clientWidth; }), true);
  });

test('Save is never offered while a complete copy is here, and a call to save does nothing', {skip}, async t => {
  const page = await savePage(t, {storage: {'fake-runtime-saved': 'complete'}});
  const look = async why => { const {main, tick} = await panel(page); assert.deepEqual([main, tick], [[], true], why); };
  await panelStatus(page, /^Linux is saved on this device\.$/);
  await look('as soon as it is read');
  await page.waitForFunction(() => runtimeTest.offline.state.free !== null);
  await look('once the site has answered');
  assert.equal(await page.evaluate(() => runtimeTest.offline.save()), null);
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save'), []);
  // Nothing is wrong, so no check is offered; a course can still ask for one.
  assert.equal(await page.isHidden('#runtime-verify'), true);
  await page.evaluate(() => runtimeTest.offline.verify());
  await panelStatus(page, /checked and is complete/);
  await look('after a check');
  await page.evaluate(() => localStorage.setItem('fake-site', 'unreachable'));
  await page.reload();
  await openSettings(page);
  await panelStatus(page, /^Linux is saved on this device\.$/);
  await look('offline');
  assert.equal(await page.isHidden('#runtime-save-note'), true);
  assert.equal(await page.isVisible('#runtime-remove-shared'), true, 'what Remove does to other courses, without opening anything');
  assert.match(await page.textContent('#runtime-remove-shared'), /affects other courses on this site/);
  // Remove asks first, and only then is Save back.
  await page.evaluate(() => localStorage.removeItem('fake-site'));
  await page.click('#runtime-remove');
  await look('while it asks');
  await page.click('#runtime-cancel-remove');
  await page.click('#runtime-remove');
  await page.click('#runtime-confirm-remove');
  await panelStatus(page, /was removed/);
  assert.equal((await panel(page)).tick, false);
});

test('the spoken text and the tick stay hidden without the shell’s stylesheet, under a strict content policy', {skip}, async t => {
  const page = await open(t);
  await page.route('**/app-status.css', route => route.abort());
  await page.route('**/course/', async route => {
    const response = await route.fetch();
    await route.fulfill({response, headers: {...response.headers(), 'content-security-policy': "style-src 'self'"}});
  });
  await page.goto(await serve(t));
  await openSettings(page);
  await canSave(page);
  assert.deepEqual(await page.evaluate(() => { const box = document.querySelector('#runtime-announcement').getBoundingClientRect();
    return [box.width, box.height, document.querySelector('#runtime-saved-icon').checkVisibility()]; }), [1, 1, false]);
});

test('opening Settings sends no request, on a first visit, with Linux saved and with Linux running', {skip}, async t => {
  const page = await open(t), sent = [];
  page.on('request', request => sent.push(new URL(request.url()).pathname));
  const url = await serve(t);
  await page.goto(url);
  await page.evaluate(() => localStorage.clear());
  const part = () => page.evaluate(() => [...document.querySelectorAll('#runtime-status :is(button, summary, #runtime-offline-status)')]
    .filter(node => node.checkVisibility()).map(node => node.textContent.trim()));
  // Everything that Settings sends within a second, opened twice.
  const quiet = async when => {
    sent.length = 0;
    for (let i = 0; i < 2; i++) {
      await page.click('#app-status-open');
      await page.waitForTimeout(500);
      if (!i) await page.click('#app-status-close');
    }
    assert.deepEqual(sent, [], when);
  };
  await page.reload();
  await page.waitForLoadState('networkidle');
  await quiet('first visit');
  assert.equal(await page.locator('iframe').count(), 0, 'no frame either');
  assert.deepEqual(await part(), ['You can save Linux on this device, to use it without a connection.', 'Show details and save', 'Source and licences']);
  assert.equal(await page.isVisible('#runtime-clearing'), true, 'what clearing the site’s data removes');

  // The button loads the part, and the second click of a double click saves nothing.
  await page.dblclick('#runtime-look');
  await canSave(page);
  assert.ok(sent.some(path => path.endsWith('/frame.html')), String(sent));
  assert.equal((await frameCounts(page)).save, 0);
  await page.click('#runtime-save');
  await panelStatus(page, /every file was checked/);
  await page.click('#app-status-close');

  await page.reload();
  await page.waitForLoadState('networkidle');
  await quiet('with Linux saved');
  assert.deepEqual(await part(), ['Linux was saved on this device.', 'Show details', 'Source and licences']);
  await page.focus('#runtime-look');
  await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'runtime-offline-status');
  await panelStatus(page, /^Linux is saved on this device\./);
  await page.click('#app-status-close');
  await build(page);
  await quiet('with Linux running');
});

test('a double click or double tap on Show details changes nothing else', {skip}, async t => {
  const browserPage = await keepPage(t, KEEP_OFF);
  const url = browserPage.url();
  const phone = await browserPage.context().browser().newContext({viewport: {width: 390, height: 780}, hasTouch: true, isMobile: true});
  const touch = await phone.newPage();
  await touch.goto(url);
  await touch.evaluate(off => { localStorage.setItem('fake-runtime-mode', 'keep'); localStorage.setItem('fake-keep-state', off); }, KEEP_OFF['fake-keep-state']);
  const same = async (page, when) => {
    await page.waitForFunction(() => !document.querySelector('#runtime-status').hasAttribute('data-settling'));
    await page.waitForTimeout(150);
    assert.deepEqual(await page.evaluate(() => [document.querySelector('#runtime-keep').checked,
      document.querySelector('#runtime-sources-line').open, document.querySelector('#app-status-dialog').open]), [false, false, true], when);
    assert.deepEqual((await frameCalls(page)).filter(({cmd}) => ['save', 'keep', 'remove'].includes(cmd)), [], when);
  };
  const middle = async page => {
    const box = await page.locator('#runtime-look').boundingBox();
    return [box.x + box.width / 2, box.y + box.height / 2];
  };
  for (const [page, name] of [[browserPage, 'click'], [touch, 'tap']]) for (const gap of [40, 200, 450, 900]) for (const first of [true, false]) {
    if (first) await page.reload();
    const when = `${name}, ${gap} ms, ${first ? 'first' : 'later'} opening`;
    await page.click('#app-status-open');
    const [x, y] = await middle(page);
    if (name === 'tap') {
      await page.touchscreen.tap(x, y);
      // After the moment that nothing shows, a tap is a new one.
      if (gap < 700) {
        await page.waitForTimeout(gap);
        await page.touchscreen.tap(x, y);
      }
    } else {
      await page.mouse.click(x, y);
      await page.waitForTimeout(gap);
      await page.mouse.down({clickCount: 2});
      await page.mouse.up({clickCount: 2});
    }
    await same(page, when);
    await page.click('#app-status-close');
  }
  // Enter held down, then Enter twice.
  for (const keys of [['down', 'down', 'down', 'up'], ['down', 'up', 'down', 'up']]) {
    await browserPage.reload();
    await browserPage.click('#app-status-open');
    await browserPage.focus('#runtime-look');
    for (const key of keys) await browserPage.keyboard[key]('Enter');
    await same(browserPage, 'keyboard');
    assert.equal(await browserPage.evaluate(() => document.activeElement.id), 'runtime-offline-status');
  }
  // One click on the checkbox still works, by its words too.
  await browserPage.click('.runtime-keep');
  await browserPage.waitForFunction(() => JSON.parse(localStorage.getItem('fake-keep-state'))?.keep === true);
});

test('the focus stays in Settings when a save carries on while it is on Show details', {skip}, async t => {
  const page = await keepPage(t, {'fake-runtime-saved': 'partial', 'fake-keep-state': JSON.stringify({chosen: ['gdb']}),
    'runtime-test:runtime:saving': JSON.stringify({version: 'v0.0.1', sets: ['gdb'], bytes: 140_000_000})});
  await page.evaluate(() => { document.querySelector('#app-status-dialog').showModal(); document.querySelector('#runtime-look').focus(); });
  assert.equal(await page.evaluate(() => document.activeElement.id), 'runtime-look');
  await page.waitForFunction(() => !document.querySelector('#runtime-status').hasAttribute('data-unasked'));
  assert.equal(await page.evaluate(() => document.activeElement.id), 'runtime-offline-status');
});

test('Pause stops the save and not Linux', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  assert.match(await build(page), /ran: \.\/program/);
  await openSettings(page);
  await canSave(page);
  await page.dblclick('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 2);
  assert.deepEqual((await panel(page)).main, ['Pause saving'], 'a double click does not pause it');
  await page.click('#runtime-pause');
  await panelStatus(page, /^Saving is paused/);
  await page.click('#app-status-close');
  assert.match(await build(page), /ran: \.\/program/);
  assert.deepEqual([(await frameCounts(page)).start, (await frameCounts(page)).stop], [1, 0], 'the same Linux goes on');
});

test('opening Settings opens no second frame while nothing is kept, and a save still has Pause', {skip}, async t => {
  const none = {'fake-keep-state': JSON.stringify({kept: 0, others: false})};
  const frames = page => page.locator('iframe').count();
  const page = await keepPage(t, none);
  await openSettings(page);
  await canSave(page);
  assert.equal(await frames(page), 1, 'the worker of v0.2.0-rc.2 fetches 260 files for a second one');
  await page.click('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 2);
  assert.deepEqual((await panel(page)).main, ['Pause saving']);
  await page.click('#runtime-pause');
  await panelStatus(page, /^Saving is paused at \d+ of 30 files/);
  await page.click('#runtime-save');
  await panelStatus(page, /every file was checked/);

  // Linux started during the save must go on, so Pause goes away.
  const other = await keepPage(t, none);
  await openSettings(other);
  await canSave(other);
  await other.click('#runtime-save');
  await other.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 2);
  await other.evaluate(() => document.querySelector('#build').click());
  await other.waitForFunction(() => document.querySelector('#runtime-pause').hidden && document.querySelector('#runtime-progress-bar').value > 3);
  await panelStatus(other, /every file was checked/);
  await other.waitForFunction(() => /Finished/.test(document.querySelector('#build-status').textContent));

  // With the keyboard, Pause is there at once, before the first file, and has the focus.
  const keys = await keepPage(t, {...none, 'fake-hold': 'save-files'});
  await openSettings(keys);
  await canSave(keys);
  await keys.focus('#runtime-save');
  await keys.keyboard.press('Enter');
  await panelStatus(keys, /^Saving Linux/);
  assert.equal(await keys.evaluate(() => document.activeElement.id), 'runtime-pause');
  await keys.keyboard.press('Enter');
  await panelStatus(keys, /^Saving is paused\./);

  // No Linux runs after a start that failed, so Pause comes back.
  const broken = await keepPage(t, {...none, 'fake-break': 'start'});
  await openSettings(broken);
  await canSave(broken);
  await broken.click('#runtime-save');
  await broken.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 2);
  await broken.evaluate(() => document.querySelector('#build').click());
  await broken.waitForFunction(() => /could not start/.test(document.querySelector('#build-output').textContent + document.querySelector('#build-status').textContent));
  const at = await broken.evaluate(() => document.querySelector('#runtime-progress-bar').value);
  await broken.waitForFunction(at => document.querySelector('#runtime-progress-bar').value > at, at);
  assert.equal(await broken.evaluate(() => document.querySelector('#runtime-pause').hidden), false);

  // Files are kept already, or the version says what it can do: nothing to spare.
  for (const setup of [{}, {...none, 'fake-features': '1'}]) {
    const ready = await keepPage(t, setup);
    await openSettings(ready);
    await canSave(ready);
    assert.equal(await frames(ready), 2, JSON.stringify(setup));
  }
});

test('a save that fails, fills the device, stalls or has no connection says so once, with one way on', {skip}, async t => {
  const page = await savePage(t);
  const press = async fault => {
    await page.evaluate(value => localStorage.setItem('fake-save', value), fault);
    await canSave(page);
    await page.click('#runtime-save');
  };
  await press('failed');
  await panelStatus(page, /^Saving stopped: 2 files could not be saved\. Save again to finish; the files already here stay\.$/);
  let seen = await panel(page);
  assert.deepEqual([seen.main, seen.bars, seen.tick, seen.badge], [['Save again to finish'], 0, false, null]);
  await page.evaluate(() => localStorage.removeItem('fake-files'));
  await press('quota');
  await panelStatus(page, /^Offline download stopped: not enough storage on this device\. Free some space, then save again\.$/);
  seen = await panel(page);
  assert.deepEqual([seen.main, seen.bars, seen.tick], [['Save again to finish'], 0, false]);
  // Nothing arrives: the size stays beside the reason, and the learner can still pause.
  await page.evaluate(() => { localStorage.setItem('fake-save', 'stall'); localStorage.setItem('test-wait', '1'); });
  await page.reload();
  await openSettings(page);
  await canSave(page);
  await page.click('#runtime-save');
  await panelStatus(page, /^Saving Linux, about 320 MB in all\. No file has finished for a while\./);
  await page.click('#runtime-pause');
  await panelStatus(page, /^Saving is paused\./);
  // Part way: the count stays too, and goes on when a file arrives.
  await page.evaluate(() => { localStorage.setItem('fake-save', 'stall-later'); localStorage.setItem('fake-files', '0'); });
  await page.click('#runtime-save');
  await panelStatus(page, /^Saving Linux: 12 of 30 files, about 320 MB in all\. No file has finished for a while\./);
  assert.deepEqual((await panel(page)).main, ['Pause saving']);
  await panelStatus(page, /^Saving Linux: 1[3-9] of 30 files, about 320 MB in all\. You can close this and keep working\.$/);
  await panelStatus(page, /every file was checked/);
  await page.evaluate(() => { localStorage.removeItem('test-wait'); localStorage.setItem('fake-runtime-saved', 'partial'); });
  await page.reload();
  await openSettings(page);
  await press('stall');
  await page.waitForSelector('#runtime-pause:not([hidden])');
  assert.deepEqual([(await panel(page)).main, (await panel(page)).status], [['Pause saving'], 'Saving Linux…']);
  await page.click('#runtime-pause');
  await panelStatus(page, /^Saving is paused\. The files already here stay\.$/);
  // No connection: the reason and Try again, and no greyed Save beside it.
  await page.evaluate(() => { localStorage.removeItem('fake-save'); localStorage.setItem('fake-site', 'unreachable'); });
  await page.reload();
  await openSettings(page);
  await page.waitForSelector('#runtime-retry:not([hidden])');
  seen = await panel(page);
  assert.deepEqual(seen.main, ['Try again']);
  assert.equal(await page.textContent('#runtime-save-note'), 'The site could not be reached, so saving is off.');
  await page.evaluate(() => localStorage.removeItem('fake-site'));
  await page.click('#runtime-retry');
  await canSave(page);
});

for (const colorScheme of ['light', 'dark'])
  test(`Source and licences stands beside Build and run at every width and pushes nothing down, ${colorScheme}`, {skip}, async t => {
    const page = await open(t);
    await page.emulateMedia({colorScheme});
    await page.goto(await serve(t));
    for (const width of [320, 360, 390, 600, 820, 1280]) {
      await page.setViewportSize({width, height: 740});
      const seen = await page.evaluate(() => {
        const link = document.querySelector('#run-source-link'), run = document.querySelector('#build'), output = document.querySelector('#build-status');
        const box = link.getBoundingClientRect(), button = run.getBoundingClientRect();
        const tops = () => [run, output].map(node => Math.round(node.getBoundingClientRect().top));
        const range = document.createRange(), withLink = tops();
        range.selectNodeContents(link);
        link.hidden = true; link.style.display = 'none';
        const without = tops();
        link.hidden = false; link.style.display = '';
        return {shown: link.checkVisibility(), text: link.textContent, height: box.height >= 44, wide: box.width >= 44,
          row: Math.abs(box.top + box.height / 2 - button.top - button.height / 2) < 2 && box.left >= button.right,
          uncut: range.getBoundingClientRect().height <= box.height && range.getBoundingClientRect().right <= box.right + 1,
          moved: withLink.map((top, i) => top - without[i]), overflow: document.documentElement.scrollWidth > innerWidth,
          inHeader: document.querySelectorAll('header a[data-source-link]').length};
      });
      assert.deepEqual(seen, {shown: true, text: 'Source and licences', height: true, wide: true, row: true, uncut: true,
        moved: [0, 0], overflow: false, inHeader: 0}, `${width} px`);
    }
  });

test('the link beside Build and run works while a program runs, by keyboard, and moves with the button', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  // As in a lesson in steps: the row goes on to the next step.
  await page.evaluate(() => { const step = document.createElement('div'); step.id = 'step-2'; document.querySelector('#build-output').before(step); step.append(document.querySelector('.run-row')); });
  assert.equal(await page.locator('#step-2 #build + #run-source-link').isVisible(), true);
  await page.evaluate(() => localStorage.setItem('fake-hold', 'run'));
  await page.click('#build');
  await page.click('[data-intro-back]');
  await page.waitForFunction(() => globalThis.fakeRuntime?.held.length === 1);
  await page.focus('#build');
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'run-source-link', 'it follows the button');
  await page.keyboard.press('Enter');
  assert.deepEqual(await page.evaluate(() => [document.querySelector('.source-details').open, document.activeElement.id,
    document.querySelector('h1').textContent, runtimeTestCodeRunner.job !== null]), [true, 'source-and-licences', 'Lesson one', true]);
  await page.evaluate(() => { localStorage.removeItem('fake-hold'); fakeRuntime.held.shift()(); });
  await page.waitForFunction(() => document.querySelector('#build-status').textContent === 'Finished.');
});

test('a header link, the older place, still opens the collapsed source block', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t) + '?header-link');
  assert.equal(await page.evaluate(() => document.querySelector('.source-details').open), false);
  // The header link wears the controls' icon and label and stays a plain link
  // whose accessible name is its visible text.
  assert.deepEqual(await page.evaluate(() => {
    const link = document.querySelector('#header-source-link');
    return [link.tagName, link.getAttribute('href'), link.getAttribute('aria-label'), link.textContent.trim(),
      link.querySelector(':scope > .lab-header-visual svg')?.dataset.symbol,
      link.querySelector(':scope > .lab-header-visual').getAttribute('aria-hidden'),
      link.querySelector(':scope > [data-header-label]').textContent, link.dataset.headerAction];
  }), ['A', '#source-and-licences', null, 'Source and licences', 'license', 'true', 'Source and licences', 'sources']);
  await page.click('#header-source-link');
  assert.equal(await page.evaluate(() => document.querySelector('.source-details').open), true);
  assert.equal(await page.evaluate(() => document.activeElement.id), 'source-and-licences');
  assert.match(await page.textContent('h1'), /Lesson one/, 'the lesson does not change');
});

for (const [width, height] of [[320, 740], [390, 740]]) for (const colorScheme of ['light', 'dark'])
  test(`in Settings the source items are one closed line under Save, ${width} px, ${colorScheme}`, {skip}, async t => {
    const page = await open(t);
    await page.emulateMedia({colorScheme});
    await page.setViewportSize({width, height});
    await page.goto(await serve(t));
    await openSettings(page);
    await page.waitForFunction(() => /not saved/.test(document.querySelector('#runtime-offline-status').textContent));
    await page.waitForSelector('#app-status-dialog section:not([data-settling]) #runtime-sources-line');
    // In view with Save, right under it, in no other closed or hidden element.
    assert.deepEqual(await page.evaluate(() => {
      const dialog = document.querySelector('#app-status-dialog'), line = document.querySelector('#runtime-sources-line');
      const summary = line.querySelector('summary'), save = document.querySelector('#runtime-save');
      summary.scrollIntoView({block: 'nearest'});
      const [row, button] = [summary, save].map(node => node.getBoundingClientRect()), at = document.elementFromPoint(row.left + 30, row.top + row.height / 2);
      return {text: summary.textContent, open: line.open, seen: summary.contains(at), under: row.top - button.bottom < 16 && row.top >= button.bottom,
        tall: row.height >= 44, outer: Boolean(line.parentElement.closest('details,[hidden]')), wide: dialog.scrollWidth <= dialog.clientWidth};
    }), {text: 'Source and licences', open: false, seen: true, under: true, tall: true, outer: false, wide: true});
    // All of it is in the page while closed: every link of the block, in the
    // same words as the first-start introduction, and the offline archive.
    const [block, intro, panel] = await page.evaluate(() => ['.runtime-sources a', '[data-intro-sources] a', '#runtime-sources a']
      .map(selector => [...document.querySelectorAll(selector)].map(link => [link.href, link.textContent])));
    assert.deepEqual(panel.map(([href]) => href).slice(0, -1), block.map(([href]) => href));
    assert.deepEqual(panel.slice(0, -1).map(([, words]) => words), intro.map(([, words]) => words));
    // By keyboard, in place: Settings stays open and the page does not move.
    await page.focus('#runtime-sources-line summary');
    await page.keyboard.press('Enter');
    assert.equal(await page.isVisible('#runtime-sources a >> nth=-1'), true);
    assert.deepEqual(await page.evaluate(() => { const dialog = document.querySelector('#app-status-dialog');
      return [dialog.open, dialog.scrollWidth <= dialog.clientWidth, document.querySelector('.source-details').open]; }), [true, true, false]);
  });

test('the theme, a compiler choice and the offline part fit one phone screen, with no box in the box', {skip}, async t => {
  const page = await open(t);
  await page.setViewportSize({width: 390, height: 740});
  await page.goto(await serve(t) + '?compiler');
  // A course's own style for sections, as C Foundry has.
  await page.addStyleTag({content: 'section{border:1px solid;background:#888;padding:1rem;border-radius:1rem}'});
  await openSettings(page);
  await page.waitForFunction(() => /not saved/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.deepEqual(await page.evaluate(() => {
    const dialog = document.querySelector('#app-status-dialog'), style = getComputedStyle(document.querySelector('#runtime-status'));
    return {fits: dialog.scrollHeight <= dialog.clientHeight, sides: style.borderLeftWidth, inside: style.paddingLeft, round: style.borderTopLeftRadius};
  }), {fits: true, sides: '0px', inside: '0px', round: '0px'});
  assert.equal(await page.evaluate(() => document.querySelector('#runtime-size').parentElement === document.querySelector('#runtime-offline-status').parentElement), true,
    'the state and the size are one line');
});

test('failures reach the learner in plain words, with no addresses', {skip}, async t => {
  const page = await open(t);
  const url = await serve(t);
  await page.goto(url);
  for (const [mode, expected] of [['withdrawn', /This version of Linux was withdrawn, so it cannot start/],
    ['crash', /Linux stopped unexpectedly/], ['damaged', /The Linux files on this device are damaged/],
    ['crash-event', /Linux needs a file that is not saved on this device/]]) {
    await page.evaluate(value => localStorage.setItem('fake-runtime-mode', value), mode);
    await page.goto(url + '?' + mode);
    const output = await build(page);
    assert.match(output, expected, mode);
    assert.doesNotMatch(output, /https?:|\.mjs|usr\/lib/, mode);
    if (mode === 'withdrawn') {
      // What the start found out shows before the button, also after the details were open.
      for (let i = 0; i < 2; i++) {
        await page.click('#app-status-open');
        assert.deepEqual(await firstLook(page), ['', 'Show details',
          'This version of Linux was withdrawn: a rights claim. It will not start. No update is available yet. Report a concern']);
        await page.click('#runtime-look');
        await page.waitForSelector('#runtime-keep-rows, #runtime-status:not([data-settling])', {state: 'attached'});
        await page.keyboard.press('Escape');
      }
      await openSettings(page);
      await page.waitForSelector('#runtime-warning:not([hidden])');
      assert.equal(await page.isDisabled('#runtime-save'), true, 'no Save for a withdrawn version');
      await page.keyboard.press('Escape');
    }
    if (mode === 'damaged') {
      // The copy reads as saved until the start finds it damaged.
      await page.evaluate(() => localStorage.setItem('fake-runtime-saved', 'complete'));
      await page.click('#app-status-open');
      const damaged = 'The Linux files on this device are damaged. Save Linux again to repair them.';
      assert.deepEqual(await firstLook(page), [damaged, 'Show details and save', '']);
      await page.click('#runtime-look');
      await page.waitForFunction(() => !document.querySelector('#runtime-save').hidden && !document.querySelector('[data-settling]'));
      assert.equal(await page.textContent('#runtime-offline-status'), damaged);
      assert.equal(await page.textContent('#runtime-save'), 'Save again to finish');
      // Once they are removed, nothing is damaged any more, also when Settings opens again.
      await page.click('#runtime-remove');
      await page.click('#runtime-confirm-remove');
      await panelStatus(page, /was removed/);
      await page.click('#app-status-close');
      await page.click('#app-status-open');
      assert.deepEqual(await firstLook(page), ['You can save Linux on this device, to use it without a connection.', 'Show details and save', '']);
      await page.click('#runtime-look');
      await panelStatus(page, /^Linux is not saved on this device/);
      await page.keyboard.press('Escape');
      await page.evaluate(() => localStorage.removeItem('fake-runtime-saved'));
    }
  }
  // A file that does not arrive while the device says it is online (v0.2.0-rc.3).
  await page.evaluate(() => { localStorage.setItem('fake-runtime-mode', 'keep'); localStorage.setItem('fake-code', 'run=network'); });
  await page.goto(url + '?network-run');
  assert.match(await build(page), /Linux needs a file that did not arrive, so it had to stop\. Check your connection/);
  await page.evaluate(() => localStorage.setItem('fake-code', 'save=network'));
  await openSettings(page);
  await page.waitForFunction(() => { const save = document.querySelector('#runtime-save'); return save && !save.hidden && !save.disabled; });
  await page.click('#runtime-save');
  await page.waitForFunction(() => /^The save did not start, because the site did not answer\. Check your connection/
    .test(document.querySelector('#runtime-offline-status').textContent));
  await page.keyboard.press('Escape');
  await page.evaluate(() => localStorage.setItem('fake-code', 'start=network'));
  await page.goto(url + '?network-start');
  const failed = await build(page);
  assert.match(failed, /Linux could not start, because a file it needs did not arrive\. Check your connection, then try again\./);
  assert.doesNotMatch(failed, /https?:|usr\/lib/);
  await page.evaluate(() => localStorage.removeItem('fake-code'));
  await page.evaluate(() => localStorage.setItem('fake-runtime-mode', 'suspended'));
  await page.goto(url + '?suspended');
  await build(page);
  await page.click('#app-status-open');
  assert.deepEqual(await firstLook(page), ['', 'Show details', 'This version of Linux is suspended: a source file is missing. ' +
    'It still runs. It cannot be saved for offline use. Report a concern']);
  await page.click('#runtime-look');
  await page.waitForSelector('#runtime-warning:not([hidden])');
  assert.match(await page.textContent('#runtime-warning'), /suspended: a source file is missing\. It still runs\. It cannot be saved for offline use\. Report a concern/);
  assert.match(await page.getAttribute('#runtime-warning a', 'href'), /\/course\/report$/);
});

test('the runtime panel escapes its text, needs its source items, and shows what the copy and status allow', {skip}, async t => {
  const page = await open(t);
  await page.goto((await serve(t)) + 'harness.html');
  await page.waitForFunction(() => globalThis.harness);

  // Text from options and the page is shown as text, never as markup.
  assert.deepEqual(await page.evaluate(() => {
    const {api} = harness.mount('escaped', {label: '<b id="inj1">x</b>',
      archive: {url: '"><b id="inj2">', size: 1, sha256: '<b id="inj3">'}, text: {title: '<b id="inj4">'}});
    return [document.querySelectorAll('[id^="inj"]').length, api.section.querySelector('#runtime-name').textContent,
      api.section.querySelector('h3').textContent, api.section.querySelector('#runtime-sources li:last-child code').textContent];
  }), [0, '<b id="inj1">x</b>', '<b id="inj4">', '<b id="inj3">']);

  // No source links on the page: no Save (RRC-8).
  assert.match(await page.evaluate(() => {
    try { harness.mount('nolinks', {sources: '.not-on-this-page'}); return 'mounted'; } catch (error) { return error.message; }
  }), /runtime source links \(\.not-on-this-page\) are missing/);

  // Verify that finds a damaged file turns a complete copy into one to finish.
  assert.deepEqual(await page.evaluate(async () => {
    const {api} = harness.mount('verify', {runtime: {saved: 'complete', verify: {complete: false, missing: [], damaged: ['a']}}});
    await api.refresh();
    const before = api.section.querySelector('#runtime-offline-status').textContent;
    await api.verify();
    return [before, api.state.saved, api.section.querySelector('#runtime-save').textContent,
      api.section.querySelector('#runtime-offline-status').textContent];
  }), ['Linux is saved on this device.', 'partial', 'Save again to finish',
    '1 saved Linux file is missing or damaged. Save again to repair the copy.']);

  // A start refused as damaged: the saved copy reads as incomplete, at once
  // and when the panel next reads the frame, until a save completes.
  assert.deepEqual(await page.evaluate(async () => {
    const {api, fake} = harness.mount('damaged', {runtime: {saved: 'complete'}});
    await api.refresh();
    const before = api.section.querySelector('#runtime-save').textContent;
    fake.damaged = true;
    fake.emit({event: 'damaged'});
    const live = [api.section.querySelector('#runtime-offline-status').textContent, api.section.querySelector('#runtime-save').textContent];
    await api.refresh();
    const again = api.state.saved;
    fake.damaged = false;
    await api.save();
    return [before, ...live, again, api.state.saved];
  }), ['Save Linux for offline use', 'The Linux files on this device are damaged. Save Linux again to repair them.',
    'Save again to finish', 'partial', 'complete']);

  // Without a course stop, the frame's own stop still comes before Remove.
  // The add-on titles go to the frame, for its failure messages.
  assert.deepEqual(await page.evaluate(async () => {
    const {api, fake} = harness.mount('remove', {runtime: {saved: 'complete'}});
    await api.refresh();
    await api.remove();
    const size = bytes => ({title: 'Title ' + bytes, files: 1, bytes, kept: {files: 0, bytes: 0}, saved: false});
    const titled = harness.mount('titles', {runtime: {usage: {saved: 'none', kept: {files: 0, bytes: 0},
      total: {files: 2, bytes: 3}, keep: true, chosen: null, sets: {core: size(1), gdb: size(2)}, others: []}}});
    await titled.api.refresh();
    return [fake.calls.filter(cmd => ['stop', 'remove'].includes(cmd)), titled.fake.setTitles];
  }), [['stop', 'remove'], {core: 'Title 1', gdb: 'Title 2'}]);

  // A frame that reports no sizes, on a page that gives none: Save is off,
  // with no Try again that could not help, and the author is told once.
  assert.deepEqual(await page.evaluate(async () => {
    const warnings = [], warn = console.warn;
    console.warn = (...args) => warnings.push(args.join(' '));
    const {api, fake} = harness.mount('unsized', {bytes: null});
    const $ = id => api.section.querySelector('#' + id);
    await api.refresh();
    await api.refresh();
    await api.save();
    console.warn = warn;
    return [$('runtime-save').disabled, $('runtime-retry').hidden, $('runtime-size').textContent, $('runtime-save-note').textContent,
      fake.calls.includes('save'), warnings.length, /Pass bytes/.test(warnings[0])];
  }), [true, true, '', 'This course does not say how large the download is, so saving is off.', false, 1, true]);

  // A save or a check that fails does not say that Linux stopped.
  assert.deepEqual(await page.evaluate(async () => {
    const {api} = harness.mount('fails', {runtime: {fails: ['save', 'verify']}});
    const said = () => api.section.querySelector('#runtime-offline-status').textContent;
    await api.refresh();
    await api.save();
    const save = said();
    await api.verify();
    return [save, said()];
  }), ['Saving stopped. Save again to finish; the files already here stay.', 'That did not work. Try again.']);

  // Save is off when the site's status warns: the frame would refuse it.
  assert.deepEqual(await page.evaluate(async () => {
    const result = [];
    for (const [name, entry] of [['hosted', {state: 'hosted'}], ['withdrawn', {state: 'retired', withdrawn: true, notice: 'a claim'}],
      ['suspended', {state: 'suspended', reason: 'a source file is missing'}], ['retired', {state: 'retired', superseded: true}]]) {
      const {api} = harness.mount('status-' + name, {runtime: {entry}});
      await api.refresh();
      result.push([name, api.section.querySelector('#runtime-save').disabled,
        /cannot be saved/.test(api.section.querySelector('#runtime-warning').textContent)]);
    }
    return result;
  }), [['hosted', false, false], ['withdrawn', true, false], ['suspended', true, true], ['retired', true, true]]);

  // A save of 1,216 files: the line and the bar show the same count, and a
  // screen reader hears about a dozen lines, not one for each file.
  const announced = await page.evaluate(async () => {
    const {api} = harness.mount('progress', {runtime: {total: 1216}});
    await api.refresh();
    const status = api.section.querySelector('#runtime-offline-status');
    const texts = [], region = api.section.querySelector('#runtime-announcement');
    const observer = new MutationObserver(() => texts.push(region.textContent));
    observer.observe(region, {childList: true, characterData: true, subtree: true});
    const bar = api.section.querySelector('#runtime-progress-bar');
    let most = 0, last = '', apart = 0;
    const watcher = new MutationObserver(() => {
      if (!/ of /.test(status.textContent)) return;
      most = Math.max(most, bar.value);
      last = status.textContent;
      if (!last.includes(`: ${bar.value.toLocaleString('en')} of `)) apart++;
    });
    watcher.observe(status, {childList: true, characterData: true, subtree: true});
    await api.save();
    await new Promise(resolve => setTimeout(resolve, 0));
    observer.disconnect();
    watcher.disconnect();
    return {texts, most, last, apart};
  });
  assert.equal(announced.most, 1216);
  assert.equal(announced.last, 'Saving Linux: 1,216 of 1,216 files, about 320 MB in all. You can close this and keep working.');
  assert.equal(announced.apart, 0, 'one count');
  assert.ok(announced.texts.length >= 10 && announced.texts.length <= 16, String(announced.texts.length));
  assert.equal(announced.texts.at(-1), 'Linux is saved on this device, and every file was checked.');

  // On a 320 px phone the open source list wraps inside Settings and its
  // line is a full-size target.
  await page.setViewportSize({width: 320, height: 640});
  assert.deepEqual(await page.evaluate(() => {
    const dialog = document.querySelector('#progress');
    dialog.showModal();
    const line = dialog.querySelector('#runtime-sources-line');
    line.open = true;
    return [dialog.scrollWidth <= dialog.clientWidth, line.querySelector('summary').getBoundingClientRect().height >= 44];
  }), [true, true]);
});

// Keep as you go (runtime-linux v0.2.0-rc.2 and later): the fake frame's
// "keep" mode answers usage, keep and sets, and has an earlier version's
// cache. calls lists the commands it received, with whether Linux ran.
async function keepPage(t, setup = {}) {
  const page = await open(t);
  const url = await serve(t);
  await page.goto(url);
  await page.evaluate(entries => {
    localStorage.clear();
    localStorage.setItem('fake-runtime-mode', 'keep');
    for (const [name, value] of Object.entries(entries)) localStorage.setItem(name, value);
  }, setup);
  await page.goto(url + '?keep');
  return page;
}
// A learner who turned keeping off at an earlier visit: only then is there a box for it.
const KEEP_OFF = {'fake-keep-state': JSON.stringify({keep: false})};
// The course saved v0.0.0 for its learner, and has moved on to v0.0.1.
const EARLIER = {'runtime-test:runtime:saved': JSON.stringify({version: 'v0.0.0', label: 'runtime-demo v0.0.0'})};
const frameCalls = async page => (await runtimeFrame(page)).evaluate(() => calls);
const offerText = page => page.textContent('.runtime-offer');

test('keep as you go in Settings: what is kept, core first, an add-on and an older version that was saved', {skip}, async t => {
  const page = await keepPage(t, EARLIER);
  assert.match(await build(page), /ran: \.\/program/);
  await openSettings(page);
  await page.waitForSelector('#runtime-keep-rows:not([hidden])');
  assert.equal(await page.isHidden('.runtime-keep'), true, 'files are kept without a question');
  assert.equal(await page.textContent('#runtime-kept'),
    'Linux files kept from your visits: 30 MB. They let Linux start without downloading again.');
  assert.equal(await page.textContent('#runtime-size'), 'About 70 MB more to save.');
  assert.match(await page.textContent('#runtime-offline-status'), /not saved/, 'kept files are never called saved');
  // The source line, by Save and above the add-ons' buttons, covers both. The
  // exact version is inside it and nowhere else in the panel.
  assert.equal(await page.evaluate(() => { const at = id => document.getElementById(id).getBoundingClientRect().top;
    return at('runtime-save') < at('runtime-sources-line') && at('runtime-sources-line') < at('runtime-sets'); }), true);
  assert.equal(await page.isVisible('#runtime-name'), false);
  assert.doesNotMatch(await page.innerText('#app-status-dialog'), /v0\.0\.1/);
  await page.click('#runtime-sources-line>summary');
  assert.equal(await page.isVisible('#runtime-name'), true);
  assert.match(await page.textContent('#runtime-name'), /v0\.0\.1/);
  await page.click('#runtime-sources-line>summary');
  assert.equal(await page.textContent('#runtime-sets-left'), 'Add-on tools are not included.');
  // The fold holds the add-ons and no more: what a save does, Remove and older
  // versions stay outside every closed line, and the source line is above it.
  assert.deepEqual(await page.evaluate(() => {
    const fold = document.querySelector('#runtime-sets'), after = id => Boolean(document.getElementById(id).compareDocumentPosition(fold) & Node.DOCUMENT_POSITION_FOLLOWING);
    return {inside: ['runtime-offline-status', 'runtime-size', 'runtime-progress-bar', 'runtime-save', 'runtime-pause', 'runtime-sources-line',
      'runtime-others', 'runtime-remove', 'runtime-remove-shared', 'runtime-kept'].filter(id => document.getElementById(id).parentElement.closest('details')),
      folds: [fold.querySelectorAll('details').length, Boolean(fold.parentElement.closest('details'))], above: after('runtime-sources-line')};
  }), {inside: [], folds: [0, false], above: true});
  // The add-ons are behind one closed line, which says what is there.
  const addons = () => page.evaluate(() => { const seen = node => node.checkVisibility();
    const box = document.querySelector('#runtime-sets');
    return [box.open, seen(box.querySelector('ul')), box.querySelector('#runtime-sets-title').textContent,
      box.querySelector('#runtime-sets-state').textContent]; });
  assert.deepEqual(await addons(), [false, false, 'Add-on tools: GDB and Python 3.11', '']);
  assert.equal(await page.evaluate(() => document.querySelector('#runtime-sources-line').closest('#runtime-sets')), null);
  await page.focus('#runtime-sets summary');
  await page.keyboard.press('Enter');
  assert.equal((await addons())[1], true, 'opens by keyboard');
  assert.deepEqual(await page.locator('#runtime-set-list li').allTextContents(),
    ['GDB and Python 3.11: downloads about 110 MB, with the Linux files it needs. SaveSource and licences']);
  // Each add-on's own source link opens the panel's list, and stays in the panel.
  await page.focus('#runtime-set-list a');
  await page.keyboard.press('Enter');
  assert.deepEqual(await page.evaluate(() => [document.querySelector('#runtime-sources-line').open,
    document.activeElement === document.querySelector('#runtime-sources-line summary'), document.querySelector('#app-status-dialog').open,
    location.hash]), [true, true, true, '']);
  assert.deepEqual(await page.locator('#runtime-other-list > li > span').allTextContents(),
    ['Linux v0.0.0: 50 MB. This course does not use it. Other courses on this site may. '], 'another runtime\'s cache is not listed');

  // The fake runtime holds each save until the test has seen what the panel says.
  await page.evaluate(() => localStorage.setItem('fake-hold', 'save-files'));
  const letGo = async () => {
    await page.waitForFunction(() => fakeRuntime.held.length === 1);
    await page.evaluate(() => fakeRuntime.held.shift()());
  };
  // Save saves the core set first (save rule 10), so no add-on says Saving.
  await page.click('#runtime-save');
  await page.waitForSelector('#runtime-progress-bar:not([hidden])');
  assert.equal((await addons())[3], '');
  await letGo();
  await page.waitForFunction(() => /every file was checked/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save').map(call => call.args), [{sets: []}]);
  assert.equal(await page.textContent('#runtime-size'), '100 MB.');
  assert.equal(await page.isHidden('#runtime-save'), true, 'nothing left to save');
  assert.equal(await page.isVisible('#runtime-persist'), true, 'persistent storage was refused');
  assert.equal(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'saved');

  assert.equal(await page.isHidden('#runtime-kept'), true, 'the saved size is stated once');

  // An add-on, from its own button, which now brings only its own files.
  assert.match(await page.textContent('#runtime-set-list'), /GDB and Python 3\.11: downloads about 40 MB\. Save/);
  await page.click('#runtime-set-list button');
  await page.waitForFunction(() => document.querySelector('#runtime-sets-state').textContent === 'Saving: GDB and Python 3.11.');
  await letGo();
  await page.waitForFunction(() => /: saved\./.test(document.querySelector('#runtime-set-list').textContent));
  assert.equal(await page.textContent('#runtime-sets-left'), '');
  await page.click('#runtime-sets summary');
  assert.deepEqual(await addons(), [false, false, 'Add-on tools: GDB and Python 3.11', 'Saved: GDB and Python 3.11.'],
    'the closed line still says so');
  assert.equal(await page.locator('#runtime-set-list a').count(), 1, 'a saved add-on keeps its source link');
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save').at(-1).args, {sets: ['gdb']});
});

test('a learner who saved an older version can still remove it by hand, after a question', {skip}, async t => {
  const page = await keepPage(t, EARLIER);
  await openSettings(page);
  await page.waitForSelector('#runtime-others:not([hidden])');
  await page.click('[data-other-remove="v0.0.0"]');
  assert.match(await page.textContent('#runtime-other-list'), /Remove Linux v0\.0\.0 from this device\? Other courses/);
  await page.click('#runtime-other-list [data-confirm]');
  await page.waitForFunction(() => /v0\.0\.0 was removed/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.equal(await page.isHidden('#runtime-others'), true);
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'remove').map(call => call.args), [{version: 'v0.0.0'}]);
});

test('the box for keeping files shows only to a learner who turned it off, and stays until Settings closes', {skip}, async t => {
  const page = await keepPage(t, KEEP_OFF);
  await openSettings(page);
  await page.waitForSelector('.runtime-keep:visible');
  assert.equal(await page.isChecked('#runtime-keep'), false);
  assert.match(await page.textContent('#runtime-kept'), /Nothing more is kept/);
  await page.click('.runtime-keep');
  await page.waitForFunction(() => !/Nothing more/.test(document.querySelector('#runtime-kept').textContent) && !document.querySelector('#runtime-keep').disabled);
  assert.equal(await page.isChecked('#runtime-keep'), true);
  assert.equal(await page.isVisible('.runtime-keep'), true, 'it does not go from under the finger');
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'keep').map(call => call.args), [{on: true}]);
  await page.click('#app-status-close');
  await openSettings(page);
  await page.waitForSelector('#app-status-dialog section:not([data-settling]) #runtime-kept:visible');
  assert.equal(await page.isHidden('.runtime-keep'), true);
});

test('files of an older version go by themselves once a program has run, and only those', {skip}, async t => {
  const page = await keepPage(t);
  const site = new URL('/', page.url()).href;
  const names = {older: `runtime ${site}runtime-demo/v0.0.0/`, own: `runtime ${site}runtime-demo/v0.0.1/`, other: `runtime ${site}runtime-other/v1.0.0/`};
  const fill = () => page.evaluate(async list => { for (const name of list) await (await caches.open(name)).put('/x', new Response('x')); }, Object.values(names));
  const left = () => page.evaluate(() => caches.keys().then(list => list.sort()));
  const tidy = () => page.evaluate(() => runtimeTest.offline.tidy());
  await fill();
  await openSettings(page);
  await page.waitForSelector('#app-status-dialog section:not([data-settling]) #runtime-sources-line');
  assert.equal(await page.isHidden('#runtime-others'), true, 'Settings does not ask the learner to tidy up');
  assert.deepEqual(await left(), Object.values(names).sort(), 'looking removes nothing');
  await page.click('#app-status-close');
  assert.deepEqual(await tidy(), ['v0.0.0']);
  assert.deepEqual(await left(), [names.own, names.other].sort(), 'not this version, nor another runtime');
  assert.deepEqual(await tidy(), [], 'nothing more to remove');
  // Saved by a course on this site, or being saved: it stays.
  for (const key of ['runtime-test:runtime:saved', 'another-course:runtime:saved', 'another-course:runtime:saving']) {
    await fill();
    await page.evaluate(name => localStorage.setItem(name, JSON.stringify({version: 'v0.0.0'})), key);
    assert.deepEqual(await tidy(), [], key);
    assert.equal((await left()).includes(names.older), true, key);
    await page.evaluate(name => localStorage.removeItem(name), key);
  }
  // The runtime's own mark of a save, also of a paused one, with no course's record: it stays, and Settings shows it.
  await fill();
  await page.evaluate(async name => { await (await caches.open(name)).put(name.slice(8) + 'offline-manifest.json?consent', new Response('{}')); }, names.older);
  assert.deepEqual(await tidy(), []);
  assert.equal((await left()).includes(names.older), true);
  await page.evaluate(() => runtimeTest.offline.refresh());
  await openSettings(page);
  await page.waitForSelector('#runtime-others:not([hidden])');
  await page.click('#app-status-close');
  await page.evaluate(name => caches.delete(name), names.older);
  await fill();
  // A record that cannot be read: nothing goes on a guess.
  await page.evaluate(() => localStorage.setItem('another-course:runtime:saved', '{'));
  assert.deepEqual(await tidy(), []);
  await page.evaluate(() => localStorage.removeItem('another-course:runtime:saved'));
  // The course calls built() after a program has run.
  await page.evaluate(() => runtimeTest.offline.built());
  assert.equal((await left()).includes(names.older), false);
});

test('an older version that the learner saved goes once the new one is saved', {skip}, async t => {
  const page = await keepPage(t, EARLIER);
  const older = new URL('/runtime-demo/v0.0.0/', page.url()).href;
  await page.evaluate(async name => { await (await caches.open(name)).put('/x', new Response('x'));
    await (await caches.open(name)).put(name.slice(8) + 'offline-manifest.json?consent', new Response('{}')); }, 'runtime ' + older);
  await openSettings(page);
  await page.waitForSelector('#runtime-others:not([hidden])');
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  await page.click('#runtime-save');
  await panelStatus(page, /every file was checked/);
  await page.waitForFunction(async name => !await caches.has(name), 'runtime ' + older);
  await page.waitForSelector('#runtime-others', {state: 'hidden'});
});

test('a course whose lessons need no add-on does not name them', {skip}, async t => {
  const page = await keepPage(t, {'test-no-addons': '1'});
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  assert.deepEqual([await page.isHidden('#runtime-sets'), await page.textContent('#runtime-sets-left')], [true, '']);
  await page.click('#runtime-save');
  await panelStatus(page, /every file was checked/);
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save').map(call => call.args), [{sets: []}]);
});

test('Remove stops a running Linux first, removes the course copy too, and the next build starts again', {skip}, async t => {
  const page = await keepPage(t);
  assert.match(await build(page), /ran: \.\/program/);
  await openSettings(page);
  await page.waitForSelector('#runtime-keep-rows:not([hidden])');
  // Nothing was saved, so nothing is called saved.
  assert.equal(await page.textContent('#runtime-remove'), 'Remove kept Linux files');
  await page.click('#runtime-remove');
  assert.equal(await page.textContent('#runtime-remove-question'), 'Remove the kept Linux files from this ' +
    'device? Linux stops first if it is running. Your code and progress are kept. Other courses on this site that use ' +
    'the same version of Linux will download it again. This course’s own offline copy goes too.');
  assert.equal(await page.textContent('#runtime-cancel-remove'), 'Keep the files');
  await page.click('#runtime-confirm-remove');
  await page.waitForFunction(() => /^The kept Linux files were removed\.$/.test(document.querySelector('#runtime-offline-status').textContent));
  const calls = await frameCalls(page);
  const remove = calls.findLastIndex(call => call.cmd === 'remove');
  assert.equal(calls[remove].running, false, 'Linux had stopped when the files went');
  assert.ok(calls.slice(0, remove).some(call => call.cmd === 'stop'));
  assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem('fake-keep-state')).keptWhileRunning), undefined);
  assert.equal(await page.evaluate(() => runtimeTest.courseRemoves), 1);
  assert.equal(await page.isHidden('#runtime-kept'), true, 'no line when nothing is kept');
  await page.click('#app-status-close');
  await page.click('#code-runner-open');
  assert.match(await page.textContent('[data-runner-status]'), /stopped|released|not started/i);
  await page.keyboard.press('Escape');
  assert.match(await build(page), /ran: \.\/program/);
  assert.equal((await frameCounts(page)).start, 2);
});

test('the offer after the first successful build: its size, Source and licences, no focus, Not now for good', {skip}, async t => {
  const page = await keepPage(t);
  assert.match(await build(page), /ran: \.\/program/);
  await page.waitForSelector('#build-status + .runtime-offer');
  // 70 MB of the core set and 5 MB of the course, to the nearest 10 MB.
  assert.equal(await offerText(page), 'Save this course for offline use? About 80 MB more.' +
    'Add-ons, such as GDB and Python 3.11, are offered when a lesson needs them.' +
    'Save for offline useNot nowSource and licences');
  // A screen reader hears it from a status line that was on the page before.
  assert.match(await page.textContent('[data-runtime-announcer][role=status]'), /^Save this course for offline use\? About 80 MB more\./);
  // At 320 px the notice wraps inside the page, with 44 px targets.
  await page.setViewportSize({width: 320, height: 700});
  // (The fixture's own lesson is wider than 320 px; only the notice is checked.)
  const layout = await page.evaluate(() => ({
    right: Math.max(...[...document.querySelectorAll('.runtime-offer, .runtime-offer *')].map(n => n.getBoundingClientRect().right)),
    targets: [...document.querySelectorAll('.runtime-offer button, .runtime-offer a')].map(n => n.getBoundingClientRect().height)}));
  assert.ok(layout.right <= 320, JSON.stringify(layout));
  assert.ok(layout.targets.every(height => height >= 44), JSON.stringify(layout.targets));
  await page.setViewportSize({width: 1280, height: 800});
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save'), [], 'nothing saved without a yes');

  // Its Source and licences link opens the block and keeps the lesson.
  await page.click('.runtime-offer a[data-source-link]');
  assert.equal(await page.evaluate(() => document.querySelector('.source-details').open), true);
  assert.equal(await page.textContent('h1'), 'Lesson one');

  await page.click('.runtime-offer [data-offer-later]');
  assert.equal(await offerText(page), 'You can still save it for offline use in Settings.');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:offer')), '"declined"');
  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  assert.match(await build(page), /two/);
  await page.waitForFunction(() => runtimeTest.offers.length === 2);
  assert.deepEqual(await page.evaluate(() => runtimeTest.offers), [true, false], 'not shown again');
  assert.equal(await page.locator('.runtime-offer').count(), 0);
  await openSettings(page);
  await page.waitForSelector('#runtime-keep-rows:not([hidden])');
  assert.equal(await page.isEnabled('#runtime-save'), true, 'the save button in settings stays');
});

test('saying yes to the offer saves the course and the core set in the background', {skip}, async t => {
  const page = await keepPage(t);
  assert.match(await build(page), /ran: \.\/program/);
  await page.click('.runtime-offer [data-offer-save]');
  await page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState === 'busy');
  assert.match(await offerText(page), /Settings in the header shows the progress/);
  await page.waitForFunction(() => /are saved/.test(document.querySelector('.runtime-offer').textContent));
  assert.equal(await offerText(page), 'This course and Linux are saved for offline use, and every Linux file was checked.');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:offer')), '"saved"');
  assert.equal(await page.evaluate(() => runtimeTest.courseSaves), 1);
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save').map(call => call.args), [{sets: []}]);
  assert.equal(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'saved');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:saved')),
    JSON.stringify({version: 'v0.0.1', label: 'runtime-demo v0.0.1'}));
});

test('a new pinned version: a learner who saved an earlier one is offered the update once', {skip}, async t => {
  const page = await keepPage(t, {'runtime-test:runtime:saved': JSON.stringify({version: 'v0.0.0'})});
  assert.match(await build(page), /ran: \.\/program/);
  await page.waitForSelector('.runtime-offer');
  assert.equal(await offerText(page), 'This course now uses another version of Linux. Update your offline copy? About 80 MB.' +
    'Update offline copyNot nowSource and licences');
  await page.click('.runtime-offer [data-offer-later]');
  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  assert.match(await build(page), /two/);
  await page.waitForFunction(() => runtimeTest.offers.length === 2);
  assert.deepEqual(await page.evaluate(() => runtimeTest.offers), [true, false], 'once, and no second offer');
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save'), []);
});

test('a learner who has this version saved is not offered an update to it', {skip}, async t => {
  const page = await keepPage(t, {'runtime-test:runtime:saved': JSON.stringify({version: 'v0.0.0'}),
    'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: []})});
  await build(page);
  await page.waitForSelector('.runtime-offer');
  assert.match(await offerText(page), /^Save this course for offline use\? About 10 MB more\./, 'only the course is missing');
});

test('an add-on: offered once when a lesson needs it online; offline the lesson does not offer its command', {skip}, async t => {
  const page = await keepPage(t);
  await page.click('#debug');
  await page.waitForSelector('#build-status + .runtime-offer');
  assert.match(await offerText(page),
    /^This lesson uses GDB and Python 3\.11\. Save it for offline use too\? About 110 MB more, with the Linux files it needs\.Save GDB and Python 3\.11Not nowSource and licences$/);
  assert.equal(await page.evaluate(() => runtimeTest.debugReady), true);
  await page.click('.runtime-offer [data-offer-later]');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:set-offered:gdb')), 'true');

  await page.context().setOffline(true);
  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  await page.click('#debug');
  await page.waitForFunction(() => runtimeTest.debugReady === false);
  assert.equal(await offerText(page),
    'This needs GDB and Python 3.11, which is not saved on this device. Connect to the internet to save it for offline use.');
  assert.equal(await page.isHidden('#debug'), true);
  await page.context().setOffline(false);
});

test('a save the learner started carries on at the next visit without a click', {skip}, async t => {
  const page = await keepPage(t, {'fake-runtime-saved': 'partial', 'fake-keep-state': JSON.stringify({chosen: ['gdb']}),
    'runtime-test:runtime:saving': JSON.stringify({version: 'v0.0.1', sets: ['gdb'], bytes: 140_000_000})});
  // Playwright's evaluate counts as a click, so ask nothing until it is done.
  await page.waitForTimeout(4000);
  assert.equal(await page.evaluate(() => localStorage.getItem('fake-runtime-saved')), 'complete');
  assert.deepEqual((await frameCalls(page)).filter(call => call.cmd === 'save').map(call => call.args),
    [{resume: true}]);
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem('fake-keep-state')).chosen), ['gdb']);
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:saving')), null);
  assert.equal(await page.evaluate(() => runtimeTest.offline.resumed), true);
});

const saves = async page => (await frameCalls(page)).filter(call => call.cmd === 'save').map(call => call.args);
const panelStatus = (page, pattern) => page.waitForFunction(source =>
  new RegExp(source).test(document.querySelector('#runtime-offline-status').textContent), pattern.source);

test('a resumed save during a click still saves only the agreed add-ons', {skip}, async t => {
  const page = await keepPage(t, {'fake-hang': 'usage'});
  await page.evaluate(() => {
    localStorage.removeItem('fake-hang');
    localStorage.setItem('fake-runtime-saved', 'partial');
    localStorage.setItem('fake-keep-state', JSON.stringify({chosen: []}));
    localStorage.setItem('runtime-test:runtime:saving', JSON.stringify({version: 'v0.0.1', sets: [], bytes: 70_000_000}));
  });
  await page.reload();
  // Keep clicking, so that the page always has a recent click.
  for (let turn = 0; turn < 60 && await page.evaluate(() => localStorage.getItem('fake-runtime-saved')) !== 'complete'; turn++) {
    await page.mouse.click(5, 5);
    await page.waitForTimeout(50);
  }
  assert.equal(await page.evaluate(() => localStorage.getItem('fake-runtime-saved')), 'complete');
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem('fake-keep-state')).chosen), [], 'not everything');
});

test('nothing resumes without the remembered sets, for other sets, for more than was agreed or for another version', {skip}, async t => {
  for (const [name, agreed, state] of [
    ['no sets remembered', {version: 'v0.0.1'}, {chosen: []}],
    ['another add-on was asked for since', {version: 'v0.0.1', sets: [], bytes: 200_000_000}, {chosen: ['gdb']}],
    ['more to download than agreed', {version: 'v0.0.1', sets: [], bytes: 20_000_000}, {chosen: []}],
    ['another version', {version: 'v0.0.0', sets: [], bytes: 200_000_000}, {chosen: []}],
  ]) {
    const page = await keepPage(t, {'runtime-test:runtime:offer': '"saved"', 'runtime-test:runtime:set-offered:gdb': 'true','fake-runtime-saved': 'partial', 'fake-keep-state': JSON.stringify(state),
      'runtime-test:runtime:saving': JSON.stringify(agreed)});
    assert.equal(await page.evaluate(() => runtimeTest.offline.resumed), false, name);
    assert.deepEqual(await saves(page), [], name);
    assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:saving')), null, name);
    // The yes came to nothing, so that offer may show again; Not now stands.
    assert.deepEqual(await page.evaluate(() => ['offer', 'set-offered:gdb'].map(key =>
      localStorage.getItem('runtime-test:runtime:' + key))), [null, 'true'], name);
  }
});

test('nothing resumes once the copy is no longer partial', {skip}, async t => {
  const page = await keepPage(t, {'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: []}),
    'runtime-test:runtime:saving': JSON.stringify({version: 'v0.0.1', sets: [], bytes: 200_000_000})});
  assert.equal(await page.evaluate(() => runtimeTest.offline.resumed), false);
  assert.deepEqual(await saves(page), []);
});

test('a save remembers the sets and size agreed to until it ends', {skip}, async t => {
  const page = await keepPage(t);
  await openSettings(page);
  await page.click('#runtime-sets summary');
  await page.click('#runtime-set-list button');
  await page.waitForFunction(() => localStorage.getItem('runtime-test:runtime:saving'));
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem('runtime-test:runtime:saving'))),
    {version: 'v0.0.1', sets: ['gdb'], bytes: 110_000_000});
  await panelStatus(page, /every file was checked/);
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:saving')), null);
});

test('Save is off until its size is known, and stays off with a retry when it cannot be read', {skip}, async t => {
  const page = await keepPage(t, {'test-wait': '1', 'fake-hang': 'usage'});
  await openSettings(page);
  assert.equal(await page.isDisabled('#runtime-save'), true, 'off before anything is read');
  await page.waitForSelector('#runtime-retry:not([hidden])');
  assert.equal(await page.isDisabled('#runtime-save'), true);
  assert.equal(await page.textContent('#runtime-size'), '', 'no size is claimed');
  assert.equal(await page.textContent('#runtime-save-note'), 'The download size could not be read, so saving is off.');
  assert.equal(await page.isHidden('#runtime-keep-rows'), true);
  // Nothing can start a save meanwhile.
  assert.equal(await page.evaluate(() => runtimeTest.offline.save()), null);
  assert.deepEqual(await saves(page), []);
  await page.evaluate(() => localStorage.removeItem('fake-hang'));
  await page.click('#runtime-retry');
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  assert.equal(await page.textContent('#runtime-size'), 'About 70 MB more to save.');
  assert.equal(await page.isHidden('#runtime-retry'), true);
  // An earlier size does not stand in for one that cannot be read.
  await page.click('#app-status-close');
  await page.evaluate(() => localStorage.setItem('fake-hang', 'usage'));
  await openSettings(page);
  await page.waitForSelector('#runtime-retry:not([hidden])');
  assert.equal(await page.textContent('#runtime-size'), '');
  assert.equal(await page.isDisabled('#runtime-save'), true);
  await page.evaluate(() => localStorage.removeItem('fake-hang'));
  await page.click('#runtime-retry');
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  assert.equal(await page.evaluate(() => Boolean(document.activeElement.closest('#runtime-status'))), true, 'focus stays');
});

test('a status that never answers: what is here still shows, Save is off with a retry, and needSet and built end', {skip}, async t => {
  const page = await keepPage(t, {'test-wait': '1', 'fake-hang': 'status'});
  await page.click('#debug');
  await page.waitForFunction(() => runtimeTest.debugReady === true);
  await page.waitForTimeout(600);
  assert.equal(await page.locator('.runtime-offer').count(), 0, 'no offer that could not be saved');
  assert.match(await build(page), /ran: \.\/program/);
  await page.waitForFunction(() => runtimeTest.offers.length === 1);
  assert.deepEqual(await page.evaluate(() => runtimeTest.offers), [false]);
  await openSettings(page);
  await page.waitForSelector('#runtime-retry:not([hidden])');
  assert.match(await page.textContent('#runtime-kept'), /30 MB/);
  assert.equal(await page.textContent('#runtime-save-note'),
    'The site did not say whether this version can still be saved, so saving is off.');
  assert.equal(await page.isDisabled('#runtime-save'), true);
  assert.equal(await page.isDisabled('#runtime-set-list button'), true);
  await page.evaluate(() => { localStorage.removeItem('fake-hang'); localStorage.setItem('fake-site', 'unreachable'); });
  await page.click('#runtime-retry');
  await page.waitForFunction(() => /could not be reached/.test(document.querySelector('#runtime-save-note').textContent));
  assert.equal(await page.isDisabled('#runtime-save'), true);
  await page.evaluate(() => localStorage.removeItem('fake-site'));
  await page.click('#runtime-retry');
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  assert.equal(await page.textContent('#runtime-save-note'), '', 'only its room is left, so that nothing below moves');
  await page.click('#app-status-close');
  await openSettings(page);
  assert.equal(await page.isHidden('#runtime-save-note'), true);
});

test('a frame that never answers: the panel says so, and needSet still ends', {skip}, async t => {
  const page = await keepPage(t, {'test-wait': '1', 'fake-hang': 'hello'});
  await openSettings(page);
  await panelStatus(page, /could not be read/);
  assert.equal(await page.isVisible('#runtime-retry'), true);
  assert.equal(await page.isDisabled('#runtime-save'), true);
  await page.click('#app-status-close');
  await page.click('#debug');
  await page.waitForFunction(() => runtimeTest.debugReady === true);
  await page.context().setOffline(true);
  await page.click('#debug');
  await page.waitForFunction(() => runtimeTest.debugReady === false);
  assert.match(await offerText(page), /^This needs the add-on “gdb”\. Whether it is on this device could not be read\./);
  await page.context().setOffline(false);
});

test('a save that stops arriving says so instead of looking busy for ever', {skip}, async t => {
  const page = await keepPage(t, {'test-wait': '1', 'fake-hang': 'save'});
  await page.click('#debug');
  await page.click('.runtime-offer [data-offer-save]');
  await page.waitForFunction(() => /Your browser may be asking/.test(document.querySelector('.runtime-offer').textContent));
  await openSettings(page);
  await panelStatus(page, /Your browser may be asking/);
});

test('a click saves only what was shown: more to download stops it, and the offer shows the new size', {skip}, async t => {
  const page = await keepPage(t);
  await page.click('#debug');
  await page.waitForSelector('.runtime-offer');
  await page.evaluate(() => localStorage.setItem('fake-keep-state', JSON.stringify({kept: 0})));
  await page.click('.runtime-offer [data-offer-save]');
  await page.waitForFunction(() => /Nothing was downloaded/.test(document.querySelector('.runtime-offer').textContent));
  assert.match(await offerText(page), /About 140 MB more, with the Linux files it needs\./);
  assert.deepEqual(await saves(page), []);
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:set-offered:gdb')), null, 'not answered yet');
  await page.click('.runtime-offer [data-offer-save]');
  await page.waitForFunction(() => /every file was checked/.test(document.querySelector('.runtime-offer').textContent));
  assert.deepEqual(await saves(page), [{sets: ['gdb']}]);
  assert.equal(await page.evaluate(() => runtimeTest.courseSaves), 0, 'the add-on offer did not name the course');
});

test('saying yes to an offer while the panel saves does not claim anything is saved', {skip}, async t => {
  const page = await keepPage(t);
  assert.match(await build(page), /ran: \.\/program/);
  await page.waitForSelector('.runtime-offer');
  await page.evaluate(() => { runtimeTest.offline.save(); });
  await page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState === 'busy');
  await page.click('.runtime-offer [data-offer-save]');
  assert.equal(await page.textContent('.runtime-offer [data-offer-note]'),
    'Linux is already being saved or checked. Try again when that ends.');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:offer')), null, 'still open');
  assert.equal(await page.evaluate(() => runtimeTest.courseSaves), 0);
});

test('the course\'s own save failing is said, and the course is offered again without Linux', {skip}, async t => {
  const page = await keepPage(t);
  await page.evaluate(() => { runtimeTest.courseSaveFails = true; });
  assert.match(await build(page), /ran: \.\/program/);
  await page.click('.runtime-offer [data-offer-save]');
  await page.waitForFunction(() => /could not be saved/.test(document.querySelector('.runtime-offer').textContent));
  assert.match(await offerText(page), /^Linux is saved on this device.*The course’s own pages could not be saved, so this course is not ready offline\./);
  await page.evaluate(() => { runtimeTest.courseSaveFails = false; });
  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  await build(page);
  await page.click('.runtime-offer [data-offer-save]');
  await page.waitForFunction(() => /This course and Linux are saved/.test(document.querySelector('.runtime-offer').textContent));
  assert.equal((await saves(page)).length, 1, 'Linux was saved already');
  assert.equal(await page.evaluate(() => runtimeTest.courseSaves), 2);
});

test('one copy in Settings: one button saves the runtime and then the lessons, and saved is said only of both', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1'});
  await page.click('#app-status-open');
  assert.deepEqual((await firstLook(page)).slice(0, 2), ['You can save this course on this device, to use every lesson without a connection.', 'Save this course']);
  await page.keyboard.press('Escape');
  await openSettings(page);
  await panelStatus(page, /^This course is not saved on this device\./);
  // 70 MB of the runtime and 5 MB of lessons, to the nearest 10 MB.
  await page.waitForFunction(() => /About 80 MB/.test(document.querySelector('#runtime-size').textContent));
  assert.equal(await page.textContent('#runtime-save'), 'Save now');
  await page.evaluate(() => { runtimeTest.courseSaveFails = true; });
  await page.click('#runtime-save');
  await panelStatus(page, /^The lessons could not be saved, so this course does not work without a connection yet\./);
  assert.equal(await page.evaluate(() => runtimeTest.savedAfter), 'complete', 'the lessons come after the runtime');
  assert.equal(await page.isHidden('#runtime-saved-icon'), true, 'no tick');
  assert.notEqual(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'saved');
  assert.deepEqual([await page.textContent('#runtime-save'), await page.textContent('#runtime-size')], ['Save the lessons', 'About 5 MB.']);
  await page.evaluate(() => { runtimeTest.courseSaveFails = false; });
  await page.click('#runtime-save');
  await panelStatus(page, /^Every lesson and Linux are saved on this device, and every file was checked\.$/);
  assert.equal(await page.isVisible('#runtime-saved-icon'), true);
  assert.equal(await page.isHidden('#runtime-save'), true);
  assert.equal((await saves(page)).length, 1, 'the runtime was saved once');
  await page.keyboard.press('Escape');
  await page.click('#app-status-open');
  await page.waitForFunction(() => /^This course is saved on this device\.$/.test(document.querySelector('#runtime-offline-status').textContent));
  await page.click('#runtime-look');
  await panelStatus(page, /^Every lesson and Linux are saved on this device\. You can use this course without a connection\.$/);
  await page.waitForTimeout(800);
  await page.click('#runtime-remove');
  assert.match(await page.textContent('#runtime-remove-question'), /^Remove the saved lessons and Linux from this device\?.*download it again\.$/);
  await page.evaluate(() => { runtimeTest.courseMissing = 5_000_000; });
  await page.click('#runtime-confirm-remove');
  await panelStatus(page, /^The saved course was removed\.$/);
  assert.equal(await page.evaluate(() => runtimeTest.courseRemoves), 1);
});

test('one copy in Settings: a runtime saved before is said, and saving is off while the size of the lessons is not known', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: []})});
  await openSettings(page);
  await panelStatus(page, /^Linux is saved on this device, but the lessons are not\.$/);
  assert.equal(await page.textContent('#runtime-save'), 'Save the lessons');
  await page.keyboard.press('Escape');
  await page.evaluate(() => { runtimeTest.courseMissing = undefined; });
  await openSettings(page);
  await page.waitForFunction(() => document.querySelector('#runtime-retry').checkVisibility());
  assert.equal(await page.isHidden('#runtime-save'), true);
  assert.equal(await page.isHidden('#runtime-saved-icon'), true);
});

// What the part says while the course counts its lessons: every status line and
// note it shows, and whether Save was ever on, until Save turns on or ms pass.
async function watchCount(page, ms) {
  return page.evaluate(async ms => {
    const seen = new Set(), notes = new Set(), unfolded = new Set();
    const shown = id => document.querySelector(id)?.checkVisibility();
    for (const end = performance.now() + ms; performance.now() < end; await new Promise(resolve => setTimeout(resolve, 25))) {
      const line = document.querySelector('#runtime-offline-status').textContent;
      seen.add(line);
      // While it checks, the part is folded as in its first seconds: no Save, no kept files, no add-ons.
      if (/^Checking/.test(line)) for (const id of ['#runtime-save', '#runtime-keep-rows', '#runtime-sets']) if (shown(id)) unfolded.add(id);
      const note = document.querySelector('#runtime-save-note');
      if (!note.hidden && note.textContent) notes.add(note.textContent);
      if (!document.querySelector('#runtime-save').disabled) return {seen: [...seen], notes: [...notes], unfolded: [...unfolded], on: true};
    }
    return {seen: [...seen], notes: [...notes], unfolded: [...unfolded], on: false};
  }, ms);
}
const countsSoFar = page => page.evaluate(() => [runtimeTest.courseCounts, runtimeTest.courseMostAtOnce]);

test('one copy in Settings: one count of the lessons at a time, and a slow count keeps saving on (shared#138)', {skip}, async t => {
  // waitMs is 400 ms and countMs 3 s here. The count takes 1.5 s, as on a slow device while Linux starts.
  const page = await keepPage(t, {'test-whole': '1', 'test-wait': '1'});
  await page.evaluate(() => { runtimeTest.courseDelay = 1500; });
  // Opening Settings and pressing its button each ask for the count.
  await page.click('#app-status-open');
  await page.click('#runtime-look');
  const seen = await watchCount(page, 8000);
  assert.equal(seen.on, true, 'Save turns on once the count is in');
  assert.deepEqual(seen.notes, [], 'no note: not that the size could not be read');
  assert.deepEqual(seen.seen.filter(line => !/^Checking which Linux files are on this device…$|^This course is not saved/.test(line)), [],
    'it says that it checks until it knows');
  assert.deepEqual(seen.unfolded, [], 'folded while it checks');
  assert.deepEqual(await countsSoFar(page), [1, 1], 'one count, shared');
  await page.waitForFunction(() => /About 80 MB/.test(document.querySelector('#runtime-size').textContent));
  // Opening Settings again counts once more, one at a time.
  await page.keyboard.press('Escape');
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  assert.deepEqual(await countsSoFar(page), [2, 1]);
});

test('one copy in Settings: a slow count that fails is tried once more, and saving stays on (shared#138)', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'test-wait': '1'});
  await page.evaluate(() => { runtimeTest.courseDelay = 800; runtimeTest.courseCountFails = 1; });
  await openSettings(page);
  const seen = await watchCount(page, 8000);
  assert.equal(seen.on, true);
  assert.deepEqual(seen.notes, []);
  assert.deepEqual(seen.unfolded, []);
  assert.deepEqual(await countsSoFar(page), [2, 1], 'the second count after the first');
  assert.equal(await page.isHidden('#runtime-retry'), true);
});

test('one copy in Settings: the wait, a second try included, ends within countMs (shared#138)', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'test-wait': '1'});
  // The first count fails at 2.5 s, and the second would take 2.5 s more: past countMs (3 s).
  await page.evaluate(() => { runtimeTest.courseDelay = 2500; runtimeTest.courseCountFails = 1; });
  const began = Date.now();
  await page.click('#app-status-open');
  await page.click('#runtime-look');
  await page.waitForSelector('#runtime-retry:not([hidden])', {timeout: 10_000});
  const took = Date.now() - began;
  assert.ok(took < 3000 + 1500, `the note after ${took} ms, not after two full waits`);
  assert.equal(await page.textContent('#runtime-save-note'), 'The download size could not be read, so saving is off.');
});

test('one copy in Settings: a count that takes longer than countMs turns saving off, and Try again waits for it (shared#138)', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'test-wait': '1'});
  await page.evaluate(() => { runtimeTest.courseDelay = 5000; });
  await openSettings(page);
  // Until countMs (3 s) it still checks.
  assert.equal(await page.textContent('#runtime-offline-status'), 'Checking which Linux files are on this device…');
  assert.equal(await page.isHidden('#runtime-save'), true);
  await page.waitForSelector('#runtime-retry:not([hidden])', {timeout: 10_000});
  assert.equal(await page.textContent('#runtime-save-note'), 'The download size could not be read, so saving is off.');
  // Try again while that count still runs: no second count beside it. It waits for the first.
  await page.evaluate(() => { runtimeTest.courseDelay = 0; });
  await page.click('#runtime-retry');
  const seen = await watchCount(page, 8000);
  assert.equal(seen.on, true);
  assert.deepEqual(seen.unfolded, []);
  assert.deepEqual(await countsSoFar(page), [1, 1]);
});

test('one copy in Settings: a count from before Remove is not used, so the next Save saves the lessons (shared#138, OU-2)', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'test-wait': '1'});
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  await page.click('#runtime-save');
  await panelStatus(page, /^Every lesson and Linux are saved on this device, and every file was checked\.$/);
  await page.keyboard.press('Escape');
  // Opening Settings starts a slow count, which finds the lessons saved.
  await page.evaluate(() => { runtimeTest.courseDelay = 2000; });
  await openSettings(page);
  await page.evaluate(() => { runtimeTest.courseMissing = 5_000_000; runtimeTest.courseDelay = 0; });
  await page.click('#runtime-remove');
  await page.click('#runtime-confirm-remove');
  await panelStatus(page, /^The saved course was removed\.$/);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  assert.equal(await page.evaluate(() => runtimeTest.offline.state.own), 5_000_000, 'counted again after the removal');
  await page.click('#runtime-save');
  await panelStatus(page, /^Every lesson and Linux are saved on this device, and every file was checked\.$/);
  assert.equal(await page.evaluate(() => runtimeTest.courseSaves), 2, 'the lessons were saved again');
});

test('one copy in Settings: a count from before a save is not used (shared#138)', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'test-wait': '1', 'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: []})});
  await openSettings(page);
  await panelStatus(page, /^Linux is saved on this device, but the lessons are not\.$/);
  await page.keyboard.press('Escape');
  // Opening Settings again starts a slow count, which finds the lessons missing. They are saved meanwhile.
  await page.evaluate(() => { runtimeTest.courseDelay = 2000; });
  await openSettings(page);
  await page.evaluate(() => { runtimeTest.courseDelay = 0; });
  await page.click('#runtime-save');
  await panelStatus(page, /^Every lesson and Linux are saved on this device, and every file was checked\.$/);
  assert.equal(await page.evaluate(() => runtimeTest.courseCounting), 1, 'the count from before still runs');
  await page.waitForFunction(() => runtimeTest.courseCounting === 0 && runtimeTest.courseCounts >= 3);
  await page.waitForTimeout(200);
  assert.equal(await page.evaluate(() => runtimeTest.offline.state.own), 0, 'not the 5 MB counted before the save');
  assert.equal(await page.isVisible('#runtime-saved-icon'), true);
});

test('one copy in Settings: a count from before a save that runs past countMs does not unsay the save (shared#138)', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'test-wait': '1', 'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: []})});
  await openSettings(page);
  await panelStatus(page, /^Linux is saved on this device, but the lessons are not\.$/);
  await page.keyboard.press('Escape');
  // This count takes longer than countMs (3 s). The lessons are saved while it runs.
  await page.evaluate(() => { runtimeTest.courseDelay = 5000; });
  await openSettings(page);
  await page.click('#runtime-save');
  await panelStatus(page, /^Every lesson and Linux are saved on this device, and every file was checked\.$/);
  // Past countMs, the wait for that count ends without a number.
  await page.waitForTimeout(3500);
  assert.equal(await page.evaluate(() => runtimeTest.offline.state.own), 0, 'still saved, not unknown');
  assert.equal(await page.isVisible('#runtime-saved-icon'), true);
  assert.equal(await page.isHidden('#runtime-save-note'), true);
});

test('one copy in Settings: lessons can be saved with a runtime that another course saved', {skip}, async t => {
  const page = await keepPage(t, {'test-whole': '1', 'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: []})});
  await openSettings(page);
  await panelStatus(page, /^Linux is saved on this device, but the lessons are not\.$/);
  await page.click('#runtime-save');
  await panelStatus(page, /^Every lesson and Linux are saved on this device, and every file was checked\.$/);
  // course-copy.mjs saves lessons only with this note.
  assert.match(await page.evaluate(() => runtimeTest.savedNote), /"version":"v0\.0\.1"/);
  assert.equal((await saves(page)).length, 0);
});

test('no offer when offline, under a warning, when everything is here, or when the course\'s size is unknown', {skip}, async t => {
  const offered = async (page, prepare = () => {}) => {
    await page.evaluate(prepare);
    await build(page);
    await page.waitForFunction(() => runtimeTest.offers.length === 1);
    return page.evaluate(() => runtimeTest.offers[0]);
  };
  const complete = {'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: []})};
  assert.equal(await offered(await keepPage(t, complete), () => { runtimeTest.courseMissing = 0; }), false, 'complete');
  assert.equal(await offered(await keepPage(t), () => { runtimeTest.courseMissing = undefined; }), false, 'unknown size');
  assert.equal(await offered(await keepPage(t, {'fake-site': 'unlisted'})), false, 'not hosted');
  const page = await keepPage(t);
  await page.evaluate(() => Object.defineProperty(navigator, 'onLine', {get: () => false}));
  assert.equal(await offered(page), false, 'offline');
});

test('an unanswered offer shows again after a later build; an offer answered offline stays open', {skip}, async t => {
  const page = await keepPage(t);
  await build(page);
  await page.waitForSelector('.runtime-offer');
  await page.context().setOffline(true);
  await page.click('.runtime-offer [data-offer-save]');
  assert.match(await page.textContent('.runtime-offer [data-offer-note]'), /You are offline, so nothing was downloaded/);
  assert.deepEqual(await saves(page), []);
  await page.context().setOffline(false);
  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  await build(page);
  await page.waitForFunction(() => runtimeTest.offers.length === 2);
  assert.deepEqual(await page.evaluate(() => runtimeTest.offers), [true, true]);
});

test('the offer takes no focus from the learner', {skip}, async t => {
  const page = await keepPage(t);
  await build(page); // The introduction that moves the focus is closed now.
  await page.click('.runtime-offer [data-offer-later]');
  await page.evaluate(() => localStorage.removeItem('runtime-test:runtime:offer'));
  await page.click('a[href="#two"]');
  await page.waitForSelector('h1:text("Lesson two")');
  await page.click('#build');
  await page.focus('#source');
  await page.waitForSelector('.runtime-offer');
  await page.waitForFunction(() => runtimeTest.offers.length === 2);
  assert.equal(await page.evaluate(() => document.activeElement.id), 'source');
});

test('the offline line for an add-on shows beside an offer that is open or answered', {skip}, async t => {
  const page = await keepPage(t);
  await build(page);
  await page.waitForSelector('.runtime-offer');
  const lines = () => page.locator('.runtime-offer').allTextContents();
  const ask = async () => { await page.evaluate(() => { document.querySelector('#debug').hidden = false; });
    await page.click('#debug'); await page.waitForFunction(() => runtimeTest.debugReady === false); };
  await page.context().setOffline(true);
  await ask();
  assert.match((await lines())[0], /^This needs GDB and Python 3\.11/);
  assert.match((await lines())[1], /^Save this course/);
  await page.click('.runtime-offer [data-offer-later]');
  await ask();
  assert.equal((await lines()).filter(line => /^This needs GDB/.test(line)).length, 1);
  await page.context().setOffline(false);
});

test('an add-on that is here is not offered', {skip}, async t => {
  const page = await keepPage(t, {'fake-runtime-saved': 'complete', 'fake-keep-state': JSON.stringify({chosen: ['gdb']})});
  await page.click('#debug');
  await page.waitForFunction(() => runtimeTest.debugReady === true);
  await page.waitForTimeout(500); // An offer follows the answer.
  assert.equal(await page.locator('.runtime-offer').count(), 0);
  // Files only kept from visits work offline too (save rule 12).
  const kept = await keepPage(t, {'fake-keep-state': JSON.stringify({gdbKept: true})});
  await kept.click('#debug');
  await kept.waitForFunction(() => runtimeTest.debugReady === true);
  await kept.waitForTimeout(500);
  assert.equal(await kept.evaluate(() => runtimeTest.offline.state.usage.sets.find(set => set.name === 'gdb').saved), false);
  assert.equal(await kept.locator('.runtime-offer').count(), 0, 'kept, not saved');
  const other = await keepPage(t);
  await other.evaluate(() => localStorage.setItem('runtime-test:runtime:set-offered:gdb', 'true'));
  await other.click('#debug');
  await other.waitForFunction(() => runtimeTest.debugReady === true);
  await other.waitForTimeout(500); // An offer follows the answer.
  assert.equal(await other.locator('.runtime-offer').count(), 0, 'nor is one the learner answered');
});

test('files removed in another tab while a save ran are not called saved', {skip}, async t => {
  const page = await keepPage(t, {'fake-keep-state': JSON.stringify({gone: true})});
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  await page.click('#runtime-save');
  await panelStatus(page, /^Linux is not saved: its files were removed while they were being saved\.$/);
  assert.equal(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'none');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:saved')), null);
});

test('two tabs do not save the same version at once', {skip}, async t => {
  const page = await keepPage(t, {'fake-hang': 'save'});
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  await page.click('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState === 'busy');
  const other = await page.context().newPage();
  await other.goto(page.url());
  await openSettings(other);
  await other.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  await other.click('#runtime-save');
  await panelStatus(other, /already being saved in another tab/);
  assert.deepEqual(await saves(other), []);
});

test('a second tab opened as a save begins does not forget the learner\'s yes', {skip}, async t => {
  const page = await keepPage(t, {'fake-hang': 'save'});
  await build(page);
  await page.click('.runtime-offer [data-offer-save]');
  await page.waitForFunction(() => localStorage.getItem('runtime-test:runtime:saving'));
  const remembered = tab => tab.evaluate(() => ['saving', 'offer'].map(key => localStorage.getItem('runtime-test:runtime:' + key)));
  const before = await remembered(page);
  assert.equal(before[1], '"saved"');
  // Nothing is saved yet, so the second tab finds no save to carry on.
  const other = await page.context().newPage();
  await other.goto(page.url());
  assert.equal(await other.evaluate(() => runtimeTest.offline.resumed), false);
  assert.deepEqual(await remembered(other), before);
  assert.deepEqual(await saves(other), []);
  // The first tab closes part way. The next visit carries on.
  await other.evaluate(() => {
    localStorage.removeItem('fake-hang');
    localStorage.setItem('fake-runtime-saved', 'partial');
    localStorage.setItem('fake-keep-state', JSON.stringify({chosen: []}));
  });
  await page.close();
  await other.reload();
  assert.equal(await other.evaluate(() => runtimeTest.offline.resumed), true);
  assert.equal(await other.evaluate(() => localStorage.getItem('fake-runtime-saved')), 'complete');
});

test('a click on Save waits until the browser has really freed this tab’s lock', {skip}, async t => {
  const page = await open(t), url = await serve(t);
  // A browser that takes a while to free a lock its holder has let go.
  await page.addInitScript(() => {
    const request = navigator.locks.request.bind(navigator.locks);
    navigator.locks.request = (name, options, use) => request(name, options, async held => {
      const result = await use(held);
      if (held) await new Promise(done => setTimeout(done, 400));
      return result;
    });
  });
  await page.goto(url);
  await page.evaluate(() => {
    localStorage.clear();
    for (const [key, value] of Object.entries({'fake-runtime-mode': 'keep', 'fake-runtime-saved': 'partial', 'fake-hold': 'usage',
      'fake-keep-state': JSON.stringify({chosen: []}), 'runtime-test:runtime:saving': JSON.stringify({version: 'v0.0.1', sets: [], bytes: 140_000_000})}))
      localStorage.setItem(key, value);
  });
  await page.goto(url + '?keep');
  const frame = await runtimeFrame(page);
  await frame.waitForFunction(() => holding() === 1);
  await frame.evaluate(() => letGo());
  await frame.waitForFunction(() => calls.filter(call => call.cmd === 'usage').length === 2 && holding() === 1);
  await page.evaluate(() => {
    globalThis.said = [];
    const status = document.querySelector('#runtime-offline-status');
    new MutationObserver(() => said.push(status.textContent)).observe(status, {childList: true, characterData: true, subtree: true});
  });
  await openSettings(page);
  await page.click('#runtime-save');
  await page.evaluate(() => localStorage.removeItem('fake-hold'));
  await frame.evaluate(() => { while (holding()) letGo(); });
  await page.waitForFunction(() => localStorage.getItem('fake-runtime-saved') === 'complete');
  await panelStatus(page, /every file was checked/);
  assert.doesNotMatch((await page.evaluate(() => said)).join(' '), /another tab/);
});

test('a click on Save while this tab looks for a save to carry on is not taken for another tab', {skip}, async t => {
  const page = await keepPage(t, {'fake-runtime-saved': 'partial', 'fake-hold': 'usage', 'fake-keep-state': JSON.stringify({chosen: []}),
    'runtime-test:runtime:saving': JSON.stringify({version: 'v0.0.1', sets: [], bytes: 140_000_000})});
  const frame = await runtimeFrame(page);
  // The first look is refresh(). Hold the second, when resume() has the lock.
  await frame.waitForFunction(() => holding() === 1);
  await frame.evaluate(() => letGo());
  await frame.waitForFunction(() => calls.filter(call => call.cmd === 'usage').length === 2 && holding() === 1);
  assert.equal(await page.evaluate(async () => (await navigator.locks.query()).held.length), 1, 'resume() holds the lock');
  await page.evaluate(() => {
    globalThis.said = [];
    new MutationObserver(() => said.push(document.querySelector('#runtime-offline-status').textContent))
      .observe(document.querySelector('#runtime-offline-status'), {childList: true, characterData: true, subtree: true});
  });
  await openSettings(page);
  await page.click('#runtime-save');
  await page.evaluate(() => localStorage.removeItem('fake-hold'));
  await page.waitForTimeout(200);
  await frame.evaluate(() => { while (holding()) letGo(); });
  await page.waitForFunction(() => localStorage.getItem('fake-runtime-saved') === 'complete');
  await panelStatus(page, /every file was checked/);
  assert.doesNotMatch((await page.evaluate(() => said)).join(' '), /another tab/);
  assert.equal((await saves(page)).length, 1, 'one save, not two');
});

test('an older version’s row links its own source and notices, and each add-on its button’s size', {skip}, async t => {
  const page = await keepPage(t, EARLIER);
  await openSettings(page);
  await page.waitForSelector('#app-status-dialog section:not([data-settling]) #runtime-sources-line');
  const links = () => page.locator('.runtime-other-links a').evaluateAll(nodes => nodes.filter(node => node.checkVisibility())
    .map(node => [node.textContent, node.href, node.getBoundingClientRect().height >= 44]));
  const release = ['Source files and release page for Linux v0.0.0', 'https://github.com/snowch-labs/runtime-demo/releases/tag/runtime-demo-v0.0.0', true];
  assert.deepEqual(await links(), [release], 'a copy without a notices page links the release alone');
  const old = new URL('../v0.0.0/', (await runtimeFrame(page)).url()).href;
  await page.evaluate(async base => (await caches.open('runtime ' + base)).put(base + 'index.html', new Response('notices')), old);
  await page.reload();
  await openSettings(page);
  await page.waitForFunction(() => document.querySelectorAll('.runtime-other-links a').length === 2);
  await page.waitForSelector('#app-status-dialog section:not([data-settling]) #runtime-sources-line');
  assert.deepEqual(await links(), [release, ['Notices and licences for Linux v0.0.0', old + 'index.html', true]]);
  assert.equal(await page.evaluate(() => document.querySelector('.runtime-other-links').closest('details')), null);
});

test('an older copy that the runtime cannot size shows its size from its own manifest, and never a guess', {skip}, async t => {
  const page = await keepPage(t, {...EARLIER, 'fake-keep-state': JSON.stringify({others: 'unsized'})});
  await openSettings(page);
  const line = async files => {
    const old = new URL('../v0.0.0/', (await runtimeFrame(page)).url()).href;
    await page.evaluate(async ([files, base]) => {
      await caches.delete('runtime ' + base);
      if (!files) return;
      const cache = await caches.open('runtime ' + base);
      await cache.put(base + 'offline-manifest.json', new Response(JSON.stringify({files: Array.from({length: files}, () => ({size: 600_000}))})));
    }, [files, old]);
    await page.reload();
    await openSettings(page);
    await page.waitForSelector('#runtime-others:not([hidden])');
    return page.locator('#runtime-other-list > li > span').first().textContent();
  };
  const rest = ' This course does not use it. Other courses on this site may. ';
  assert.equal(await line(499), 'Linux v0.0.0: 299 MB.' + rest);
  assert.equal(await line(900), 'Linux v0.0.0: 500 files.' + rest, 'not all of it is here');
  assert.equal(await line(0), 'Linux v0.0.0: 500 files.' + rest);
  assert.deepEqual(await page.evaluate(() => caches.keys()), [], 'looking makes no cache');
});

test('the focus stays in Settings through every action, and the wording follows what is here', {skip}, async t => {
  const page = await keepPage(t, {...KEEP_OFF, ...EARLIER});
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  const focus = () => page.evaluate(() => { const node = document.activeElement;
    return node.closest('#runtime-status') ? node.id || node.dataset.set || node.dataset.setSave || node.tagName : 'lost: ' + node.tagName; });
  const idle = () => page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState !== 'busy');
  const press = async selector => { await page.focus(selector); await page.keyboard.press(selector === '#runtime-keep' ? 'Space' : 'Enter'); };
  await press('#runtime-keep');
  await idle();
  assert.equal(await focus(), 'runtime-keep');
  assert.equal(await page.isChecked('#runtime-keep'), true);

  await press('[data-other-remove]');
  await page.keyboard.press('Enter');
  await panelStatus(page, /v0\.0\.0 was removed/);
  assert.equal(await focus(), 'runtime-offline-status');

  // Something may be wrong with the files: now the check is offered.
  assert.equal(await page.isHidden('#runtime-verify'), true);
  await page.evaluate(() => { runtimeTest.offline.state.bad = true; });
  await press('#runtime-keep');
  await idle();
  assert.equal(await page.textContent('#runtime-verify'), 'Check kept files');
  await press('#runtime-verify');
  await panelStatus(page, /^Every Linux file kept on this device was checked and is undamaged\. Linux is not saved for offline use\.$/);
  assert.equal(await focus(), 'runtime-offline-status', 'all is well, so the check is gone');

  await press('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState === 'busy');
  assert.equal(await focus(), 'runtime-pause', 'the one button while it saves');
  await panelStatus(page, /every file was checked/);
  assert.equal(await focus(), 'runtime-offline-status', 'and after, with no button left there');
  await page.keyboard.press('Enter');
  assert.equal((await saves(page)).length, 1);

  await press('#runtime-sets summary');
  await press('[data-set-save=gdb]');
  await page.waitForFunction(() => /: saved\./.test(document.querySelector('#runtime-set-list').textContent));
  assert.equal(await focus(), 'gdb');
  await page.evaluate(() => { runtimeTest.courseRemoveFails = true; });
  await press('#runtime-remove');
  assert.match(await page.textContent('#runtime-remove-question'), /^Remove the saved copy of .* Linux stops first if it is running\./);
  await page.keyboard.press('Enter');
  await panelStatus(page, /^The saved copy of Linux was removed\. The course’s own offline copy could not be removed/);
  assert.equal(await focus(), 'runtime-offline-status');
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:saved')), null);
});

test('a focused control that goes away leaves the focus on the status line', {skip}, async t => {
  const page = await keepPage(t, {'test-wait': '1', ...KEEP_OFF});
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  await page.evaluate(() => localStorage.setItem('fake-hang', 'usage'));
  await page.focus('#runtime-keep');
  await page.keyboard.press('Space');
  await page.waitForFunction(() => document.querySelector('#runtime-keep-rows').hidden);
  assert.equal(await page.evaluate(() => document.activeElement.id), 'runtime-offline-status');
});

test('an add-on cannot be saved under a warning, and a refused keep choice reads back', {skip}, async t => {
  const page = await keepPage(t);
  await openSettings(page);
  await page.waitForFunction(() => !document.querySelector('#runtime-save').disabled);
  assert.equal(await page.isHidden('#runtime-persist'), true, 'nothing saved yet, so no line about losing it');
  // More than five seconds after the last click, the frame refuses the change.
  // (A click from page.evaluate would count as the learner's.)
  await page.evaluate(() => setTimeout(() => document.querySelector('#runtime-keep').click(), 6000));
  await page.waitForFunction(() => /needs a click/.test(document.querySelector('#runtime-offline-status').textContent), null,
    {timeout: 15000, polling: 1000});
  assert.equal(await page.isChecked('#runtime-keep'), true);
  await page.click('#app-status-close');
  await page.evaluate(() => localStorage.setItem('fake-site', 'suspended'));
  await openSettings(page);
  await page.waitForSelector('#runtime-warning:not([hidden])');
  assert.equal(await page.isDisabled('[data-set-save=gdb]'), true);
  assert.equal(await page.isDisabled('#runtime-save'), true);
  assert.equal(await page.isHidden('#runtime-retry'), true, 'the site did answer');
  assert.equal(await page.evaluate(() => runtimeTest.offline.save()), null, 'nor from the course');
  assert.deepEqual(await saves(page), []);
});

test('a runtime that cannot be reached: Try again, no greyed Save, and it works once the network is back', {skip}, async t => {
  const page = await open(t);
  await page.route('**/runtime-demo/**/frame.html', route => route.abort());
  await page.goto(await serve(t));
  await openSettings(page);
  await panelStatus(page, /^Linux could not be loaded\. Check your connection, then try again\.$/);
  await page.waitForSelector('#runtime-retry:not([hidden])');
  assert.deepEqual((await panel(page)).main, ['Try again']);
  await page.unroute('**/runtime-demo/**/frame.html');
  await page.focus('#runtime-retry');
  await page.keyboard.press('Enter');
  await canSave(page);
  assert.deepEqual((await panel(page)).main, ['Save Linux for offline use']);
});

test('Resume finishes the add-on that was paused, however early, and has Pause again', {skip}, async t => {
  for (const saved of [false, true]) {
    const page = await keepPage(t, {'fake-late-choice': '1', ...(saved ? {'fake-runtime-saved': 'complete',
      'fake-keep-state': JSON.stringify({kept: 100_000_000, chosen: []})} : {})});
    await openSettings(page);
    await page.waitForFunction(() => document.querySelector('[data-set-save=gdb]')?.disabled === false);
    await page.click('#runtime-sets summary');
    await page.click('[data-set-save=gdb]');
    await page.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 0);
    await page.click('#runtime-pause');
    await panelStatus(page, /^Saving is paused/);
    await canSave(page);
    const seen = await panel(page);
    assert.deepEqual(seen.main, ['Resume saving'], String(saved));
    assert.match(seen.size, saved ? /40 MB/ : /110 MB/, 'the size of the whole of that save');
    assert.equal(await page.textContent('#runtime-sets-left'), '');
    await page.click('#runtime-save');
    await page.waitForSelector('#runtime-pause:not([hidden])');
    assert.deepEqual((await panel(page)).main, ['Pause saving'], 'a resumed save can be paused too');
    await panelStatus(page, /every file was checked/);
    assert.deepEqual(await saves(page), [{sets: ['gdb']}, {sets: ['gdb']}]);
    assert.match(await page.textContent('#runtime-sets-state'), /Saved: GDB/);
  }
});

test('a save that the learner paused does not start again at the next visit', {skip}, async t => {
  const page = await keepPage(t);
  await openSettings(page);
  await canSave(page);
  await page.click('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 5);
  await page.click('#runtime-pause');
  await panelStatus(page, /^Saving is paused/);
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:saving')), null);
  await page.reload();
  assert.equal(await page.evaluate(() => runtimeTest.offline.resumed), false);
  assert.equal(await page.evaluate(() => localStorage.getItem('fake-runtime-saved')), 'partial');
});

test('a cut-off save carries on after a reading of the files that fails', {skip}, async t => {
  const page = await keepPage(t, {'runtime-test:runtime:offer': '"saved"'});
  await openSettings(page);
  await canSave(page);
  await page.click('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#runtime-progress-bar').value > 5);
  // The first look, and the one that decides, both misread the device.
  await page.evaluate(() => localStorage.setItem('fake-misread', '2'));
  await page.reload();
  assert.equal(await page.evaluate(() => runtimeTest.offline.resumed), true);
  await page.waitForFunction(() => localStorage.getItem('fake-runtime-saved') === 'complete');
  // One reading alone forgets nothing: that would also bring back the offer.
  assert.equal(await page.evaluate(() => localStorage.getItem('runtime-test:runtime:offer')), '"saved"');
});

test('without a connection the count stands still and the panel says why', {skip}, async t => {
  const page = await keepPage(t);
  await openSettings(page);
  await canSave(page);
  await page.click('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#runtime-progress-bar').value >= 5);
  // The frame goes on counting, as rc.2 does for files that it could not fetch.
  await page.evaluate(() => { Object.defineProperty(navigator, 'onLine', {configurable: true, get: () => window.connected ?? false});
    dispatchEvent(new Event('offline')); });
  await panelStatus(page, /There is no connection, so nothing more arrives\./);
  const line = await page.textContent('#runtime-offline-status');
  assert.match(line, /^Saving Linux: \d+ of 30 files/);
  await page.waitForTimeout(300);
  assert.equal(await page.textContent('#runtime-offline-status'), line);
  await page.evaluate(() => { window.connected = true; dispatchEvent(new Event('online')); });
  await panelStatus(page, /You can close this and keep working\.$/);
  await panelStatus(page, /every file was checked/);
});

test('space is a line only when it is short, or a save will not fit', {skip}, async t => {
  for (const [quota, expected] of [[10_000_000_000, null], [600_000_000, /^About 330 MB of space is left for this site\.$/],
    [300_000_000, /^About 30 MB of space is left for this site\. That is not enough for this save\.$/]]) {
    const page = await keepPage(t, {'fake-quota': String(quota), ...(quota === 300_000_000 ? {'test-exports': '1'} : {})});
    await openSettings(page);
    await canSave(page);
    if (expected) assert.match(await page.textContent('#runtime-storage'), expected);
    assert.equal(await page.isVisible('#runtime-storage'), Boolean(expected), String(quota));
    // What clearing the site's data removes is always there, before Remove.
    // It speaks of work not exported only where the course has an export.
    assert.match(await page.textContent('#runtime-clearing'), quota === 300_000_000 ? /work that you have not exported\.$/ : /your work in every course\.$/);
    assert.equal(await page.evaluate(() => Boolean(document.querySelector('#runtime-clearing').compareDocumentPosition(
      document.querySelector('#runtime-remove')) & Node.DOCUMENT_POSITION_FOLLOWING)), true);
    assert.equal(await page.isVisible('#runtime-clearing'), true);
  }
});

test('an add-on’s button says Save, and its whole name to a screen reader', {skip}, async t => {
  const page = await keepPage(t);
  await openSettings(page);
  await page.click('#runtime-sets summary');
  const button = page.locator('#runtime-set-list').getByRole('button', {name: 'Save GDB and Python 3.11', exact: true});
  assert.equal(await button.textContent(), 'Save');
});

test('files that could not be fetched do not count as saved', {skip}, async t => {
  const page = await keepPage(t, {'fake-save': 'lost', 'test-wait': '1'});
  await openSettings(page);
  await canSave(page);
  await page.click('#runtime-save');
  await panelStatus(page, /^Saving Linux: /);
  let most = 0;
  while (await page.isVisible('#runtime-pause')) most = Math.max(most, await page.evaluate(() => document.querySelector('#runtime-progress-bar').value));
  // The frame reports all 30. The panel stops soon after the tenth.
  assert.ok(most >= 10 && most < 27, String(most));
  assert.match(await page.textContent('#runtime-offline-status'), /^Saving stopped: 20 files could not be saved\./);
});

test('before the first file the panel says that the browser may be asking, and never blames the network alone', {skip}, async t => {
  const page = await keepPage(t, {'fake-save': 'ask', 'test-wait': '1'});
  await openSettings(page);
  await canSave(page);
  await page.click('#runtime-save');
  await panelStatus(page, /No file has arrived yet\. Your browser may be asking .* near the address bar and answer it\. Saving starts after either answer\./);
  assert.doesNotMatch(await page.textContent('#runtime-offline-status'), /network answers/);
  assert.equal(await page.isVisible('#runtime-pause'), true);
  // Answered: the count takes its place.
  await panelStatus(page, /^Saving Linux: \d+ of 30 files, .* You can close this and keep working\.$/);
  await panelStatus(page, /every file was checked/);
  // A browser that has agreed before asks nothing, so the line is the usual one.
  await page.evaluate(() => { localStorage.setItem('fake-persisted', '1'); localStorage.setItem('fake-save', 'stall');
    localStorage.setItem('fake-runtime-saved', 'none'); localStorage.setItem('fake-files', '0'); localStorage.removeItem('fake-keep-state'); });
  await page.reload();
  await openSettings(page);
  await canSave(page);
  await page.click('#runtime-save');
  await panelStatus(page, /No file has finished for a while\. The save carries on when the network answers\./);
});

test('a click just as a cut-off save carries on never makes it a save of everything', {skip}, async t => {
  // The frame gets the message only after the click, which the test forces.
  const page = await keepPage(t, {'fake-runtime-saved': 'partial', 'fake-keep-state': JSON.stringify({chosen: []}), 'fake-hold': 'save',
    'runtime-test:runtime:saving': JSON.stringify({version: 'v0.0.1', sets: [], bytes: 70_000_000})});
  await page.waitForFunction(() => globalThis.fakeRuntime?.held.length === 1);
  await page.mouse.click(5, 5);
  assert.equal(await page.evaluate(() => navigator.userActivation.isActive), true);
  await page.evaluate(() => { localStorage.removeItem('fake-hold'); fakeRuntime.held.shift()(); });
  await page.waitForFunction(() => localStorage.getItem('fake-runtime-saved') === 'complete');
  assert.deepEqual(await page.evaluate(() => JSON.parse(localStorage.getItem('fake-keep-state')).chosen), [], 'only what was agreed to');
  assert.deepEqual(await saves(page), [{resume: true}]);
  // Afterwards a click counts again: the add-on can be saved.
  await openSettings(page);
  await page.click('#runtime-sets summary');
  await page.click('#runtime-set-list button');
  await page.waitForFunction(() => /: saved\./.test(document.querySelector('#runtime-set-list').textContent));
});

test('a save that carries on after a reload can be paused, and is not sent where clicks would count', {skip}, async t => {
  const settings = {'fake-runtime-saved': 'partial', 'fake-keep-state': JSON.stringify({chosen: []}), 'fake-hold': 'save-files',
    'runtime-test:runtime:saving': JSON.stringify({version: 'v0.0.1', sets: [], bytes: 70_000_000})};
  const page = await keepPage(t, settings);
  await page.waitForFunction(() => globalThis.fakeRuntime?.held.length === 1);
  await openSettings(page);
  await page.click('#runtime-pause');
  await panelStatus(page, /^Saving is paused/);
  // Clicks cannot be kept out of the frame: nothing is sent, and the yes stays.
  const other = await keepPage(t);
  await other.addInitScript(() => { if (parent !== window) Object.preventExtensions(navigator); });
  await other.evaluate(values => { for (const [key, value] of Object.entries(values)) localStorage.setItem(key, value); }, settings);
  await other.reload();
  assert.equal(await other.evaluate(() => runtimeTest.offline.resumed), false);
  assert.deepEqual(await saves(other), []);
  assert.notEqual(await other.evaluate(() => localStorage.getItem('runtime-test:runtime:saving')), null);
});

test('a page that pins a refused version says that the course needs an update, and offers nothing that cannot help', {skip}, async t => {
  const page = await keepPage(t);
  await page.route('**/runtime.json', route => route.fulfill({json: {runtimes: [{tag: 'runtime-linux-v0.2.0-rc.1',
    runtime_url: new URL('/runtime-linux/v0.2.0-rc.1/', route.request().url()).href}]}}));
  await page.reload();
  await openSettings(page);
  await panelStatus(page, /^Linux cannot start here, because this course needs an update\. Trying again now will not help\./);
  const seen = await panel(page);
  assert.deepEqual(seen.main, []);
  await page.click('#app-status-close');
  await page.click('#build');
  await page.waitForFunction(() => /this course needs an update/.test(document.querySelector('#build-status').textContent +
    document.querySelector('#build-output').textContent));
  assert.equal(await page.locator('#runtime-recovery-dialog[open]').count(), 0, 'a reload cannot help');
});

test('Stop while Linux starts, then Build and run at once: the new run waits, says so, and works', {skip}, async t => {
  const page = await keepPage(t, {'fake-hold': 'start'});
  await page.click('#build');
  const intro = page.locator('#code-runner-intro-dialog[open]');
  await intro.waitFor();
  await intro.getByRole('button', {name: 'Back to lesson'}).click();
  await page.waitForFunction(() => fakeRuntime.held.length === 1);
  const stopAndRun = async () => {
    await page.click('#code-runner-open');
    await page.click('[data-runner-stop]');
    await page.click('[data-runner-close]');
    await page.click('#build');
  };
  // Twice, so that a run that only waited is stopped too.
  await stopAndRun();
  const says = /^Stopping the earlier start of Linux\. Then it starts again for this run…$/;
  await page.waitForFunction(source => new RegExp(source).test(document.querySelector('#build-status').textContent), says.source);
  await stopAndRun();
  await page.waitForFunction(source => new RegExp(source).test(document.querySelector('#build-status').textContent), says.source);
  assert.match(await page.textContent('[data-runner-status]'), says);
  assert.equal(await page.textContent('#build-output'), '');
  const sent = async () => (await frameCalls(page)).map(call => call.cmd).filter(cmd => ['start', 'stop', 'run'].includes(cmd));
  assert.deepEqual(await sent(), ['start', 'stop'], 'the stop goes out at once, and no second start');
  await page.evaluate(() => { localStorage.removeItem('fake-hold'); fakeRuntime.held.shift()(); });
  await page.waitForFunction(() => /ran: \.\/program/.test(document.querySelector('#build-output').textContent));
  assert.deepEqual(await sent(), ['start', 'stop', 'stop', 'start', 'run', 'run']);
});

test('a start that never ends does not hold up the next run for ever', {skip}, async t => {
  const page = await keepPage(t, {'fake-hold': 'start', 'test-wait': '1'});
  await page.click('#build');
  await page.locator('#code-runner-intro-dialog[open]').getByRole('button', {name: 'Back to lesson'}).click();
  await page.waitForFunction(() => fakeRuntime.held.length === 1);
  await page.evaluate(() => {
    globalThis.stuck = document.querySelector('iframe.lab-runtime-frame');
    localStorage.removeItem('fake-hold');
    document.querySelector('[data-runner-stop]').click();
  });
  await page.click('#build');
  await page.waitForFunction(() => /ran: \.\/program/.test(document.querySelector('#build-output').textContent));
  assert.equal(await page.locator('iframe.lab-runtime-frame').count(), 1);
  // The fake would start again in the stuck frame too, which a real one cannot do.
  assert.equal(await page.evaluate(() => stuck.isConnected), false, 'a new frame took the place of the stuck one');
});

test('nothing in Settings moves once it can be tapped, on a phone, a tablet and a large screen, also when it opens again', {skip}, async t => {
  for (const [width, height, slow] of [[390, 740, 100], [820, 1180, 100], [1280, 800, 100], [1920, 1080, 100], [390, 740, 2600], [1280, 800, 2600]]) {
    const page = await keepPage(t, {'fake-hold': 'usage,status'});
    await page.setViewportSize({width, height});
    // Each control's place, from the first moment it can be used.
    await page.evaluate(() => {
      const dialog = document.querySelector('#app-status-dialog'), first = new Map();
      window.moved = [];
      window.seen = first;
      const look = () => {
        if (dialog.open) for (const node of dialog.querySelectorAll('button, input, summary')) {
          if (node.disabled || !node.checkVisibility({visibilityProperty: true})) { first.delete(node); continue; }
          const {x, y} = node.getBoundingClientRect(), was = first.get(node);
          if (!was) first.set(node, {x, y});
          else if (Math.abs(was.x - x) > 1 || Math.abs(was.y - y) > 1) moved.push([node.id || node.value || node.textContent, Math.round(x - was.x), Math.round(y - was.y)]);
        }
        requestAnimationFrame(look);
      };
      look();
    });
    await openSettings(page);
    await page.waitForTimeout(150);
    const before = await page.evaluate(() => document.querySelector('#app-status-dialog').offsetHeight);
    // The device's files are read, and only later the site's status: soon, or
    // so slowly that the choices show before it.
    for (const wait of [100, slow]) {
      await page.waitForFunction(() => fakeRuntime.held.length === 1);
      await page.waitForTimeout(wait);
      await page.evaluate(() => fakeRuntime.held.shift()());
    }
    await canSave(page);
    await page.waitForTimeout(200);
    const after = await page.evaluate(() => [document.querySelector('#app-status-dialog').offsetHeight, moved, seen.size]);
    assert.ok(after[0] > before + 60, `${width}: the panel did grow, from ${before} to ${after[0]}`);
    assert.ok(after[2] >= 4, String(after[2]));
    assert.deepEqual(after[1].slice(0, 4), [], `${width} by ${height}, ${slow} ms`);
    // Closed, and opened again after a visit that kept its first files, turned
    // keeping off and took most of the space: up to three lines more.
    await page.evaluate(() => {
      localStorage.setItem('fake-hold', 'usage');
      localStorage.setItem('fake-keep-state', JSON.stringify({kept: 60_000_000, keep: false}));
      localStorage.setItem('fake-quota', '300000000');
    });
    await page.click('#app-status-close');
    await page.evaluate(() => { moved.length = 0; seen.clear(); });
    await openSettings(page);
    await page.waitForFunction(() => fakeRuntime.held.length === 1);
    await page.waitForTimeout(slow);
    await page.evaluate(() => fakeRuntime.held.shift()());
    await page.waitForFunction(() => /Nothing more is kept/.test(document.querySelector('#runtime-kept').textContent));
    await canSave(page);
    await page.waitForTimeout(200);
    // A device that takes over two seconds to answer shows the choices first.
    if (slow < 2000) assert.deepEqual(await page.evaluate(() => moved.slice(0, 4)), [], `${width} by ${height}, opened again`);
  }
});
