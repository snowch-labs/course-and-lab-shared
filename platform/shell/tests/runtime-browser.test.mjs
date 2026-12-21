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
const frameCounts = page => page.frames().find(frame => frame.url().endsWith('/frame.html')).evaluate(() => ({...counts}));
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
  await page.frames().find(frame => frame.url().endsWith('/frame.html')).waitForFunction(() => counts.stop === 1);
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

test('App status saves the runtime on a click, with progress in the header, and removes it after a warning', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await page.click('#app-status-open');
  await page.waitForFunction(() => /not saved/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.equal(await page.textContent('#runtime-size'), 'About 320 MB.');
  // The source items beside Save (RRC-8, RRC-15).
  const items = await page.locator('#runtime-sources li').allTextContents();
  assert.ok(items.some(text => /notices/.test(text)) && items.some(text => /source\.tar\.gz, 12 bytes/.test(text)));
  assert.ok(items.some(text => /release/.test(text)) && items.some(text => /Report/.test(text)));
  assert.match(items.at(-1), /Offline archive, 1,110,272,000 bytes\. SHA-256 3b02/);
  assert.equal(await page.isVisible('#runtime-sources-link'), true);
  assert.match(await page.textContent('#runtime-clearing'), /every course’s offline copy and the saved Linux/);

  await page.click('#runtime-save');
  await page.waitForFunction(() => document.querySelector('#app-status-open').dataset.runtimeState === 'busy');
  await page.waitForSelector('#app-status-open .lab-header-badge[data-badge="busy"]', {state: 'attached'});
  await page.waitForFunction(() => /Saving Linux: \d+ of 30 files/.test(document.querySelector('#runtime-progress-text').textContent));
  await page.waitForFunction(() => /every file was checked/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.equal(await page.getAttribute('#app-status-open', 'data-runtime-state'), 'saved');
  assert.equal(await page.isHidden('#runtime-progress'), true);

  await page.click('#runtime-remove');
  assert.match(await page.textContent('#runtime-remove-confirmation'),
    /Your code and progress are kept\. Other courses on this site that use runtime-demo v0\.0\.1 will download it again\./);
  await page.click('#runtime-confirm-remove');
  await page.waitForFunction(() => /was removed/.test(document.querySelector('#runtime-offline-status').textContent));
  assert.equal(await page.evaluate(() => localStorage.getItem('fake-runtime-saved')), null);

  // A save that no click started is refused by the frame, in plain words.
  await page.evaluate(() => setTimeout(() => document.querySelector('#runtime-save').click(), 6000));
  await page.waitForFunction(() => /Saving needs a click/.test(document.querySelector('#runtime-offline-status').textContent),
    null, {timeout: 15000});
  assert.equal(await page.evaluate(() => localStorage.getItem('fake-runtime-saved')), null);
});

test('the panel link and the header link open the collapsed source block', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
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
  await page.evaluate(() => { document.querySelector('.source-details').open = false; });
  await page.click('#app-status-open');
  await page.click('#runtime-sources-link');
  assert.equal(await page.evaluate(() => document.querySelector('#app-status-dialog').open), false);
  assert.equal(await page.evaluate(() => document.querySelector('.source-details').open), true);
});

test('failures reach the learner in plain words, with no addresses', {skip}, async t => {
  const page = await open(t);
  const url = await serve(t);
  await page.goto(url);
  for (const [mode, expected] of [['withdrawn', /This version of Linux was withdrawn, so it cannot start/],
    ['crash', /Linux stopped unexpectedly/], ['damaged', /The saved copy of Linux is damaged/],
    ['crash-event', /Linux stopped: it needs a file that is not saved on this device/]]) {
    await page.evaluate(value => localStorage.setItem('fake-runtime-mode', value), mode);
    await page.goto(url + '?' + mode);
    const output = await build(page);
    assert.match(output, expected, mode);
    assert.doesNotMatch(output, /https?:|\.mjs|usr\/lib/, mode);
    if (mode === 'withdrawn') {
      await page.click('#app-status-open');
      await page.waitForSelector('#runtime-warning:not([hidden])');
      assert.equal(await page.isDisabled('#runtime-save'), true, 'no Save for a withdrawn version');
      await page.keyboard.press('Escape');
    }
    if (mode === 'damaged') {
      // The copy reads as saved until the start finds it damaged.
      await page.evaluate(() => localStorage.setItem('fake-runtime-saved', 'complete'));
      await page.click('#app-status-open');
      await page.waitForFunction(() => /incomplete/.test(document.querySelector('#runtime-offline-status').textContent));
      assert.equal(await page.textContent('#runtime-save'), 'Save again to finish');
      await page.keyboard.press('Escape');
      await page.evaluate(() => localStorage.removeItem('fake-runtime-saved'));
    }
  }
  await page.evaluate(() => localStorage.setItem('fake-runtime-mode', 'suspended'));
  await page.goto(url + '?suspended');
  await page.click('#app-status-open');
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
  }), ['Linux is saved on this device for offline use.', 'partial', 'Save again to finish',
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
  }), ['Save Linux for offline use', 'The saved copy of Linux is incomplete. Save again to finish it; saved files are kept.',
    'Save again to finish', 'partial', 'complete']);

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

  // A save of 1,216 files: the progress bar shows each file; the status
  // line is announced about a dozen times, not once a file.
  const announced = await page.evaluate(async () => {
    const {api} = harness.mount('progress', {runtime: {total: 1216}});
    const status = api.section.querySelector('#runtime-offline-status');
    const texts = [];
    const observer = new MutationObserver(() => texts.push(status.textContent));
    observer.observe(status, {childList: true, characterData: true, subtree: true});
    const bar = api.section.querySelector('#runtime-progress-bar');
    let most = 0;
    const watcher = new MutationObserver(() => { most = Math.max(most, bar.value); });
    watcher.observe(api.section.querySelector('#runtime-progress-text'), {childList: true, characterData: true, subtree: true});
    await api.save();
    await new Promise(resolve => setTimeout(resolve, 0));
    observer.disconnect();
    watcher.disconnect();
    return {texts, most, note: api.section.querySelector('#runtime-progress-text').textContent};
  });
  assert.equal(announced.most, 1216);
  assert.equal(announced.note, 'Saving Linux: 1,216 of 1,216 files.');
  assert.ok(announced.texts.length >= 10 && announced.texts.length <= 16, String(announced.texts.length));
  assert.equal(announced.texts.at(-1), 'Linux is saved for offline use, and every file was checked.');

  // On a 320 px phone the source list wraps inside App status and the
  // panel's Source and licences link is a full-size target.
  await page.setViewportSize({width: 320, height: 640});
  assert.deepEqual(await page.evaluate(() => {
    const dialog = document.querySelector('#progress');
    dialog.showModal();
    const link = dialog.querySelector('#runtime-sources-link');
    return [dialog.scrollWidth <= dialog.clientWidth, link.getBoundingClientRect().height >= 44];
  }), [true, true]);
});
