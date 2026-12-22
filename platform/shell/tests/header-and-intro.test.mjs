// SPDX-License-Identifier: MIT
// The one-row header and the first-start introduction, in a browser on the
// runtime fixture (fixtures/runtime) and its fake frame. A frame command can be
// held until the test lets it go, so each phase of a start is really on screen
// when it is checked. Skips if Playwright is missing. SHELL_EVIDENCE names a
// directory for screenshots of each phase.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {mkdir, readFile} from 'node:fs/promises';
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
      if (name === 'runtime.json') {
        return send((await readFile(join(fixture, name), 'utf8')).replace('__ORIGIN__', `http://127.0.0.1:${server.address().port}`), name);
      }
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
  const context = await browser.newContext(options);
  await context.addInitScript(values => { for (const [key, value] of Object.entries(values)) localStorage.setItem(key, value); }, storage);
  const page = await context.newPage(), errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  return page;
}

// Every visible item of the header, with its box.
const items = page => page.evaluate(() => [...document.querySelectorAll('header .brand, header [data-subtitle], header .site-nav > *')]
  .map(node => {
    const box = node.getBoundingClientRect();
    const label = node.querySelector('.lab-header-label, .lab-runner-label, .lab-header-name');
    const text = label?.getBoundingClientRect();
    return {id: node.dataset.headerAction ?? (node.matches('.brand') ? 'brand' : 'subtitle'), tag: node.tagName,
      left: box.left, right: box.right, top: box.top, bottom: box.bottom, width: box.width, height: box.height,
      labelled: Boolean(text && text.width > 1), lines: text ? Math.round(text.height / (parseFloat(getComputedStyle(label).fontSize) * 1.2)) : 0,
      font: label ? parseFloat(getComputedStyle(label).fontSize) : null, title: node.title};
  }).filter(item => item.width && item.height));

for (const width of [320, 360, 390, 430, 480, 640, 820, 900, 1120, 1280])
  test(`the header is one row at ${width} px, with full targets, names and focus`, {skip}, async t => {
    const page = await open(t, {viewport: {width, height: 900}});
    await page.goto(await serve(t));
    await page.waitForSelector('#header-theme-toggle:not(:disabled)');
    const found = await items(page), byId = Object.fromEntries(found.map(item => [item.id, item]));
    const detail = JSON.stringify(found);
    // One row: every item shares a line, and none sits on or past another.
    const middle = item => (item.top + item.bottom) / 2;
    for (const item of found) assert.ok(Math.abs(middle(item) - middle(byId.brand)) <= 4, `${item.id} is on the first row: ${detail}`);
    for (const [index, item] of found.entries()) if (index) assert.ok(item.left >= found[index - 1].right - 1, `${item.id} overlaps: ${detail}`);
    assert.ok(found.at(-1).right <= width && found[0].left >= 0, 'nothing leaves the page: ' + detail);
    assert.equal(await page.evaluate(() => document.querySelector('header').scrollWidth <= document.querySelector('header').clientWidth), true);
    assert.deepEqual(found.map(item => item.id).filter(id => id !== 'subtitle'), ['brand', 'runner', 'sources', 'manuals', 'offline', 'theme']);
    assert.equal(Boolean(byId.subtitle), width >= 1120, 'the subtitle shows from 1120 px');
    // Size: 48 px tall, 44 px wide. Labels: all from 900 px, the source link always.
    for (const id of ['runner', 'sources', 'manuals', 'offline', 'theme']) {
      const item = byId[id];
      assert.ok(item.height >= 48 && item.width >= 44, `${id} is a full target: ${detail}`);
      assert.equal(item.labelled, id === 'sources' || width >= 900, `${id} label at ${width} px`);
      if (item.labelled) assert.ok(item.font >= 14, `${id} text is at least 14 px`);
      if (id !== 'sources') assert.ok(item.title, `${id} has a tooltip`);
    }
    assert.ok(byId.sources.lines <= (width < 640 ? 2 : 1), `the source link takes ${byId.sources.lines} lines`);
    assert.equal(byId.brand.labelled, width >= 480, 'the course name');
    // Names for a screen reader do not depend on the width.
    for (const [role, name] of [['link', 'Runtime course'], ['button', /^Code runner: not initialised$/], ['link', 'Source and licences'],
      ['button', 'Manuals'], ['button', 'App status and offline access'], ['button', /^Switch to (dark|light) theme$/]])
      assert.equal(await page.locator('header').getByRole(role, {name, exact: true}).count(), 1, String(name));
    // Focus reaches each control in order and shows inside the page.
    await page.locator('header .brand').focus();
    for (const id of ['runner', 'sources', 'manuals', 'offline', 'theme']) {
      await page.keyboard.press('Tab');
      const focus = await page.evaluate(() => {
        const node = document.activeElement, style = getComputedStyle(node);
        return [node.dataset.headerAction, style.outlineStyle, parseFloat(style.outlineWidth)];
      });
      assert.equal(focus[0], id);
      assert.ok(focus[1] !== 'none' && focus[2] >= 2, `${id} shows its focus`);
    }
  });

test('text at twice the size moves the header down a row, never off the page', {skip}, async t => {
  const page = await open(t, {viewport: {width: 320, height: 900}});
  await page.goto(await serve(t));
  await page.waitForSelector('#header-theme-toggle:not(:disabled)');
  await page.addStyleTag({content: ':root { font-size: 200%; }'});
  const found = await items(page);
  for (const item of found) assert.ok(item.left >= 0 && item.right <= 320, JSON.stringify(item));
  assert.ok(found.at(-1).top > found[1].top + 40, 'the controls really are on two rows: ' + JSON.stringify(found));
});

test('a home link without a mark keeps its name on a phone', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 900}});
  await page.route('**/course/', async route => {
    const response = await route.fetch();
    await route.fulfill({response, body: (await response.text()).replace('<span aria-hidden="true">R</span> Runtime course', 'Runtime')});
  });
  await page.goto(await serve(t));
  await page.waitForSelector('header [data-header-brand="name"]');
  assert.ok((await page.locator('header .brand').boundingBox()).width > 40);
  assert.equal(await page.locator('header .lab-header-name').count(), 0);
});

// ---- The first-start introduction ----

const intro = '#code-runner-intro-dialog';
const frame = page => page.frames().find(item => item.url().endsWith('/frame.html'));
const state = page => page.evaluate(selector => {
  const dialog = document.querySelector(selector), status = dialog.querySelector('[data-intro-status]');
  return {open: dialog.open, phase: dialog.querySelector('[data-intro-phase]').dataset.introPhase, text: status.textContent,
    mark: dialog.querySelector('.runner-intro-mark').dataset.badge, lesson: document.querySelector('#build-status').textContent,
    focus: document.activeElement.id, role: status.getAttribute('role')};
}, intro);
// Lets the held frame command go, once the frame has it.
async function letGo(page) {
  await page.waitForFunction(() => document.querySelector('iframe'));
  await frame(page).waitForFunction(() => holding() > 0);
  await frame(page).evaluate(() => letGo());
}
const phase = (page, name) => page.waitForFunction(value => document.querySelector('[data-intro-phase]').dataset.introPhase === value, name);
async function shoot(page, name) {
  if (!process.env.SHELL_EVIDENCE) return;
  await mkdir(process.env.SHELL_EVIDENCE, {recursive: true});
  await page.screenshot({path: join(process.env.SHELL_EVIDENCE, name + '.png')});
}

test('the introduction follows a slow first build: starting, building, running, done, in order, with the lesson', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}}, {'fake-hold': 'start,run'});
  await page.goto(await serve(t));
  // Every sentence the status region ever holds, as a screen reader would meet it.
  await page.evaluate(() => {
    const status = document.querySelector('[data-intro-status]');
    globalThis.said = [];
    new MutationObserver(() => said.push(status.textContent)).observe(status, {childList: true, characterData: true, subtree: true});
  });
  await page.click('#build');
  let now = await state(page);
  assert.deepEqual([now.open, now.phase, now.text, now.mark], [true, 'starting',
    'The code runner is starting. Your program runs next. The first start takes the longest.', 'busy']);
  assert.match(now.lesson, /^Starting/);
  assert.equal(now.role, 'status');
  assert.equal(now.focus, 'runner-intro-title');
  await shoot(page, 'intro-starting');
  await letGo(page); await phase(page, 'building');
  now = await state(page);
  assert.deepEqual([now.text, now.mark, now.lesson], ['Building your program…', 'busy', 'Compiling…']);
  await shoot(page, 'intro-building');
  await letGo(page); await phase(page, 'running');
  now = await state(page);
  assert.deepEqual([now.text, now.mark, now.lesson], ['Running your program…', 'busy', 'Running…']);
  await letGo(page); await phase(page, 'done');
  now = await state(page);
  assert.deepEqual([now.open, now.text, now.mark, now.lesson], [true, 'Done. Go back to the lesson to see the output.', 'ready', 'Finished.']);
  assert.equal(now.focus, 'runner-intro-title', 'the status never takes the focus');
  await shoot(page, 'intro-done');
  // The first sentence is read with the dialog, as its description.
  assert.deepEqual(await page.evaluate(() => said), ['Building your program…', 'Running your program…', 'Done. Go back to the lesson to see the output.'], 'each phase is said once, in order');
});

test('the status is the first thing under the title, and part of the description', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}}, {'fake-hold': 'start'});
  await page.goto(await serve(t));
  await page.click('#build');
  assert.equal(await page.evaluate(selector => document.querySelector(selector + ' > h2').nextElementSibling.matches('[data-intro-phase]'), intro), true);
  assert.match(await page.locator(intro).getAttribute('aria-describedby'), /^runner-intro-status /);
  const size = await page.evaluate(selector => ['[data-intro-status]', '#runner-intro-purpose'].map(part =>
    parseFloat(getComputedStyle(document.querySelector(selector + ' ' + part)).fontSize)), intro);
  assert.ok(size[0] > size[1], 'larger than the text under it');
});

test('Back to lesson works in every phase and leaves the build running', {skip}, async t => {
  for (const steps of [0, 1, 2]) {
    const page = await open(t, {}, {'fake-hold': 'start,run'});
    await page.goto(await serve(t));
    await page.click('#build');
    for (let step = 0; step < steps; step++) await letGo(page);
    await phase(page, ['starting', 'building', 'running'][steps]);
    await page.locator(intro).getByRole('button', {name: 'Back to lesson'}).click();
    assert.equal((await state(page)).open, false);
    for (let step = steps; step < 3; step++) await letGo(page);
    await page.waitForFunction(() => document.querySelector('#build-status').textContent === 'Finished.');
  }
});

for (const [name, source, expected, text, mark] of [
  ['a program that does not build', 'not C', 'build-failed', 'Your program did not build. Go back to the lesson to read the compiler’s messages.', 'unavailable'],
  ['a program that stops with an error', 'abort', 'program-failed', 'Your program stopped with an error. Go back to the lesson to read it.', 'unavailable'],
]) test(`the introduction says so after ${name}`, {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  await page.fill('#source', source);
  await page.click('#build');
  await phase(page, expected);
  const now = await state(page);
  assert.deepEqual([now.open, now.text, now.mark], [true, text, mark]);
});

for (const [mode, expected, text] of [
  ['withdrawn', 'start-failed', 'The code runner could not start. Go back to the lesson to see why.'],
  ['crash', 'failed', 'The code runner stopped before your program finished. Go back to the lesson to see why.'],
]) test(`the introduction shows a failure (${mode}), and the lesson has the reason`, {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}}, {'fake-runtime-mode': mode});
  await page.goto(await serve(t));
  await page.click('#build');
  await phase(page, expected);
  const now = await state(page);
  assert.deepEqual([now.open, now.text, now.mark, now.lesson], [true, text, 'unavailable', 'Stopped with an error.']);
  assert.ok((await page.textContent('#build-output')).length > 10);
  await shoot(page, 'intro-' + expected);
});

test('Start in the header: the introduction prepares, then is ready, and gives the reason when it cannot start', {skip}, async t => {
  const start = async page => { await page.click('#code-runner-open'); await page.click('[data-runner-start]'); };
  const page = await open(t, {}, {'fake-hold': 'start'}), url = await serve(t);
  await page.goto(url);
  await start(page);
  let now = await state(page);
  assert.deepEqual([now.phase, now.text], ['starting', 'The code runner is starting. This does not run your program.']);
  await letGo(page); await phase(page, 'prepared');
  now = await state(page);
  assert.deepEqual([now.text, now.mark], ['The runner is ready. Choose Back to lesson, then Run in an editor.', 'ready']);
  const failed = await open(t, {}, {'fake-runtime-mode': 'withdrawn'});
  await failed.goto(url);
  await start(failed);
  await phase(failed, 'start-failed');
  const {text} = await state(failed);
  assert.match(text, /^The code runner could not start\. .*withdrawn/, 'no lesson holds the reason, so the dialog does');
  assert.doesNotMatch(text, /Go back to the lesson/);
});

test('the source links are one closed line in the introduction, complete in the page, and open by keyboard', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}}, {'fake-hold': 'start'});
  await page.goto(await serve(t));
  await page.click('#build');
  const box = page.locator(intro + ' details[data-intro-sources]'), summary = box.locator('summary');
  assert.equal(await box.count(), 1);
  assert.equal(await box.evaluate(node => node.open), false, 'closed by default');
  assert.equal(await summary.textContent(), 'Source and licences');
  // In view without scrolling, and reachable without scripts: a plain summary
  // that no other closed or hidden element holds, in the dialog itself.
  const line = await summary.boundingBox(), dialog = await page.locator(intro).boundingBox();
  assert.ok(line.height >= 44 && line.y + line.height <= dialog.y + dialog.height, 'the line is in view');
  assert.deepEqual(await box.evaluate(node => [node.parentElement.closest('details, [hidden], [popover]'), node.hidden,
    node.firstElementChild.tagName, node.closest('dialog').id]), [null, false, 'SUMMARY', 'code-runner-intro-dialog']);
  // Closed, every link of the page's block is there, with its own address.
  const compare = () => page.evaluate(selector => {
    const read = root => [...document.querySelectorAll(root + ' a[href]')].map(link => link.getAttribute('href'));
    return {intro: read(selector + ' [data-intro-sources]'), block: read('#source-and-licences')};
  }, intro);
  const links = await compare();
  assert.equal(links.block.length, 4);
  assert.deepEqual(links.intro, links.block);
  assert.equal(await box.locator('a').first().isVisible(), false);
  await shoot(page, 'intro-sources-closed');
  // Keyboard: title, Back to lesson, Runner settings, the line, then back round.
  const focused = () => page.evaluate(() => document.activeElement.textContent.trim());
  const press = async (key, expected) => { await page.keyboard.press(key); assert.equal(await focused(), expected); };
  await press('Tab', 'Back to lesson'); await press('Tab', 'Runner settings'); await press('Tab', 'Source and licences');
  await press('Tab', 'Back to lesson'); await press('Shift+Tab', 'Source and licences');
  await page.keyboard.press('Enter');
  assert.equal(await box.evaluate(node => node.open), true, 'opens by keyboard');
  assert.equal(await box.locator('a').first().isVisible(), true);
  await shoot(page, 'intro-sources-open');
  await press('Tab', 'Runtime notices, licences and build instructions');
  await press('Tab', 'Complete source for the demo system (source.tar.gz)');
  await press('Tab', 'runtime-demo v0.0.1 release and offline archive');
  await press('Tab', 'Report missing source or a licence concern');
  await press('Tab', 'Back to lesson'); await press('Shift+Tab', 'Report missing source or a licence concern');
  for (const link of await box.locator('a').all()) assert.ok((await link.boundingBox()).height >= 44, '44 px targets');
});

test('the source line is in view at 320 by 568 px, and a screen reader hears it as collapsed', {skip}, async t => {
  const page = await open(t, {viewport: {width: 320, height: 568}}, {'fake-hold': 'start'});
  await page.goto(await serve(t));
  await page.click('#build');
  const line = await page.locator(intro + ' summary').boundingBox(), dialog = await page.locator(intro).boundingBox();
  assert.ok(line.y + line.height <= dialog.y + dialog.height, JSON.stringify({line, dialog}));
  // The end of the text can still be scrolled clear of the buttons.
  assert.ok(await page.evaluate(selector => {
    const dialog = document.querySelector(selector);
    dialog.scrollTop = dialog.scrollHeight;
    return dialog.querySelector('#runner-intro-policy').getBoundingClientRect().bottom <= dialog.querySelector('.runner-intro-foot').getBoundingClientRect().top + 1;
  }, intro));
  const session = await page.context().newCDPSession(page);
  const {nodes} = await session.send('Accessibility.getFullAXTree');
  const node = nodes.find(item => item.role?.value === 'DisclosureTriangle' && item.name?.value === 'Source and licences' &&
    item.properties?.some(property => property.name === 'expanded' && property.value.value === false));
  assert.ok(node, 'announced as collapsed');
});

test('a course can name a file in its options; without the option there is no list; without links nothing starts', {skip}, async t => {
  const url = await serve(t), page = await open(t);
  await page.goto(url + '?labels');
  assert.equal(await page.locator(intro + ' [data-intro-sources] a').first().textContent(), 'Notices for the demo system (frame.html)');
  await page.goto(url + '?plain');
  await page.waitForSelector('#code-runner-open');
  assert.equal(await page.locator(intro + ' details').count(), 0);
  const thrown = await page.evaluate(async () => {
    const {mountCodeRunner} = await import('./code-runner-host.mjs');
    document.querySelector('#source-and-licences').remove();
    try { mountCodeRunner({appId: 'other', createBackend: () => {}, headerTargets: ['.site-nav'], sources: true}); return null; }
    catch (error) { return [error.message, 'otherCodeRunner' in window]; }
  });
  assert.deepEqual(thrown, ['mountCodeRunner found no links in the page’s source block.', false]);
});
