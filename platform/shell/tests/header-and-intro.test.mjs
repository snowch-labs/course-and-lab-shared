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
import {introPhase} from '../src/code-runner-host.mjs';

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

// old: a course that has not moved its Source and licences link beside Run yet.
for (const old of [false, true]) for (const width of [320, 360, 390, 430, 480, 640, 820, 900, 1120, 1280])
  test(`the header is one row at ${width} px, with full targets, names and focus${old ? ', with a source link in it' : ''}`, {skip}, async t => {
    const page = await open(t, {viewport: {width, height: 900}});
    await page.goto(await serve(t) + (old ? '?header-link' : ''));
    const controls = ['runner', ...(old ? ['sources'] : []), 'manuals', 'settings'];
    await page.waitForSelector('#app-status-open.lab-header-control:not(:disabled)');
    const found = await items(page), byId = Object.fromEntries(found.map(item => [item.id, item]));
    const detail = JSON.stringify(found);
    // One row: every item shares a line, and none sits on or past another.
    const middle = item => (item.top + item.bottom) / 2;
    for (const item of found) assert.ok(Math.abs(middle(item) - middle(byId.brand)) <= 4, `${item.id} is on the first row: ${detail}`);
    for (const [index, item] of found.entries()) if (index) assert.ok(item.left >= found[index - 1].right - 1, `${item.id} overlaps: ${detail}`);
    assert.ok(found.at(-1).right <= width && found[0].left >= 0, 'nothing leaves the page: ' + detail);
    assert.equal(await page.evaluate(() => document.querySelector('header').scrollWidth <= document.querySelector('header').clientWidth), true);
    assert.deepEqual(found.map(item => item.id).filter(id => id !== 'subtitle'), ['brand', ...controls]);
    assert.equal(Boolean(byId.subtitle), width >= 1120, 'the subtitle shows from 1120 px');
    // Size: 48 px tall, 44 px wide. Labels: all from 900 px, the source link always.
    for (const id of controls) {
      const item = byId[id];
      assert.ok(item.height >= 48 && item.width >= 44, `${id} is a full target: ${detail}`);
      assert.equal(item.labelled, id === 'sources' || width >= 900, `${id} label at ${width} px`);
      if (item.labelled) assert.ok(item.font >= 14, `${id} text is at least 14 px`);
      if (id !== 'sources') assert.ok(item.title, `${id} has a tooltip`);
    }
    if (old) assert.ok(byId.sources.lines <= (width < 640 ? 2 : 1), `the source link takes ${byId.sources.lines} lines`);
    assert.equal(byId.brand.labelled, width >= 360 || !old, 'the course name');
    // Names for a screen reader do not depend on the width.
    for (const [role, name] of [['link', 'Runtime course'], ['button', /^Code runner: not initialised$/], ...(old ? [['link', 'Source and licences']] : []),
      ['button', 'Manuals'], ['button', 'Settings']])
      assert.equal(await page.locator('header').getByRole(role, {name, exact: true}).count(), 1, String(name));
    // Focus reaches each control in order and shows inside the page.
    await page.locator('header .brand').focus();
    for (const id of controls) {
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
  await page.goto(await serve(t) + '?header-link');
  await page.waitForSelector('#app-status-open.lab-header-control:not(:disabled)');
  await page.addStyleTag({content: ':root { font-size: 200%; }'});
  const found = await items(page);
  for (const item of found) assert.ok(item.left >= 0 && item.right <= 320, JSON.stringify(item));
  assert.ok(found.at(-1).top > found[0].top + 40, 'the controls really are on two rows: ' + JSON.stringify(found));
});

test('a much longer course name takes two lines at most, and never a second row', {skip}, async t => {
  const page = await open(t, {viewport: {width: 480, height: 900}}), name = 'Introduction to Systems Programming in C';
  await page.route('**/course/', async route => {
    const response = await route.fetch();
    await route.fulfill({response, body: (await response.text()).replace('</span> Runtime course', '</span> ' + name).replace(':root {', ':root { font-size:106%;')
      .replace('font:16px/1.6', 'font:1rem/1.6').replace('color:inherit; font-weight:700;', 'color:inherit; font-size:1.18rem; letter-spacing:-.04em; font-weight:700;')});
  });
  await page.goto(await serve(t));
  await page.waitForSelector('#app-status-open.lab-header-control:not(:disabled)');
  for (const width of [480, 640, 820, 900, 1119, 1120, 1280, 1440]) {
    await page.setViewportSize({width, height: 900});
    const found = await items(page), detail = width + ' px: ' + JSON.stringify(found);
    for (const item of found) assert.ok(Math.abs(item.top + item.bottom - found[0].top - found[0].bottom) <= 8, detail);
    for (const [index, item] of found.entries()) if (index) assert.ok(item.left >= found[index - 1].right - 1, detail);
    assert.ok(found.at(-1).right <= width && found[0].lines <= 2, detail);
    assert.equal(await page.locator('header').getByRole('link', {name, exact: true}).count(), 1);
  }
});

test('large text wraps controls that a course puts straight into the header', {skip}, async t => {
  const page = await open(t, {viewport: {width: 320, height: 900}});
  await page.goto(await serve(t));
  await page.waitForSelector('#app-status-open.lab-header-control:not(:disabled)');
  await page.addStyleTag({content: ':root { font-size: 200%; } .site-nav { display: contents; }'});
  for (const item of await items(page)) assert.ok(item.left >= 0 && item.right <= 320, JSON.stringify(item));
});

test('large text moves the controls down before it squeezes the course name away', {skip}, async t => {
  const page = await open(t, {viewport: {width: 900, height: 900}});
  await page.route('**/course/', async route => {
    const response = await route.fetch();
    await route.fulfill({response, body: (await response.text()).replace('</span> Runtime course', '</span> A B C D E F G H I J K L M N O P')
      .replace('font:16px/1.6', 'font:1rem/1.6')});
  });
  await page.goto(await serve(t));
  await page.waitForSelector('#app-status-open.lab-header-control:not(:disabled)');
  for (let scale = 100; scale <= 200; scale += 5) {
    await page.evaluate(size => { document.documentElement.style.fontSize = size + '%'; }, scale);
    const width = await page.evaluate(() => document.querySelector('header .brand').getBoundingClientRect().width / parseFloat(getComputedStyle(document.querySelector('header .brand')).fontSize));
    assert.ok(width >= 4.99, `${scale}%: ${width} em`);
  }
});

test('a home link without a mark keeps its name on a phone', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 900}});
  await page.route('**/course/', async route => {
    const response = await route.fetch();
    await route.fulfill({response, body: (await response.text()).replace('<span aria-hidden="true">R</span> Runtime course', 'Runtime')});
  });
  await page.goto(await serve(t));
  await page.waitForSelector('header [data-header-brand="name"]');
  assert.ok((await page.locator('header .lab-header-name').boundingBox()).width > 40);
});

// The shell keeps one row by itself: a longer name, a course with wide side
// margins or none, and text a little larger than usual. The text sizes are
// those of a published course, whose name is set larger than its text.
for (const [name, margin, scale] of [['RISC-V Assembly Lab', 16, 100], ['RISC-V Assembly Lab', 24, 100], ['RISC-V Assembly Lab', 0, 100],
  ['RISC-V Assembly Lab', 16, 105], ['Embedded Linux Foundry', 16, 100]])
  test(`"${name}" keeps the header on one row from 320 to 900 px (margin ${margin} px, text ${scale}%)`, {skip}, async t => {
    const page = await open(t, {viewport: {width: 320, height: 900}});
    await page.route('**/course/', async route => {
      const response = await route.fetch();
      await route.fulfill({response, body: (await response.text()).replace('</span> Runtime course', '</span> ' + name)
        .replace('padding:0 16px; color', `padding:0 ${margin}px; color`).replace(':root {', `:root { font-size:${scale * 1.06}%;`)
        .replace('color:inherit; font-weight:700;', 'color:inherit; font-size:1.18rem; letter-spacing:-.04em; font-weight:700;').replace('font:16px/1.6', 'font:1rem/1.6')});
    });
    await page.goto(await serve(t));
    await page.waitForSelector('#app-status-open.lab-header-control:not(:disabled)');
    for (const width of [320, 360, 390, 430, 479, 480, 560, 639, 640, 820, 899, 900]) {
      await page.setViewportSize({width, height: 900});
      const found = await items(page), detail = width + ' px: ' + JSON.stringify(found);
      const middle = item => (item.top + item.bottom) / 2;
      for (const item of found) assert.ok(Math.abs(middle(item) - middle(found[0])) <= 4, detail);
      for (const [index, item] of found.entries()) if (index) assert.ok(item.left >= found[index - 1].right - 1 && item.width >= 44, detail);
      assert.ok(found[0].left >= 0 && found.at(-1).right <= width, detail);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, detail);
      // What shows of the name stays inside the link, and the whole name is read out.
      const [link, text] = await page.evaluate(() => ['.brand', '.lab-header-name'].map(part => document.querySelector('header ' + part).getBoundingClientRect().right));
      assert.ok(text <= link + 1, detail);
      if (width >= 480) assert.ok(found[0].labelled, detail);
      // The labels leave this much for the name where they first appear.
      if (width === 900) assert.ok(found[0].width >= 200, detail);
      // At the usual text size nothing of these names is cut off.
      if (width >= 480 && scale === 100) assert.equal(await page.evaluate(() => {
        const node = document.querySelector('.lab-header-name');
        return node.scrollHeight <= node.clientHeight + 1;
      }), true, detail);
      assert.equal(await page.locator('header').getByRole('link', {name, exact: true}).count(), 1);
    }
  });

// ---- The first-start introduction ----

test('a preparation shows as starting whatever stage it reports, and an end without an outcome claims nothing', () => {
  for (const state of ['starting', 'compiling', 'running']) {
    assert.equal(introPhase({busy: true, state, job: {preparing: true}}), 'starting');
    assert.equal(introPhase({busy: true, state, job: {preparing: false}}), {starting: 'starting', compiling: 'building', running: 'running'}[state]);
  }
  assert.equal(introPhase({busy: false, state: 'ready', job: null, outcome: 'finished'}), 'finished');
});

const intro = '#code-runner-intro-dialog';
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
const state = page => page.evaluate(selector => {
  const dialog = document.querySelector(selector), status = dialog.querySelector('[data-intro-status]');
  return {open: dialog.open, phase: dialog.querySelector('[data-intro-phase]').dataset.introPhase, text: status.textContent,
    mark: dialog.querySelector('[data-intro-phase]').dataset.introMark, lesson: document.querySelector('#build-status').textContent,
    focus: document.activeElement.id, role: status.getAttribute('role')};
}, intro);
// Lets the held frame command go, once the frame has it.
async function letGo(page) {
  const frame = await runtimeFrame(page);
  await frame.waitForFunction(() => holding() > 0);
  await frame.evaluate(() => letGo());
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
  await page.fill('#source', '/* outcome: done */');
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

test('a quiet start shows no introduction; the first run then shows it, and it follows the run', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}}, {'fake-hold': 'start,run'});
  await page.goto(await serve(t));
  await page.evaluate(() => globalThis.runtimeTestCodeRunner.start({quiet: true}));
  await page.waitForFunction(() => globalThis.runtimeTestCodeRunner.busy);
  await page.waitForTimeout(300);
  assert.equal(await page.locator(intro).evaluate(dialog => dialog.open), false, 'nothing covers the page while the learner reads');
  await page.click('#build');
  await page.locator(intro).waitFor({state: 'visible'});
  assert.equal((await state(page)).phase, 'starting');
  await letGo(page); await phase(page, 'building');
  await letGo(page); await phase(page, 'running');
  await letGo(page); await phase(page, 'finished');
  assert.match((await state(page)).text, /^Finished\. Go back to the lesson/, 'it ends with the run, not with Ready');
});

test('after a quiet start is ready, the first run shows the introduction', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}}, {'fake-hold': 'run'});
  await page.goto(await serve(t));
  await page.evaluate(() => globalThis.runtimeTestCodeRunner.start({quiet: true}));
  await page.waitForFunction(() => globalThis.runtimeTestCodeRunner.state === 'ready');
  assert.equal(await page.locator(intro).evaluate(dialog => dialog.open), false);
  await page.click('#build');
  await page.locator(intro).waitFor({state: 'visible'});
  await letGo(page); await phase(page, 'running');
  await letGo(page); await phase(page, 'finished');
});

test('a quiet start that fails opens no dialog; the next Run shows the recovery dialog', {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}});
  await page.goto(await serve(t));
  await page.route('**/frame.html', route => route.abort());
  await page.evaluate(() => globalThis.runtimeTestCodeRunner.start({quiet: true}));
  await page.waitForFunction(() => globalThis.runtimeTestCodeRunner.failed);
  await page.waitForTimeout(300);
  assert.equal(await page.locator('#runtime-recovery-dialog[open], #code-runner-intro-dialog[open]').count(), 0, 'nothing covers the page');
  await page.click('#build');
  await page.waitForSelector('#runtime-recovery-dialog[open]');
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

for (const [width, height] of [[320, 568], [390, 844], [820, 1180]])
  test(`the two safety warnings are in plain sight before the first program runs, ${width} by ${height} px`, {skip}, async t => {
    const page = await open(t, {viewport: {width, height}}, {'fake-hold': 'start,run'});
    await page.goto(await serve(t));
    await page.click('#build');
    await runtimeFrame(page).then(frame => frame.waitForFunction(() => holding() > 0));
    assert.equal((await state(page)).phase, 'starting', 'nothing has run yet');
    const seen = await page.evaluate(selector => {
      const dialog = document.querySelector(selector), node = dialog.querySelector('#runner-intro-warnings'), box = node.getBoundingClientRect();
      const at = document.elementFromPoint(box.left + box.width / 2, box.bottom - 4);
      return {text: node.textContent, shown: box.top >= 0 && box.bottom <= innerHeight && node.contains(at), scrolled: dialog.scrollTop,
        closed: Boolean(node.closest('details,[hidden]')), described: dialog.getAttribute('aria-describedby').split(' ').includes(node.id)};
    }, intro);
    assert.deepEqual(seen, {text: 'Use trusted code only. Keep secrets out of the guest.', shown: true, scrolled: 0, closed: false, described: true});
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

// The runner panel on a page scrolled away from its header, as a learner who
// scrolled to Run has it. The panel must be on the screen, not only open, and
// Stop run must take a real press at the place where it shows.
async function longPage(t, viewport, storage) {
  const page = await open(t, {viewport}, storage);
  await page.goto(await serve(t));
  await page.waitForSelector('#app-status-open.lab-header-control:not(:disabled)');
  await page.addStyleTag({content: 'main { padding-block: 1800px; }'});
  return page;
}
const inView = (page, detail) => page.evaluate(() => {
  const box = document.querySelector('#code-runner-dialog').getBoundingClientRect();
  return {open: document.querySelector('#code-runner-dialog').matches(':popover-open'), scrolled: scrollY,
    inside: box.height > 100 && box.top >= 0 && box.left >= 0 && box.bottom <= innerHeight && box.right <= innerWidth, top: box.top, bottom: box.bottom};
}).then(seen => assert.ok(seen.open && seen.inside && seen.scrolled > 500, detail + ': ' + JSON.stringify(seen)));
async function pressStop(page, detail) {
  const spot = await page.evaluate(() => {
    const stop = document.querySelector('[data-runner-stop]');
    // On a low screen the panel scrolls inside itself.
    stop.scrollIntoView({block: 'nearest'});
    const box = stop.getBoundingClientRect(), x = box.left + box.width / 2, y = box.top + box.height / 2;
    return {x, y, hit: stop.contains(document.elementFromPoint(x, y)), inside: box.top >= 0 && box.bottom <= innerHeight};
  });
  assert.ok(spot.hit && spot.inside, detail + ': Stop run is on the screen: ' + JSON.stringify(spot));
  await page.mouse.click(spot.x, spot.y);
  await page.waitForFunction(() => runtimeTestCodeRunner.state === 'stopped');
}
for (const [width, height] of [[320, 800], [390, 844], [820, 1180], [320, 420], [390, 420], [820, 360]]) {
  const size = `${width} by ${height} px`;
  test(`Code runner in the introduction opens the panel on the screen, on a scrolled page at ${size}`, {skip}, async t => {
    const page = await longPage(t, {width, height}, {'fake-hold': 'start,run'});
    await page.click('#build');
    await page.locator(intro).getByRole('button', {name: 'Code runner'}).click();
    await inView(page, 'while starting');
    assert.equal(await page.evaluate(() => document.activeElement.matches('[data-runner-close]')), true);
    await letGo(page);
    await phase(page, 'building');
    await inView(page, 'while building');
    await pressStop(page, 'while building');
    await inView(page, 'after Stop run');
  });
  test(`the panel opened from the header stays on the screen, on a scrolled page at ${size}`, {skip}, async t => {
    const page = await longPage(t, {width, height}, {'fake-hold': 'start,run', 'runtime-test:code-runner-intro:1': '1'});
    // Opened at the top of the page, and then the learner scrolls.
    await page.click('#code-runner-open');
    await page.click('[data-runner-start]');
    await page.evaluate(() => scrollTo(0, 1500));
    await page.waitForFunction(() => scrollY > 500);
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
    await inView(page, 'after scrolling');
    // Escape puts the focus on the header's control, which is off the screen.
    // Enter opens the panel again.
    await page.keyboard.press('Escape');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'code-runner-open');
    await page.evaluate(() => scrollTo(0, 1500));
    await page.keyboard.press('Enter');
    await inView(page, 'opened by keyboard');
    await pressStop(page, 'opened by keyboard');
  });
}

for (const [name, source, expected, text, mark] of [
  ['a run whose end the course does not give', 'int main;', 'finished', 'Finished. Go back to the lesson to see the result.', 'neutral'],
  ['an outcome the shell does not know', 'outcome: great', 'finished', 'Finished. Go back to the lesson to see the result.', 'neutral'],
  ['a crash or an exit status that is not 0', 'outcome: program-failed', 'program-failed', 'Your program ran and ended with an error. Go back to the lesson to see it.', 'unavailable'],
  ['a run stopped at the time limit', 'outcome: timed-out', 'timed-out', 'Your program ran out of time and was stopped. Go back to the lesson to see why.', 'unavailable'],
  ['a compiler that is not available', 'outcome: no-compiler', 'no-compiler', 'Your program was not built. The compiler is not available. Go back to the lesson to see why.', 'unavailable'],
  ['a run the learner stopped', 'outcome: stopped', 'stopped', 'Stopped. Your code is kept. Go back to the lesson to run it again.', 'neutral'],
  ['a program that does not build', 'not C', 'build-failed', 'Your program did not build. Go back to the lesson to see why.', 'unavailable'],
  ['a program that stops with an error', 'abort', 'run-failed', 'The run ended with an error. Go back to the lesson to read it.', 'unavailable'],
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

// Each way a start can fail and put the recovery dialog in place of the
// introduction. The learner has not dismissed it, so it is not yet seen.
const stay = '#runtime-recovery-dialog[open] [data-runtime-stay]';
const seenBefore = page => page.evaluate(() => Object.entries(localStorage).filter(([key]) => /intro/.test(key)));
for (const [name, start, breakIt, mend] of [
  ['the runtime’s page does not load', 'run', page => page.route('**/frame.html', route => route.abort()), page => page.unroute('**/frame.html')],
  ['the runtime’s page does not load, from Start in the header', 'header', page => page.route('**/frame.html', route => route.abort()), page => page.unroute('**/frame.html')],
  ['the worker stops while it starts', 'worker', async () => {}, letGo],
  ['the course opens the recovery dialog itself', 'course', async () => {}, letGo],
]) test(`the introduction shows again after a failed start: ${name}`, {skip}, async t => {
  const page = await open(t, {viewport: {width: 390, height: 844}}, ['worker', 'course'].includes(start) ? {'fake-hold': 'start'} : {});
  await page.goto(await serve(t));
  await page.fill('#source', 'int main(void) { return 7; }');
  await breakIt(page);
  if (start === 'header') { await page.click('#code-runner-open'); await page.click('[data-runner-start]'); } else await page.click('#build');
  // The start has reached the frame, and is held there.
  if (['worker', 'course'].includes(start)) await (await runtimeFrame(page)).waitForFunction(() => holding() > 0);
  if (start === 'worker') await page.evaluate(() => runtimeTestCodeRunner.worker.onerror({message: 'gone'}));
  if (start === 'course') await page.evaluate(() => runtimeTestCodeRunner.showRuntimeRecovery());
  await page.waitForSelector(stay);
  assert.doesNotMatch(await page.textContent('#runtime-recovery-dialog'), /lesson/i, 'the course has not said that this is a lesson');
  assert.equal(await page.textContent(stay), 'Stay on page');
  // A job that still goes on does not bring it back over that dialog.
  await page.evaluate(() => runtimeTestCodeRunner.dispatchEvent(new Event('change')));
  assert.equal((await state(page)).open, false, 'the recovery dialog has taken its place');
  assert.deepEqual(await seenBefore(page), [], 'that is not the learner’s dismissal');
  await page.click(stay);
  if (start === 'course') await page.evaluate(() => runtimeTestCodeRunner.release());
  await mend(page);
  await page.evaluate(() => localStorage.removeItem('fake-hold'));
  await page.click('#build');
  await page.waitForSelector(intro + '[open]');
  assert.equal(await page.locator('#runner-intro-warnings').isVisible(), true, 'with the two warnings');
  await page.click('[data-intro-back]');
  assert.equal((await seenBefore(page)).length, 1);
  // The next try really tries again, without a reload, and the code is kept.
  await page.waitForFunction(() => document.querySelector('#build-status').textContent === 'Finished.');
  assert.match(await page.textContent('#build-output'), /ran: \.\/program/);
  assert.equal(await page.inputValue('#source'), 'int main(void) { return 7; }');
  assert.equal(await page.locator('iframe.lab-runtime-frame').count(), 1, 'one runtime frame');
  await page.click('#build');
  await page.waitForTimeout(100);
  assert.equal((await state(page)).open, false, 'and never again once dismissed');
});

for (const mode of ['withdrawn', 'damaged'])
test(`a failure that keeps the introduction open (${mode}) does not count as seen, also after a reload`, {skip}, async t => {
  const page = await open(t, {}, {'fake-runtime-mode': mode});
  await page.goto(await serve(t));
  await page.click('#build');
  await phase(page, 'start-failed');
  assert.deepEqual([(await state(page)).open, await seenBefore(page)], [true, []]);
  assert.equal(await page.locator('#runtime-recovery-dialog[open]').count(), 0);
  await page.evaluate(() => localStorage.removeItem('fake-runtime-mode'));
  await page.reload();
  await page.click('#build');
  await page.waitForSelector(intro + '[open]');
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

test('the recovery dialog uses the course’s word for its page', {skip}, async t => {
  const page = await open(t);
  await page.goto(await serve(t));
  const words = await page.evaluate(async () => {
    const {mountRuntimeRecovery} = await import('./runtime-recovery.mjs');
    document.querySelector('#runtime-recovery-dialog').remove();
    const recovery = mountRuntimeRecovery({place: 'lesson', save: async () => { throw new Error('No room.'); }});
    recovery.open();
    await recovery.reload();
    const dialog = document.querySelector('#runtime-recovery-dialog');
    return [...dialog.querySelectorAll('button, #runtime-recovery-description, [role=alert]')].map(node => node.textContent);
  });
  assert.deepEqual(words, ['If the connection was lost, choose “Stay on lesson”, then Run to try again. If that does not help, reload the lesson while online. Your work is saved before reloading.',
    'Reload cancelled: No room. Keep this lesson open until your work can be saved or exported.', 'Reload lesson', 'Stay on lesson']);
});

test('the course’s own words show, and an old option name is reported', {skip}, async t => {
  const page = await open(t, {}, {'fake-hold': 'start'}), warned = [];
  page.on('console', message => { if (message.type() === 'warning') warned.push(message.text()); });
  await page.goto(await serve(t) + '?course-text');
  await page.fill('#source', '/* outcome: done */');
  await page.click('#build');
  assert.equal((await state(page)).text, 'Linux is starting.');
  await letGo(page); await phase(page, 'done');
  assert.equal((await state(page)).text, 'All done.');
  assert.equal(warned.length, 1);
  assert.match(warned[0], /ignores these text options: introRunning\. Use introStatus instead/);
});

test('the mark turns while work goes on, and stands still under reduced motion', {skip}, async t => {
  const url = await serve(t);
  for (const [reducedMotion, expected] of [['no-preference', 'runner-intro-activity'], ['reduce', 'none']]) {
    const page = await open(t, {reducedMotion}, {'fake-hold': 'start'});
    await page.goto(url);
    await page.click('#build');
    assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('.runner-intro-mark svg')).animationName), expected);
  }
});

test('the mark and the edge have 3:1 contrast in both themes', {skip}, async t => {
  const page = await open(t, {}, {'fake-hold': 'start'});
  await page.goto(await serve(t));
  await page.click('#build');
  for (const [paper, ground] of [['#fff', '#f7faf9'], ['#fffefa', '#faf8f2'], ['#1c302f', '#122122']]) {
    const low = await page.evaluate(([paper, ground]) => {
      document.documentElement.style.cssText = `--paper:${paper}; --page:${ground}`;
      const light = colour => { const part = colour.match(/[\d.]+/g).slice(0, 3).map(value => { value /= 255; return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4; });
        return 0.2126 * part[0] + 0.7152 * part[1] + 0.0722 * part[2]; };
      const ratio = (a, b) => { const [high, low] = [light(a), light(b)].sort((x, y) => y - x); return (high + 0.05) / (low + 0.05); };
      const panel = document.querySelector('.runner-intro-status'), mark = panel.querySelector('.runner-intro-mark'), found = [];
      for (const name of ['busy', 'ready', 'neutral', 'unavailable']) {
        panel.dataset.introMark = name;
        const edge = getComputedStyle(panel).borderLeftColor, fill = getComputedStyle(mark);
        for (const [part, value] of [['edge on dialog', ratio(edge, getComputedStyle(panel.parentElement).backgroundColor)], ['edge on panel', ratio(edge, getComputedStyle(panel).backgroundColor)],
          ['mark on panel', ratio(fill.backgroundColor, getComputedStyle(panel).backgroundColor)], ['symbol on mark', ratio(fill.color, fill.backgroundColor)]])
          if (value < 3) found.push([name, part, value]);
      }
      return found;
    }, [paper, ground]);
    assert.deepEqual(low, [], paper);
  }
});

test('nothing covers the status, at any text size, at the top or scrolled', {skip}, async t => {
  const page = await open(t, {}, {'fake-hold': 'start'});
  await page.goto(await serve(t));
  await page.click('#build');
  for (const [width, height] of [[320, 568], [320, 800], [360, 740], [390, 844], [820, 1180], [740, 360]])
    for (const scale of [100, 130, 200]) {
      await page.setViewportSize({width, height});
      await page.evaluate(size => { document.documentElement.style.fontSize = size + '%'; }, scale);
      await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
      const seen = await page.evaluate(selector => {
        const dialog = document.querySelector(selector), status = dialog.querySelector('.runner-intro-status');
        const share = () => {
          const box = status.getBoundingClientRect();
          let hits = 0;
          for (let step = 0; step < 20; step++) if (status.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height * (step + 0.5) / 20))) hits++;
          return hits / 20;
        };
        dialog.scrollTop = 0;
        const top = share();
        dialog.scrollTop = dialog.scrollHeight;
        // With large text the buttons are not last: they scroll clear of it.
        if (dialog.hasAttribute('data-intro-text-last')) dialog.querySelector('.runner-intro-foot').scrollIntoView();
        const foot = dialog.querySelector('.runner-intro-foot').getBoundingClientRect(), box = status.getBoundingClientRect();
        return {top, end: share(), fixed: dialog.hasAttribute('data-intro-status-fixed'), apart: foot.top >= box.bottom - 1 || !dialog.hasAttribute('data-intro-status-fixed')};
      }, intro);
      const detail = `${width}x${height} at ${scale}%: ${JSON.stringify(seen)}`;
      // On a small phone or a low screen, doubled text makes the title and the
      // status taller than the screen. The status then runs past the fold and
      // scrolls with the text. Still, nothing covers it.
      const small = height <= 568 && scale === 200;
      assert.ok(small ? seen.top > 0.3 : seen.top === 1, detail);
      if (seen.fixed) assert.ok(seen.end === 1 && seen.apart, detail);
      assert.ok(seen.fixed || small, detail);
    }
});

// Every text at this size, also where the page sets one in pixels.
const enlarge = (page, scale) => page.evaluate(size => {
  document.documentElement.style.fontSize = document.body.style.fontSize = 16 * size / 100 + 'px';
}, scale);

test('the warnings are in view when the introduction opens, at any text size, and nothing covers them later', {skip}, async t => {
  const page = await open(t, {}, {'fake-hold': 'start'});
  await page.goto(await serve(t));
  const settled = () => page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
  const read = () => page.evaluate(selector => {
    const dialog = document.querySelector(selector), box = name => dialog.querySelector(name).getBoundingClientRect();
    const warnings = dialog.querySelector('#runner-intro-warnings');
    // Every line of the text itself, seen at both ends.
    const range = document.createRange();
    range.selectNodeContents(warnings);
    const lines = [...range.getClientRects()], hit = (x, y) => warnings.contains(document.elementFromPoint(x, y));
    return {seen: lines.filter(line => hit(line.left + 2, line.top + 2) && hit(line.right - 2, line.bottom - 2)).length, lines: lines.length,
      order: ['compact', 'warnings-first', 'text-last'].filter(name => dialog.hasAttribute('data-intro-' + name)).join(), scroll: dialog.scrollTop,
      wide: dialog.scrollWidth - dialog.clientWidth,
      size: getComputedStyle(warnings).fontSize, status: Math.round((innerHeight - box('.runner-intro-status').top) / box('.runner-intro-status').height * 100)};
  }, intro);
  for (const [width, height] of [[390, 844], [390, 740], [360, 640], [320, 568], [820, 1180]]) for (const scale of [100, 150, 175, 200]) {
    await page.setViewportSize({width, height});
    await page.reload();
    await enlarge(page, scale);
    await page.click('#build');
    await page.waitForSelector(intro + '[open]');
    await settled();
    const opened = await read(), detail = `${width}x${height} at ${scale}%: ${JSON.stringify(opened)}`;
    if (process.env.SHELL_EVIDENCE) console.log('# ' + detail);
    assert.equal(opened.scroll, 0, detail);
    assert.ok(opened.lines > 0 && opened.seen === opened.lines, detail);
    assert.equal(opened.wide, 0, detail);
    if (scale === 100) assert.doesNotMatch(opened.order, /compact|first/, detail);
    // The status comes first wherever both fit once the space has given way.
    if (width >= 390) assert.doesNotMatch(opened.order, /first/, detail);
    assert.equal(parseFloat(opened.size), 16 * scale / 100, detail);
    // A shorter or longer status neither covers them nor changes the order.
    for (const words of ['Done.', 'Linux is starting. ' + 'It is still loading its files. '.repeat(3), 'Building your program…']) {
      await page.evaluate(([selector, value]) => { document.querySelector(selector + ' [data-intro-status]').textContent = value; }, [intro, words]);
      await settled();
      const now = await read();
      assert.equal(now.order, opened.order, detail + words);
      const covered = await page.evaluate(selector => {
        const dialog = document.querySelector(selector), foot = dialog.querySelector('.runner-intro-foot').getBoundingClientRect();
        const box = dialog.querySelector('#runner-intro-warnings').getBoundingClientRect();
        return dialog.hasAttribute('data-intro-foot-fixed') && foot.top < box.bottom;
      }, intro);
      assert.equal(covered, false, detail + words);
    }
  }
});

test('large text brings the source line up, under the status and the warnings', {skip}, async t => {
  const page = await open(t, {}, {'fake-hold': 'start'});
  await page.goto(await serve(t));
  await page.click('#build');
  for (const [width, height] of [[390, 740], [360, 640], [320, 568]]) for (const scale of [100, 200]) {
    await page.setViewportSize({width, height});
    await page.evaluate(size => { document.documentElement.style.fontSize = size + '%'; }, scale);
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
    const read = () => page.evaluate(selector => {
      const dialog = document.querySelector(selector);
      dialog.scrollTop = 0;
      const top = name => dialog.querySelector(name).getBoundingClientRect().top;
      return {order: ['.runner-intro-status', '#runner-intro-warnings', '#runner-intro-purpose', '#runner-intro-policy', 'summary'].sort((a, b) => top(a) - top(b)),
        line: Math.round((top('summary') + dialog.scrollTop) / innerHeight * 10) / 10, wide: dialog.scrollWidth - dialog.clientWidth};
    }, intro);
    const seen = await read(), detail = `${width}x${height} at ${scale}%: ${JSON.stringify(seen)}`;
    if (process.env.SHELL_EVIDENCE) console.log('# ' + detail);
    // Where both do not fit on the first screen, the warnings come before the status.
    assert.deepEqual(seen.order.slice(0, 2).sort(), ['#runner-intro-warnings', '.runner-intro-status'], detail);
    if (scale === 100) assert.equal(seen.order[0], '.runner-intro-status', detail);
    assert.equal(seen.order.indexOf('summary'), scale === 200 ? 2 : 4, detail);
    assert.equal(seen.wide, 0, detail);
    // Opening the list moves nothing above it.
    await page.click(intro + ' summary');
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
    assert.deepEqual((await read()).order, seen.order, detail);
    await page.click(intro + ' summary');
    await page.evaluate(selector => { document.querySelector(selector).scrollTop = 0; }, intro);
  }
});

test('the list leaves out hidden links, keeps downloads, and is read again when the dialog opens', {skip}, async t => {
  const page = await open(t, {}, {'fake-hold': 'start'});
  await page.route('**/course/', async route => {
    const response = await route.fetch();
    await route.fulfill({response, body: (await response.text()).replace('<ul class="source-files">',
      '<p hidden><a href="./hidden">Hidden</a></p><p><a href="./notes.txt" download>Notes</a></p><ul class="source-files">')});
  });
  await page.goto(await serve(t));
  await page.waitForSelector('#code-runner-open');
  const listed = () => page.evaluate(selector => [...document.querySelectorAll(selector + ' [data-intro-sources] a')]
    .map(link => [link.getAttribute('href'), link.hasAttribute('download')]), intro);
  const before = await listed();
  assert.deepEqual(before.map(([href]) => href), ['./runtime-demo/v0.0.1/frame.html', './notes.txt', './source.tar.gz', 'https://github.com/snowch-labs/runtime-demo/releases/tag/runtime-demo-v0.0.1', './report']);
  assert.deepEqual(before.filter(([, download]) => download).map(([href]) => href), ['./notes.txt']);
  await page.evaluate(() => { document.querySelector('#source-and-licences a[href*="/releases/tag/"]').setAttribute('href', './newer'); });
  await page.click('#build');
  assert.ok((await listed()).some(([href]) => href === './newer'), 'the block changed after the page loaded');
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
  // Keyboard: title, Back to lesson, Code runner, the line, then back round.
  const focused = () => page.evaluate(() => document.activeElement.textContent.trim());
  const press = async (key, expected) => { await page.keyboard.press(key); assert.equal(await focused(), expected); };
  await press('Tab', 'Back to lesson'); await press('Tab', 'Code runner'); await press('Tab', 'Source and licences');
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
  assert.equal(await page.locator('#runner-intro-warnings').count(), 0, 'a course without a guest has no guest warnings');
  await page.waitForSelector('#code-runner-open');
  assert.equal(await page.locator(intro + ' details').count(), 0);
  const thrown = await page.evaluate(async () => {
    const {mountCodeRunner} = await import('./code-runner-host.mjs');
    document.querySelector('#source-and-licences').remove();
    try { mountCodeRunner({appId: 'other', createBackend: () => {}, headerTargets: ['.site-nav'], sources: true}); return null; }
    catch (error) { return [error.message, 'otherCodeRunner' in window]; }
  });
  assert.deepEqual(thrown, ['mountCodeRunner found no links in the page’s source block.', false]);
  // No place for the control means no introduction, so nothing may start.
  await page.goto(url);
  assert.deepEqual(await page.evaluate(async () => {
    const {mountCodeRunner} = await import('./code-runner-host.mjs');
    try { mountCodeRunner({appId: 'other', createBackend: () => {}, headerTargets: ['.nowhere'], sources: true}); return null; }
    catch (error) { return [/found no header/.test(error.message), 'otherCodeRunner' in window]; }
  }), [true, false]);
});
