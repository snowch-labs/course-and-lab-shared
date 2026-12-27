// SPDX-License-Identifier: MIT
// Browser journeys for the tabs of a program of several files: file-tabs.mjs and
// program-files.mjs on one small page (fixtures/program-files/tabs.html).
// Skips if the Playwright package is missing.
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
const shell = fileURLToPath(new URL('..', import.meta.url)), fixture = join(shell, 'tests/fixtures/program-files');
const types = {html: 'text/html', mjs: 'text/javascript', css: 'text/css'};

let browser, server, address;
test.before(async () => {
  if (skip) return;
  server = createServer(async (request, response) => {
    const name = new URL(request.url, 'http://localhost').pathname.slice(1);
    try {
      if (name.includes('..') || name.includes('/')) throw Error();
      const body = await readFile(join(fixture, name)).catch(() => readFile(join(shell, 'src', name)));
      response.writeHead(200, {'Content-Type': types[name.split('.').at(-1)] ?? 'text/plain'}).end(body);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  address = `http://127.0.0.1:${server.address().port}/tabs.html`;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
});
test.after(async () => { await browser?.close(); server?.close(); });

async function open(t, {width = 390, height = 780, theme, text} = {}) {
  const context = await browser.newContext({viewport: {width, height}, hasTouch: width < 800, isMobile: width < 800});
  t.after(() => context.close());
  const page = await context.newPage(), errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  await page.goto(address);
  await page.waitForFunction(() => globalThis.lesson);
  if (theme) await page.evaluate(value => { document.documentElement.dataset.theme = value; }, theme);
  if (text) await page.evaluate(size => { document.documentElement.style.fontSize = size; }, text);
  return page;
}
const tab = (page, name) => page.getByRole('tab', {name, exact: true});
const chosen = page => page.evaluate(() => [...document.querySelectorAll('[role=tab]')].map(node =>
  [node.querySelector('.file-name').firstChild.data, node.getAttribute('aria-selected'), node.tabIndex]).filter(([, selected]) => selected === 'true').map(([name, , index]) => [name, index]));
const editor = page => page.inputValue('#code');

test('the tabs are a tablist, the editor its tabpanel, and a note says how many files make the program', {skip}, async t => {
  const page = await open(t, {width: 1024});
  const list = page.getByRole('tablist', {name: 'Files'});
  assert.deepEqual(await list.getByRole('tab').allTextContents(), ['main.c', 'count.h', 'count.c']);
  assert.deepEqual(await chosen(page), [['main.c', 0]]);
  assert.deepEqual(await page.$$eval('[role=tab]', nodes => nodes.map(node => node.tabIndex)), [0, -1, -1], 'one tab in the Tab order');
  const panel = await page.evaluate(() => {
    const box = document.querySelector('#editor'), first = document.querySelector('[role=tab]');
    return [box.getAttribute('role'), box.getAttribute('aria-labelledby') === first.id, first.getAttribute('aria-controls') === box.id];
  });
  assert.deepEqual(panel, ['tabpanel', true, true]);
  assert.equal(await page.textContent('.file-note'), 'Three files make one program. Choose a file to see it and change it.');
  assert.equal(await page.evaluate(() => document.getElementById(document.querySelector('[role=tablist]').getAttribute('aria-describedby'))?.className), 'file-note',
    'the note describes the tablist');
  assert.match(await editor(page), /^#include <stdio.h>/);
  // The tabs stand just above the editor, and the note just below it.
  assert.deepEqual(await page.evaluate(() => {
    const box = document.querySelector('#editor');
    return [box.previousElementSibling.className, box.nextElementSibling.className];
  }), ['file-tabs', 'file-note']);
});

test('arrow keys, Home and End choose a file, and the editor shows it with the learner\'s changes kept', {skip}, async t => {
  const page = await open(t, {width: 1024});
  await page.focus('#before');
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.textContent), 'main.c', 'Tab reaches the chosen tab');
  await page.keyboard.press('ArrowRight');
  assert.deepEqual(await chosen(page), [['count.h', 0]]);
  assert.equal(await page.evaluate(() => document.activeElement.textContent), 'count.h');
  assert.equal(await editor(page), 'int count(const char *text);');
  await page.keyboard.press('End');
  assert.deepEqual(await chosen(page), [['count.c', 0]]);
  await page.keyboard.press('ArrowRight');
  assert.deepEqual(await chosen(page), [['main.c', 0]], 'the last tab goes on to the first');
  await page.keyboard.press('ArrowLeft');
  assert.deepEqual(await chosen(page), [['count.c', 0]], 'and back');
  await page.keyboard.press('Home');
  assert.deepEqual(await chosen(page), [['main.c', 0]]);
  // Tab leaves the tabs for the editor.
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'code');

  // A change in one file stays when the learner looks at another.
  await tab(page, 'count.h').click();
  await page.fill('#code', 'int count(const char *word);');
  await tab(page, 'main.c').click();
  assert.match(await editor(page), /^#include <stdio.h>/);
  await tab(page, 'count.h').click();
  assert.equal(await editor(page), 'int count(const char *word);');
  assert.match(await page.evaluate(() => lesson.whole()), /^#file main\.c\n[^]*\n#file count\.h\nint count\(const char \*word\);\n#file count\.c\n/);
});

test('a tab whose file has a fault has a mark and says so to a screen reader', {skip}, async t => {
  const page = await open(t, {width: 1024});
  await tab(page, 'count.c').focus();
  await page.evaluate(() => lesson.tabs.mark(['count.h']));
  assert.equal(await page.getByRole('tab', {name: /^count\.h ?, has a fault$/}).count(), 1);
  assert.equal(await page.locator('.file-fault').count(), 1);
  assert.equal(await page.getAttribute('.file-fault', 'aria-hidden'), 'true');
  assert.equal(await page.evaluate(() => document.activeElement.textContent), 'count.c', 'the focus stays on its tab');
  // The mark is not only colour: it is a shape that the other tabs do not have.
  const box = await page.locator('.file-fault').boundingBox();
  assert.ok(box.width >= 8 && box.height >= 8, JSON.stringify(box));
  // The tabs are changed in place, not drawn again.
  assert.equal(await page.evaluate(() => { const before = document.querySelector('[role=tab]'); lesson.tabs.mark(['main.c']); return before === document.querySelector('[role=tab]'); }), true);
  await page.evaluate(() => lesson.tabs.mark([]));
  assert.equal(await page.locator('.file-fault').count(), 0);
  assert.equal(await page.locator('.file-tab .visually-hidden').count(), 0);
  assert.equal(await page.evaluate(() => document.activeElement.textContent), 'count.c');
  // A new program, such as the lesson's program again after Reset, has no marks.
  await page.evaluate(() => lesson.tabs.mark(['count.h']));
  await page.evaluate(() => lesson.load(lesson.whole()));
  assert.equal(await page.locator('.file-fault').count(), 0, 'show() takes the old marks away');
});

test('select() calls onChoose and can give the tab the focus; show() can choose by name', {skip}, async t => {
  const page = await open(t, {width: 1024});
  assert.equal(await page.evaluate(() => lesson.tabs.select('count.c')), true);
  assert.deepEqual(await page.evaluate(() => lesson.chosen), [{index: 2, name: 'count.c', previous: 'main.c'}]);
  assert.equal(await page.evaluate(() => document.activeElement.localName), 'body', 'no focus without {focus}');
  assert.match(await editor(page), /int count\(const char \*text\) \{/);
  assert.equal(await page.evaluate(() => lesson.tabs.select('count.c')), false, 'the same file again');
  assert.equal(await page.evaluate(() => lesson.tabs.select('nothing.c')), false);
  assert.equal(await page.evaluate(() => lesson.chosen.length), 1);
  await page.evaluate(() => lesson.tabs.select(1, {focus: true}));
  assert.equal(await page.evaluate(() => document.activeElement.textContent), 'count.h');
  // A program without the file in view starts at the file named.
  await page.evaluate(() => { lesson.tabs.show(['a.c', 'b.h', 'c.c'], 'c.c'); });
  assert.equal(await page.evaluate(() => lesson.tabs.name), 'c.c');
  assert.equal(await page.evaluate(() => document.activeElement.textContent), 'c.c', 'the focus stays in the tabs');
});

test('place() puts the tabs into a bar, and text changes the words', {skip}, async t => {
  const page = await open(t, {width: 1024});
  const result = await page.evaluate(async () => {
    const {mountFileTabs} = await import('./file-tabs.mjs');
    const card = document.createElement('div');
    card.innerHTML = '<div class="bar"><label for="other">main.c</label></div><div class="editor" id="other-box"><textarea id="other"></textarea></div><p id="after"></p>';
    document.body.append(card);
    const box = card.querySelector('.editor');
    const tabs = mountFileTabs(box, {label: 'Files of the task', place: (strip, note) => { card.querySelector('.bar').prepend(strip); card.querySelector('#after').before(note); },
      text: {note: n => `${n} files here.`, fault: ' (fault)'}});
    tabs.show(['x.c', 'y.h']);
    tabs.mark(['y.h']);
    const strip = card.querySelector('[role=tablist]');
    return {inBar: strip.parentElement.className, label: strip.getAttribute('aria-label'), note: card.querySelector('.file-note').textContent,
      noteBefore: card.querySelector('.file-note').nextElementSibling.id, fault: strip.children[1].textContent, role: box.getAttribute('role')};
  });
  assert.deepEqual(result, {inBar: 'bar', label: 'Files of the task', note: '2 files here.', noteBefore: 'after', fault: 'y.h (fault)', role: 'tabpanel'});
});

test('a new program keeps the file in view if it has it, and a plain program has no tabs', {skip}, async t => {
  const page = await open(t, {width: 1024});
  await tab(page, 'count.h').click();
  await page.evaluate(() => lesson.load('#file main.c\nint main(void) { return 0; }\n#file count.h\nint count(void);'));
  assert.deepEqual(await chosen(page), [['count.h', 0]]);
  assert.equal(await page.textContent('.file-note'), 'Two files make one program. Choose a file to see it and change it.');
  await page.evaluate(() => lesson.load('#file main.c\nint main(void) { return 0; }'));
  assert.equal(await page.isVisible('[role=tablist]'), false, 'one file has no tabs');
  assert.equal(await page.getAttribute('#editor', 'role'), null);
  await page.evaluate(() => lesson.load('int main(void) { return 0; }'));
  assert.equal(await page.isVisible('[role=tablist]'), false);
  assert.equal(await page.isVisible('.file-note'), false);
  assert.equal(await page.getAttribute('#editor', 'role'), null);
  assert.equal(await editor(page), 'int main(void) { return 0; }');
});

// The contrast of a tab's name with its background, from the computed colours.
const looks = page => page.$$eval('[role=tab]', nodes => {
  const rgb = value => value.match(/[\d.]+/g).slice(0, 3).map(Number);
  const light = ([r, g, b]) => [r, g, b].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; })
    .reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
  const ratio = (a, b) => { const [x, y] = [light(rgb(a)), light(rgb(b))].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
  return nodes.map(node => {
    const style = getComputedStyle(node), box = node.getBoundingClientRect();
    return {name: node.textContent, contrast: ratio(style.color, style.backgroundColor), weight: style.fontWeight,
      width: box.width, height: box.height, left: box.left, right: box.right};
  });
});

for (const width of [320, 390, 1024]) for (const theme of ['light', 'dark']) for (const text of [undefined, '212%']) {
  test(`at ${width} px, ${theme}${text ? ', text at 200%' : ''}: the tabs fit, can be touched and can be read`, {skip}, async t => {
    const page = await open(t, {width, theme, text});
    await page.evaluate(() => lesson.tabs.mark(['count.c']));
    const tabs = await looks(page);
    const background = await page.evaluate(() => getComputedStyle(document.documentElement).backgroundColor);
    assert.equal(background, theme === 'dark' ? 'rgb(18, 33, 34)' : 'rgb(250, 248, 242)', 'the theme is the one asked for');
    for (const one of tabs) {
      assert.ok(one.width >= 44 && one.height >= 44, `${one.name} is at least 44 px square: ${one.width} x ${one.height}`);
      assert.ok(one.left >= 0 && one.right <= width, `${one.name} is inside the screen: ${one.left} to ${one.right}`);
      assert.ok(one.contrast >= 4.5, `${one.name} can be read: ${one.contrast.toFixed(2)}`);
    }
    assert.equal(tabs[0].weight, '700', 'the chosen tab is bold, not only another colour');
    assert.ok(tabs.slice(1).every(one => one.weight !== '700'));
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scrolling');
    // Long names wrap inside their tab.
    await page.evaluate(() => lesson.load(`#file ${'a_long_name_of_a_file'.repeat(2)}.c\nint x;\n#file b.h\n`));
    const long = await looks(page);
    assert.ok(long.every(one => one.left >= 0 && one.right <= width), JSON.stringify(long));
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scrolling with a long name');
  });
}
