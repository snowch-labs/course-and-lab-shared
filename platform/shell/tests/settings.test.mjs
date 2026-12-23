// SPDX-License-Identifier: MIT
// The Settings control and its panel, in a browser on the runtime fixture
// (fixtures/runtime): the theme group and what it stores, the badge and the
// status in the control's name, a course's own row, and courses that still
// bring a theme control of their own. Skips if Playwright is missing.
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
const KEY = '/course/:header-theme';

// change edits the course's page before it is served.
async function serve(t, change = html => html) {
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const send = (body, file) => response.writeHead(200, {'Content-Type': types[file.split('.').at(-1)] ?? 'text/plain'}).end(body);
    try {
      if (path.includes('..')) throw Error();
      if (path.startsWith('/runtime-demo/')) return send(await readFile(join(fixture, path)), path);
      const name = path.slice('/course/'.length) || 'index.html';
      if (name === 'index.html') return send(change(await readFile(join(fixture, name), 'utf8')), name);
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
const gear = '#app-status-open', panel = '#app-status-dialog';
const ready = page => page.waitForSelector(gear + '.lab-header-control:not(:disabled)');
async function show(page, url) { await page.goto(url); await ready(page); await page.click(gear); }
const theme = page => page.evaluate(() => ({page: document.documentElement.dataset.theme, scheme: document.documentElement.style.colorScheme,
  choice: document.querySelector('#settings-theme :checked')?.value ?? null}));
const pick = (page, name) => page.locator(panel).getByRole('radio', {name, exact: true}).click();
const stored = (page, key) => page.evaluate(name => [localStorage.getItem(name), sessionStorage.getItem(name)], key);

test('one gear opens one native modal: theme, then the offline copy; nothing about sources moves into it', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t)); await ready(page);
  assert.equal(await page.locator('header [data-symbol="settings"]').count(), 1);
  assert.deepEqual(await page.locator('header .site-nav > *').evaluateAll(nodes => nodes.filter(node => node.getClientRects().length).map(node => node.dataset.headerAction)),
    ['runner', 'manuals', 'settings']);
  assert.equal(await page.locator('main a[data-source-link]').isVisible(), true, 'Source and licences is beside Build and run');
  await page.keyboard.press('Tab');
  await page.locator(gear).focus(); await page.keyboard.press('Enter');
  assert.equal(await page.locator(panel).evaluate(node => node.matches(':modal')), true);
  assert.equal(await page.getByRole('dialog', {name: 'Settings', exact: true}).count(), 1);
  const group = page.getByRole('group', {name: 'Theme', exact: true});
  assert.deepEqual(await group.getByRole('radio').evaluateAll(nodes => nodes.map(node => node.parentElement.textContent)), ['Light', 'Dark', 'Same as device']);
  assert.equal(await page.evaluate(() => Boolean(document.querySelector('#settings-theme').compareDocumentPosition(document.querySelector('#course-status')) & Node.DOCUMENT_POSITION_FOLLOWING)), true);
  await page.keyboard.press('Escape');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'app-status-open');
});

test('the theme applies at once, is kept, and follows the device again when asked', {skip}, async t => {
  const page = await open(t, {colorScheme: 'light'}), url = await serve(t);
  await show(page, url);
  assert.deepEqual(await theme(page), {page: 'light', scheme: 'light', choice: 'device'});
  await pick(page, 'Dark');
  assert.deepEqual(await theme(page), {page: 'dark', scheme: 'dark', choice: 'dark'});
  assert.equal(await page.locator(panel).evaluate(node => node.open), true, 'a choice does not close the panel');
  await page.reload(); await ready(page);
  assert.deepEqual(await theme(page), {page: 'dark', scheme: 'dark', choice: 'dark'});
  await page.emulateMedia({colorScheme: 'dark'}); await page.emulateMedia({colorScheme: 'light'});
  assert.equal((await theme(page)).page, 'dark', 'a choice does not follow the device');
  await page.click(gear); await pick(page, 'Same as device');
  assert.deepEqual(await theme(page), {page: 'light', scheme: 'light', choice: 'device'});
  assert.deepEqual(await stored(page, KEY), [null, null], 'nothing is left that would hold the old choice');
  await page.emulateMedia({colorScheme: 'dark'});
  await page.waitForFunction(() => document.documentElement.dataset.theme === 'dark');
  await page.reload(); await ready(page);
  assert.deepEqual(await theme(page), {page: 'dark', scheme: 'dark', choice: 'device'});
});

test('the keyboard moves through the theme group and out of it', {skip}, async t => {
  const page = await open(t, {colorScheme: 'light'});
  await show(page, await serve(t));
  await page.locator(panel).getByRole('radio', {name: 'Same as device'}).focus();
  await page.keyboard.press('ArrowUp');
  assert.deepEqual(await theme(page), {page: 'dark', scheme: 'dark', choice: 'dark'});
  await page.keyboard.press('ArrowUp');
  assert.equal((await theme(page)).choice, 'light');
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.closest('#settings-theme')), null, 'one Tab stop for the group');
});

test('a learner who already chose a theme keeps it, under the usual key or the course\'s own', {skip}, async t => {
  for (const [query, key, session] of [['', KEY, 'dark'], ['?theme-key', 'runtime-test-theme', null]]) {
    const page = await open(t, {colorScheme: 'light'}, {[key]: 'dark'}), url = await serve(t) + query;
    await show(page, url);
    assert.deepEqual(await theme(page), {page: 'dark', scheme: 'dark', choice: 'dark'}, key);
    await pick(page, 'Light');
    assert.deepEqual(await stored(page, key), ['light', query ? null : 'light']);
    await pick(page, 'Dark');
    assert.deepEqual(await stored(page, key), ['dark', session], 'the value a course already reads');
    await pick(page, 'Same as device');
    assert.deepEqual(await stored(page, key), [null, null]);
    assert.deepEqual(page.warnings, []);
  }
});

test('without browser storage the choice lasts for the visit', {skip}, async t => {
  const page = await open(t, {colorScheme: 'light'});
  await page.addInitScript(() => { for (const name of ['getItem', 'setItem', 'removeItem']) {
    const real = Storage.prototype[name];
    Storage.prototype[name] = function (key, ...rest) { if (key.endsWith('header-theme')) throw new DOMException('refused'); return real.call(this, key, ...rest); };
  } });
  await show(page, await serve(t));
  await pick(page, 'Dark');
  assert.equal((await theme(page)).page, 'dark');
  await pick(page, 'Same as device');
  assert.equal((await theme(page)).page, 'light');
});

test('the gear carries the badge, and its name says the same', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t)); await ready(page);
  const seen = () => page.evaluate(selector => new Promise(done => requestAnimationFrame(() => {
    const node = document.querySelector(selector);
    done([node.querySelector('.lab-header-badge')?.dataset.badge ?? null, node.getAttribute('aria-label')]);
  })), gear);
  const state = (offline, runtime) => page.evaluate(([selector, offline, runtime]) => {
    const {dataset} = document.querySelector(selector);
    if (offline) dataset.offlineState = offline; else delete dataset.offlineState;
    dataset.runtimeState = runtime;
  }, [gear, offline, runtime]);
  for (const [offline, runtime, badge, name] of [
    [null, 'none', null, 'Settings'],
    [null, 'saved', null, 'Settings: Linux is saved on this device'],
    [null, 'busy', 'busy', 'Settings: saving for offline use'],
    ['neutral', 'none', 'neutral', 'Settings: not saved for offline use'],
    ['saved', 'saved', 'saved', 'Settings: saved for offline use'],
    ['saved', 'busy', 'busy', 'Settings: saving for offline use'],
    ['busy', 'none', 'busy', 'Settings: saving for offline use'],
    ['paused', 'none', 'paused', 'Settings: saving paused'],
    ['update', 'none', 'update', 'Settings: update available'],
    ['unavailable', 'none', 'unavailable', 'Settings: offline copy unavailable'],
  ]) {
    await state(offline, runtime);
    assert.deepEqual(await seen(), [badge, name]);
  }
  assert.match(await page.getAttribute(gear, 'title'), /^Settings: Online\. Online only/);
});

test('a course can put a row of its own between the theme and the offline copy', {skip}, async t => {
  const page = await open(t);
  await show(page, await serve(t));
  const rows = page.locator('#settings-course-rows');
  assert.equal(await rows.isVisible(), false, 'an empty place takes no room');
  await page.evaluate(() => { document.querySelector('#settings-course-rows').innerHTML = '<label>Example <select><option>One</option></select></label>'; });
  const tops = await page.evaluate(() => ['#settings-theme', '#settings-course-rows', '#course-status'].map(part => document.querySelector(part).getBoundingClientRect()).map(box => [box.top, box.bottom]));
  assert.ok(tops[0][1] < tops[1][0] && tops[1][1] < tops[2][0], JSON.stringify(tops));
});

const themeButton = `<button type="button" class="button" id="theme">Theme</button>
<script>addEventListener('DOMContentLoaded', () => {
  const root = document.documentElement;
  root.dataset.theme = localStorage.getItem('old-theme') || 'light';
  document.querySelector('#theme').addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('old-theme', root.dataset.theme);
  });
});</script>`;
const before = extra => html => html.replace('<button type="button" id="app-status-open">', extra + '$&');

test('a course that keeps its own theme button: it leaves the header, still does the work, and a warning says so', {skip}, async t => {
  const page = await open(t, {}, {'old-theme': 'dark'}), url = await serve(t, before(themeButton));
  await show(page, url);
  assert.equal(await page.locator('#theme').isVisible(), false);
  assert.deepEqual(await page.locator('#settings-theme input').evaluateAll(nodes => nodes.map(node => node.value)), ['light', 'dark']);
  assert.equal((await theme(page)).choice, 'dark', 'the learner\'s choice');
  await pick(page, 'Light');
  assert.equal((await theme(page)).page, 'light');
  assert.equal((await stored(page, 'old-theme'))[0], 'light', 'the course\'s own handler stored it');
  await pick(page, 'Light');
  assert.equal((await theme(page)).page, 'light', 'the same choice again changes nothing');
  assert.deepEqual(await stored(page, KEY), [null, null], 'the shell adds no second key');
  await page.reload(); await ready(page);
  assert.equal((await theme(page)).choice, 'light');
  assert.equal(page.warnings.length, 2);
  assert.match(page.warnings[0], /no "same as device" choice/);
  await page.goto(url + '?theme-key&old-text'); await ready(page);
  assert.match(page.warnings.join('\n'), /themeKey is ignored/);
  assert.match(page.warnings.join('\n'), /text options are ignored: offline\./);
});

test('a course that keeps its own theme list has all three choices, and one theme control', {skip}, async t => {
  const list = `<label>Theme <select class="theme-toggle"><option value="auto">Auto</option><option value="light">Light</option><option value="dark">Dark</option></select></label>
<script>addEventListener('DOMContentLoaded', () => document.querySelector('.theme-toggle').addEventListener('change', event => {
  localStorage.setItem('old-theme', event.target.value);
  if (event.target.value === 'auto') delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = event.target.value;
}));</script>`;
  const page = await open(t, {colorScheme: 'light'});
  await show(page, await serve(t, before(list)));
  assert.equal(await page.locator('header select').isVisible(), false);
  for (const [name, value, choice] of [['Dark', 'dark', 'dark'], ['Same as device', 'auto', 'device'], ['Light', 'light', 'light']]) {
    await pick(page, name);
    assert.equal((await stored(page, 'old-theme'))[0], value);
    assert.equal((await theme(page)).choice, choice);
  }
  assert.deepEqual(page.warnings, []);
});

// A page of its own, for the parts of a course the fixture does not have.
const bare = (header, options, body = '') => `<!doctype html><html lang="en"><title>Bare</title><link rel="stylesheet" href="app-status.css">
<header><a class="brand" href="./">Bare course</a><nav class="site-nav">${header}</nav></header>${body}
<script type="module">import {mountHeaderControls} from './header-controls.mjs'; mountHeaderControls(${options});</script></html>`;

test('a course without App status gets the gear and a panel for the theme', {skip}, async t => {
  for (const [header, options, choices] of [[themeButton, '{}', 2], ['', '{themeKey: "bare-theme"}', 3]]) {
    const page = await open(t, {colorScheme: 'light'});
    await show(page, await serve(t, () => bare(header, options)));
    assert.equal(await page.getByRole('dialog', {name: 'Settings', exact: true}).count(), 1);
    assert.equal(await page.getByRole('radio').count(), choices);
    await pick(page, 'Dark');
    assert.equal((await theme(page)).page, 'dark');
    await page.locator(panel).getByRole('button', {name: 'Close'}).click();
    assert.equal(await page.evaluate(() => document.activeElement.id), 'app-status-open');
  }
});

test('an App status control without a dialog keeps the course\'s theme control in the header, with a warning', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t, () => bare(themeButton + '<button type="button" id="app-status-open">App status</button>', '{}')));
  await ready(page);
  assert.equal(await page.locator('#theme').isVisible(), true);
  assert.match(page.warnings.join(), /has no dialog/);
});

test('a page with neither control is left alone', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t, () => bare('', '{}')));
  await page.waitForSelector('[data-header-brand], .brand');
  assert.equal(await page.locator('header button').count(), 0);
  assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), undefined);
});

for (const colorScheme of ['light', 'dark'])
  test(`the panel fits the screen with full targets, from 320 to 1280 px and at 200% text, ${colorScheme}`, {skip}, async t => {
    const page = await open(t, {colorScheme});
    await show(page, await serve(t, html => html.replace('font:16px/1.6', 'font:1rem/1.6')
      .replace('<style>', '<style>:root[data-theme=dark] { --page:#122122; --paper:#1c302f; --ink:#edf4e7; --muted:#b9cbc6; --line:#57706e; --accent:#ffad84; --on-accent:#122122; }')));
    for (const width of [320, 360, 390, 430, 820, 1280]) for (const scale of [100, 200]) {
      await page.setViewportSize({width, height: 844});
      await page.evaluate(size => { document.documentElement.style.fontSize = size + '%'; }, scale);
      const found = await page.evaluate(selector => {
        const dialog = document.querySelector(selector), box = dialog.getBoundingClientRect();
        return {left: box.left, right: innerWidth - box.right, top: box.top, bottom: innerHeight - box.bottom, sideways: dialog.scrollWidth - dialog.clientWidth,
          targets: [...dialog.querySelectorAll('.settings-choices label')].map(node => node.getBoundingClientRect().height),
          words: [...dialog.querySelectorAll('.settings-choices label')].every(node => node.scrollWidth <= node.clientWidth + 1)};
      }, panel);
      const detail = `${width} px, ${scale}%: ${JSON.stringify(found)}`;
      assert.ok(Math.min(found.left, found.right, found.top, found.bottom) >= 0 && found.sideways <= 0 && found.words, detail);
      assert.ok(found.targets.length === 3 && Math.min(...found.targets) >= 44, detail);
    }
    assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), colorScheme);
  });

test('the panel shows one primary action when the course and Linux can both be saved', {skip}, async t => {
  const page = await open(t);
  await show(page, await serve(t));
  const primary = () => page.evaluate(selector => [...document.querySelectorAll(selector + ' button')].filter(node => node.getClientRects().length &&
    getComputedStyle(node).backgroundColor === 'rgb(20, 102, 83)').map(node => node.id), panel);
  await page.click('#runtime-look');
  await page.waitForSelector('#runtime-save', {state: 'visible'});
  assert.deepEqual(await primary(), ['runtime-save']);
  await page.evaluate(() => document.querySelector('#course-status').insertAdjacentHTML('beforeend', '<button id="download-update" class="primary" type="button">Save offline copy</button>'));
  assert.deepEqual(await primary(), ['download-update']);
});

// ---- A course's own choice, and the offer after slow builds ----

test('a course adds a choice of its own: labelled, described, kept by the course, and undone when it is not kept', {skip}, async t => {
  const page = await open(t), url = await serve(t) + '?compiler';
  await show(page, url);
  const group = page.getByRole('group', {name: 'Compiler', exact: true});
  const radio = name => group.getByRole('radio', {name, exact: true});
  assert.equal(await group.getByRole('radio').count(), 2);
  assert.equal(await radio('GCC').isChecked(), true);
  assert.equal(await radio('TinyCC').evaluate(node => document.getElementById(node.getAttribute('aria-describedby')).textContent), 'Builds faster. Points out fewer mistakes.');
  await radio('TinyCC').click();
  assert.equal((await stored(page, 'runtime-test:compiler'))[0], 'tinycc');
  assert.equal((await theme(page)).choice, 'device', 'the theme is another group');
  await page.reload(); await ready(page); await page.click(gear);
  assert.equal(await radio('TinyCC').isChecked(), true);
  // A choice the browser refuses to keep goes back, and says so.
  await page.evaluate(() => { runtimeTest.refuse = true; });
  await radio('GCC').click();
  assert.equal(await radio('TinyCC').isChecked(), true);
  assert.match(await group.getByRole('status').textContent(), /did not keep this choice/);
  // A change made elsewhere, and a note that depends on the lesson.
  await page.evaluate(() => { runtimeTest.compiler.set('gcc'); runtimeTest.compiler.note('This lesson uses GCC.'); });
  assert.equal(await radio('GCC').isChecked(), true);
  assert.equal(await group.getByText('This lesson uses GCC.').isVisible(), true);
  assert.equal(await group.getByRole('status').textContent(), '');
  for (const width of [320, 390, 820]) {
    await page.setViewportSize({width, height: 844});
    assert.deepEqual(await page.evaluate(selector => { const dialog = document.querySelector(selector);
      return [dialog.scrollWidth <= dialog.clientWidth, [...dialog.querySelectorAll('#settings-compiler label')].every(node => node.offsetHeight >= 44)]; }, panel), [true, true]);
  }
});

test('a wrong choice row is refused with its reason', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t) + '?compiler'); await ready(page);
  const refusal = options => page.evaluate(async given => {
    const {mountSettingsChoice} = await import('./settings-choice.mjs');
    try { mountSettingsChoice({label: 'L', options: [{value: 'a', label: 'A'}, {value: 'b', label: 'B'}], value: 'a', onChange() {}, ...given}); return 'mounted'; }
    catch (error) { return error.message; }
  }, options);
  assert.match(await refusal({id: 'theme'}), /id of its own/);
  assert.match(await refusal({id: 'compiler'}), /already a "compiler" row/);
  assert.match(await refusal({id: 'x', value: 'c'}), /"c" is not one of the options/);
  assert.match(await refusal({id: 'x', options: [{value: 'a', label: 'A'}]}), /two or more options/);
  assert.equal(await refusal({id: 'x'}), 'mounted');
});

const built = (page, ...times) => page.evaluate(all => all.map(ms => runtimeTest.slow.built(ms)), times);
const offer = page => page.locator('.slow-build-offer');
async function lesson(t, storage) {
  const page = await open(t, {}, storage), url = await serve(t) + '?compiler';
  await page.goto(url); await ready(page);
  return page;
}

test('three slow builds in a row bring one offer under Output, and the focus stays', {skip}, async t => {
  const page = await lesson(t);
  await page.focus('#source');
  assert.deepEqual(await built(page, 8000, 9000, 7999, 8000), [false, false, false, false], 'a quick build starts the count again');
  assert.deepEqual(await built(page, NaN, undefined, 8000, 8000), [false, false, false, true], 'a build without a time is not counted');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'source');
  assert.equal(await page.evaluate(() => document.querySelector('#build-output').nextElementSibling.matches('.slow-build-offer')), true);
  assert.equal(await offer(page).getByRole('status').textContent(), 'Builds are slow on this device. Switch to the faster compiler? It points out fewer mistakes in your code.');
  assert.deepEqual(await built(page, 9000, 9000), [false, false], 'one notice, not three');
  assert.equal(await offer(page).count(), 1);
  // Switch: the choice is made, Settings shows it, and the notice says where.
  await offer(page).getByRole('button', {name: 'Switch', exact: true}).click();
  assert.equal((await stored(page, 'runtime-test:compiler'))[0], 'tinycc');
  assert.equal(await page.locator('#settings-compiler :checked').getAttribute('value'), 'tinycc');
  assert.match(await offer(page).textContent(), /^Your next build uses the faster compiler\. You can change this in Settings\.$/);
  assert.equal(await page.evaluate(() => document.activeElement.closest('.slow-build-offer') !== null), true, 'the learner is still at the notice');
});

test('Not now is for good, also after a reload and in another tab', {skip}, async t => {
  const page = await lesson(t);
  await built(page, 9000, 9000, 9000);
  const other = await page.context().newPage();
  await other.goto(page.url()); await ready(other);
  await offer(page).getByRole('button', {name: 'Not now', exact: true}).click();
  assert.equal((await stored(page, 'runtime-test:compiler'))[0], null);
  assert.deepEqual(await built(page, 9000, 9000, 9000, 9000), [false, false, false, false]);
  assert.deepEqual(await built(other, 9000, 9000, 9000), [false, false, false]);
  await page.reload(); await ready(page);
  assert.deepEqual(await built(page, 9000, 9000, 9000), [false, false, false]);
});

test('an open offer goes when the learner picks the faster compiler in Settings', {skip}, async t => {
  const page = await open(t, {}, {});
  await page.goto(await serve(t) + '?compiler');
  await page.waitForFunction(() => globalThis.runtimeTest?.slow);
  assert.deepEqual(await built(page, 9000, 9000, 9000), [false, false, true]);
  assert.equal(await offer(page).count(), 1);
  await page.click(gear);
  await page.locator('#settings-compiler').getByRole('radio', {name: 'GCC'}).check();
  assert.equal(await offer(page).count(), 1);
  await page.locator('#settings-compiler').getByRole('radio', {name: 'TinyCC'}).check();
  assert.equal(await offer(page).count(), 0);
});

test('no offer where the switch would not help, or while another offer waits', {skip}, async t => {
  const page = await lesson(t);
  await page.evaluate(() => { runtimeTest.needsGcc = true; });
  assert.deepEqual(await built(page, 9000, 9000, 9000), [false, false, false], 'a lesson that needs GCC, or no TinyCC');
  await page.evaluate(() => { runtimeTest.needsGcc = false;
    document.querySelector('#build-status').insertAdjacentHTML('afterend', '<div class="runtime-offer" data-state="open">Save?</div>'); });
  assert.deepEqual(await built(page, 9000), [false], 'the offer to save comes first');
  await page.evaluate(() => { document.querySelector('.runtime-offer').dataset.state = 'done'; });
  assert.deepEqual(await built(page, 9000), [true]);
  // A switch that is not kept changes nothing and says so.
  await page.evaluate(() => { runtimeTest.refuse = true; });
  await offer(page).getByRole('button', {name: 'Switch', exact: true}).click();
  assert.match(await offer(page).textContent(), /did not keep this choice, so nothing changed/);
  assert.equal(await page.locator('#settings-compiler :checked').getAttribute('value'), 'gcc');
  assert.deepEqual(await built(page, 9000, 9000, 9000), [false, false, false], 'not while the learner reads the answer');
  await page.focus('#source');
  assert.deepEqual(await built(page, 9000), [true]);
  assert.equal(await offer(page).count(), 1, 'the new offer replaces the answered one');
});

test('the course sets the limit and the count', {skip}, async t => {
  const page = await lesson(t);
  assert.deepEqual(await page.evaluate(async () => {
    const {mountSlowBuildOffer} = await import('./slow-build-offer.mjs');
    const own = mountSlowBuildOffer({appId: 'own', after: () => document.querySelector('#build-output'), available: () => true, onSwitch() {}, slowMs: 100, inARow: 2, text: {offer: 'Own words?'}});
    return [own.built(99), own.built(100), own.built(100), document.querySelector('.slow-build-offer p').textContent];
  }), [false, false, true, 'Own words?']);
});

// ---- The runner panel ----

test('starting from the runner panel keeps the focus in it, and Escape returns to the header', {skip}, async t => {
  const page = await open(t, {}, {'fake-hold': 'start', 'runtime-test:code-runner-intro:1': '1'});
  await page.goto(await serve(t)); await ready(page);
  const focus = () => page.evaluate(() => document.activeElement.id || Object.keys(document.activeElement.dataset)[0] || document.activeElement.tagName);
  await page.locator('#code-runner-open').focus(); await page.keyboard.press('Enter');
  await page.locator('[data-runner-start]').focus(); await page.keyboard.press('Enter');
  await page.waitForSelector('[data-runner-start]', {state: 'hidden'});
  assert.equal(await focus(), 'runnerStop');
  await page.keyboard.press('Escape');
  assert.equal(await focus(), 'code-runner-open');
  // Stop hides itself too.
  await page.keyboard.press('Enter');
  await page.locator('[data-runner-stop]').focus(); await page.keyboard.press('Enter');
  await page.waitForSelector('[data-runner-stop]', {state: 'hidden'});
  assert.equal(await focus(), 'runnerStart');
  // Focus that is nowhere still goes back.
  await page.evaluate(() => document.activeElement.blur());
  await page.keyboard.press('Escape');
  assert.equal(await focus(), 'code-runner-open');
});

// As a browser that blocks storage: naming it throws, before any call on it.
const blockStorage = page => page.addInitScript(() => {
  // The runtime's own frame is not under test: it keeps its storage.
  if (window !== top) return localStorage.setItem('fake-runtime-mode', 'keep');
  for (const name of ['localStorage', 'sessionStorage', 'indexedDB', 'caches'])
    Object.defineProperty(window, name, {configurable: true, get() { throw new DOMException('The operation is insecure.', 'SecurityError'); }});
});

test('with browser storage blocked every part mounts and works for the visit', {skip}, async t => {
  const page = await open(t, {colorScheme: 'light', viewport: {width: 390, height: 740}});
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  await blockStorage(page);
  await page.goto(await serve(t) + '?compiler');
  assert.equal(await page.evaluate(() => { try { return localStorage && 'open'; } catch (error) { return error.name; } }), 'SecurityError');
  // The runner, its introduction and a build.
  await page.click('#build');
  await page.waitForSelector('#code-runner-intro-dialog[open]');
  assert.equal(await page.isVisible('#runner-intro-warnings'), true);
  await page.click('[data-intro-back]');
  await page.waitForFunction(() => /ran:/.test(document.querySelector('#build-output').textContent));
  // The header: runner, manuals and the gear. The source link beside Build and run.
  for (const selector of ['#code-runner-open', '#run-source-link', '#app-status-open', '#manuals-open'])
    assert.equal(await page.locator(selector).first().isVisible(), true, selector);
  // The offer in the lesson can be answered.
  await page.click('.runtime-offer [data-offer-later]');
  // Settings: the theme, the course's choice, and the Linux part with its save.
  await page.click('#app-status-open');
  await page.locator('#settings-theme').getByRole('radio', {name: 'Dark', exact: true}).check();
  assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'dark');
  await page.locator('#settings-compiler').getByRole('radio', {name: 'TinyCC'}).click();
  assert.match(await page.textContent('#settings-compiler'), /did not keep this choice/);
  await page.click('#runtime-look');
  await page.waitForFunction(() => { const save = document.querySelector('#runtime-save'); return save && !save.hidden && !save.disabled; });
  await page.click('#runtime-save');
  await page.waitForFunction(() => /every file was checked/.test(document.querySelector('#runtime-offline-status').textContent));
  // The restart protocol's clean-up says nothing either.
  await page.evaluate(async src => {
    const {createRestartParticipant} = await import(src);
    createRestartParticipant({appId: 'blocked'}).clearLegacyReadingWork();
  }, await page.evaluate(() => performance.getEntriesByType('resource').map(entry => entry.name).find(name => name.endsWith('/header-controls.mjs')).replace('header-controls', 'restart-participant')));
  assert.deepEqual(errors, []);
});

test('with storage blocked and a Linux that needs it, Settings and the lesson say so, and offer no useless retry', {skip}, async t => {
  const page = await open(t, {colorScheme: 'light', viewport: {width: 390, height: 740}});
  await page.addInitScript(() => { if (window !== top) localStorage.setItem('fake-break', 'hello,start'); });
  await blockStorage(page);
  await page.goto(await serve(t));
  await page.click('#app-status-open');
  assert.deepEqual([await page.textContent('#runtime-offline-status'), await page.textContent('#runtime-look')],
    ['Your browser blocks storage for this site, so Linux cannot be saved.', 'Show details']);
  await page.click('#runtime-look');
  const words = 'Your browser blocks storage for this site, so Linux cannot start or be saved. Allow cookies and site data for this site, then reload the page.';
  await page.waitForFunction(text => document.querySelector('#runtime-offline-status').textContent === text, words);
  for (const selector of ['#runtime-retry', '#runtime-save']) assert.equal(await page.isHidden(selector), true, selector);
  await page.click('#app-status-close');
  await page.click('#build');
  await page.waitForFunction(text => document.querySelector('#build-output').textContent.includes(text), words);
  assert.equal(await page.locator('#runtime-recovery-dialog[open]').count(), 0, 'a reload alone cannot help');
});

test('with storage blocked and a Linux that starts without it, only saving is refused, and the words say so', {skip}, async t => {
  const page = await open(t, {colorScheme: 'light', viewport: {width: 390, height: 740}});
  await page.addInitScript(() => { if (window !== top) localStorage.setItem('fake-storage', 'blocked'); });
  await blockStorage(page);
  await page.goto(await serve(t));
  await page.click('#build');
  await page.click('[data-intro-back]');
  await page.waitForFunction(() => /ran:/.test(document.querySelector('#build-output').textContent));
  await page.waitForTimeout(500);
  assert.equal(await page.locator('.runtime-offer').count(), 0, 'no offer of a save that cannot work');
  await page.click('#app-status-open');
  await page.click('#runtime-look');
  await page.waitForFunction(() => document.querySelector('#runtime-offline-status').textContent ===
    'Your browser blocks storage for this site, so Linux cannot be saved. It still works, but needs the network each time. ' +
    'To save it, allow cookies and site data for this site, then reload the page.');
  await page.waitForSelector('#runtime-status:not([data-settling])');
  for (const selector of ['#runtime-save', '#runtime-retry', '#runtime-keep-rows', '#runtime-sets', '#runtime-remove', '#runtime-save-note'])
    assert.equal(await page.isHidden(selector), true, selector);
  assert.equal(await page.textContent('#runtime-size'), '');
  assert.equal(await page.isVisible('#runtime-sources-line'), true);
  assert.equal(await page.locator('iframe.lab-runtime-save-frame').count(), 0);
});

test('with storage blocked, a start that fails for another reason is not put down to it', {skip}, async t => {
  const page = await open(t, {colorScheme: 'light', viewport: {width: 390, height: 740}});
  await page.addInitScript(() => { if (window !== top) { localStorage.setItem('fake-storage', 'blocked'); localStorage.setItem('fake-break', 'start'); } });
  await blockStorage(page);
  await page.goto(await serve(t));
  await page.click('#build');
  await page.waitForFunction(() => /Linux could not start\. Try again/.test(document.body.textContent));
  // Settings, which is closed, may say that nothing can be saved.
  assert.doesNotMatch(await page.innerText('body'), /blocks storage/);
});

test('a reading that fails without a reason does not speak of a Linux that stopped', {skip}, async t => {
  const page = await open(t);
  const url = await serve(t);
  await page.goto(url);
  await page.evaluate(() => { localStorage.setItem('fake-runtime-mode', 'keep'); localStorage.setItem('fake-break', 'hello'); });
  await page.goto(url + '?again');
  await page.click('#app-status-open');
  await page.click('#runtime-look');
  await page.waitForFunction(() => /could not be read/.test(document.querySelector('#runtime-offline-status').textContent));
  await page.evaluate(() => localStorage.removeItem('fake-break'));
  await page.click('#runtime-retry');
  await page.waitForSelector('#runtime-save', {state: 'visible'});
});
