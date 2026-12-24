// SPDX-License-Identifier: MIT
// The Calculator control and its panel, in a browser.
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
const source = fileURLToPath(new URL('../src/', import.meta.url));
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Lesson</title>
<link rel="stylesheet" href="/app-status.css"><link rel="stylesheet" href="/course-parts.css"><link rel="stylesheet" href="/calculator.css">
<header class="site-header"><a class="brand" href="/"><span>x1</span> <span>A course</span></a><div class="header-actions"><button type="button" id="app-status-open" class="lab-header-control">S</button></div></header>
<main><h1>Lesson</h1><textarea id="program">li t0, 1</textarea><p style="height:3000px">Text</p></main><script type="module" src="/page.mjs"></script></html>`;

async function open(t, options = {}, missing = '') {
  const asked = [];
  const server = createServer(async (request, response) => {
    const {pathname} = new URL(request.url, 'http://localhost');
    asked.push(pathname);
    try {
      if (pathname === missing) throw Error();
      const body = pathname === '/' ? html : pathname === '/page.mjs' ? "import {mountCalculator} from '/calculator.mjs'; mountCalculator();" : await readFile(join(source, pathname.slice(1)));
      // A course's own policy: no style or script in the page itself.
      response.writeHead(200, {'Content-Type': pathname.endsWith('.mjs') ? 'text/javascript' : pathname.endsWith('.css') ? 'text/css' : 'text/html', 'Content-Security-Policy': "default-src 'self'; style-src 'self' 'unsafe-hashes' 'unsafe-inline'"}).end(body);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());
  let browser;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  const page = await (await browser.newContext({viewport: {width: 390, height: 844}, ...options})).newPage(), errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  if (!missing) t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForSelector('#calculator-open');
  const read = async name => (await page.textContent(`[data-reading=${name}] b`)).replaceAll('\u2212', '-');
  const start = async () => { await page.click('#calculator-open'); await page.waitForSelector('#calculator[open]'); };
  const tap = async (...keys) => { for (const key of keys) await page.click(`#calculator [data-key="${key}"]`); };
  return {page, asked, read, start, tap, shown: () => page.evaluate(() => document.querySelector('#calculator')?.open === true), focus: () => page.evaluate(() => document.activeElement.id || document.activeElement.dataset.reading || document.activeElement.className)};
}

test('It loads only when it first opens, says so when it cannot, and can be tried again', {skip}, async t => {
  const {page, asked, start} = await open(t);
  assert.equal(asked.some(name => /panel|math/.test(name)), false);
  assert.deepEqual(await page.$$eval('.header-actions button', buttons => buttons.map(({id}) => id)), ['calculator-open', 'app-status-open']);
  assert.equal(await page.getAttribute('#calculator-open', 'aria-label'), 'Calculator');
  await start();
  assert.equal(asked.filter(name => /panel|math/.test(name)).length, 2);
  const broken = await open(t, {}, '/calculator-panel.mjs');
  await broken.page.click('#calculator-open');
  await broken.page.waitForSelector('.calc-failed');
  assert.match(await broken.page.textContent('.calc-failed'), /could not be loaded/);
});

test('A sum by touch: three readings, the bits, the note and the working', {skip}, async t => {
  const {page, read, start, tap} = await open(t);
  await start();
  await page.click('[data-size="8"]');
  await tap('2', '4', '0', 'add', '1', '6', 'equals');
  assert.deepEqual([await read('unsigned'), await read('signed'), await read('hex')], ['0', '0', '00']);
  assert.equal(await page.textContent('[data-note]'), '256 does not fit in 8 bits, so it wraps to 0.');
  assert.match(await page.textContent('[data-heard]'), /^Unsigned 0\. 256 does not fit/);
  const height = await page.evaluate(() => document.querySelector('#calculator').offsetHeight);
  await page.click('[data-how]');
  assert.equal(await page.textContent('.calc-work .is-carry'), 'Carry111');
  assert.equal(await page.evaluate(() => document.querySelector('#calculator').offsetHeight), height, 'the keys keep their room');
  assert.equal(await page.evaluate(() => document.querySelector('[data-keys]').inert), true);
  await page.click('[data-how]');
  await page.click('[data-bit="7"]');
  assert.deepEqual([await read('unsigned'), await read('signed'), await read('hex')], ['128', '-128', '80']);
  assert.equal(await page.getAttribute('[data-bit="7"]', 'aria-pressed'), 'true');
  assert.equal(await page.isVisible('[data-how]'), false, 'the number is no longer the answer of the sum');
});

test('The keyboard alone: type, choose a reading, look at the higher bits, close', {skip}, async t => {
  const {page, read, start, shown, focus} = await open(t);
  await page.focus('#calculator-open');
  await page.keyboard.press('Enter');
  await page.waitForSelector('#calculator[open]');
  assert.equal(await focus(), 'unsigned');
  await page.keyboard.type('7-9');
  await page.keyboard.press('Enter');
  assert.deepEqual([await read('unsigned'), await read('signed'), await read('hex')], ['4,294,967,294', '-2', 'FFFF FFFE']);
  await page.focus('[data-reading=hex]');
  await page.keyboard.press('Space');
  await page.keyboard.type('ff');
  assert.equal(await read('unsigned'), '255');
  await page.focus('[data-move="1"]');
  for (let i = 0; i < 5; i++) await page.keyboard.press('Enter');
  assert.equal(await page.textContent('[data-range]'), 'Bits 31 to 24', 'Enter pushes the button that has the focus, and stops at the end');
  assert.equal(await page.evaluate(() => document.activeElement.dataset.move), '1');
  await page.keyboard.press('Escape');
  assert.equal(await shown(), false);
  assert.equal(await focus(), 'calculator-open');
  await start();
  assert.equal(await read('unsigned'), '255', 'the number is still there');
});

test('Enter presses the button with the focus, and typing always goes on', {skip}, async t => {
  const {page, read, start, tap, focus, shown} = await open(t, {viewport: {width: 820, height: 1180}});
  await start();
  await page.focus('[data-reading=hex]');
  await page.keyboard.press('Enter');
  assert.equal(await page.getAttribute('[data-reading=hex]', 'aria-pressed'), 'true');
  await page.focus('[data-key="9"]');
  await page.keyboard.press('Enter');
  assert.equal(await read('unsigned'), '9');
  await page.focus('[data-key=clear]');
  await page.keyboard.press('Enter');
  assert.equal(await read('unsigned'), '0');
  await page.click('[data-reading=unsigned]');
  await tap('7');
  await page.keyboard.type('+1');
  await page.keyboard.press('Enter');
  assert.equal(await read('unsigned'), '8', 'a tap, and then the keyboard');
  for (const times of [1, 2]) {
    for (let i = 0; i < times; i++) await page.click('[data-how]');
    await page.keyboard.type('42');
    assert.equal(await read('unsigned'), '42');
    assert.equal(await focus(), 'unsigned');
    await page.keyboard.type('+1');
    await page.keyboard.press('Enter');
  }
  await page.click('[data-how]');
  await page.click('[data-bit="0"]');
  await page.keyboard.press('Escape');
  assert.equal(await shown(), false);
});

test('It stays in view when a phone is turned, with its number and the focus', {skip}, async t => {
  const {page, read, start, shown} = await open(t, {viewport: {width: 844, height: 390}, reducedMotion: 'reduce'});
  await start();
  await page.keyboard.type('12');
  for (const viewport of [{width: 390, height: 844}, {width: 844, height: 390}, {width: 390, height: 844}]) {
    await page.setViewportSize(viewport);
    await page.waitForFunction(wide => document.querySelector('#calculator').matches(':modal') !== wide, viewport.width > 768);
    const box = await page.evaluate(() => { const {top, bottom} = document.querySelector('#calculator').getBoundingClientRect(); return [top >= 0, bottom <= innerHeight + 1, document.querySelector('#calculator').contains(document.activeElement), document.querySelector('#calculator-open').getAttribute('aria-expanded')]; });
    assert.deepEqual(box, [true, true, true, 'true'], JSON.stringify(viewport));
  }
  assert.equal(await read('unsigned'), '12');
  await page.keyboard.press('Escape');
  assert.equal(await shown(), false);
});

test('From 48rem the lesson beside it still works, and nothing in the lesson changes', {skip}, async t => {
  const {page, read, start, shown} = await open(t, {viewport: {width: 820, height: 1180}});
  await start();
  await page.fill('#program', 'li t0, 2');
  assert.equal(await read('unsigned'), '0', 'typing in the lesson is not typing in the calculator');
  await page.mouse.move(100, 600);
  await page.mouse.wheel(0, 400);
  await page.waitForFunction(() => scrollY > 0);
  assert.equal(await shown(), true);
  await page.evaluate(() => scrollTo(0, 0));
  await page.click('#calculator-open');
  assert.equal(await shown(), false);
  assert.equal(await page.inputValue('#program'), 'li t0, 2');
});

test('On a wide screen a button moves it to the other side', {skip}, async t => {
  const {page, start} = await open(t, {viewport: {width: 1280, height: 800}, reducedMotion: 'reduce'});
  await start();
  const sides = () => page.evaluate(() => { const {left, right} = document.querySelector('#calculator').getBoundingClientRect(); return [left < 40, innerWidth - right < 40]; });
  assert.deepEqual(await sides(), [false, true]);
  await page.focus('[data-other]');
  await page.keyboard.press('Enter');
  assert.deepEqual(await sides(), [true, false]);
  await page.click('[data-other]');
  assert.deepEqual(await sides(), [false, true]);
  const phone = await open(t);
  await phone.start();
  assert.equal(await phone.page.isVisible('[data-other]'), false);
});

test('On a phone a tap beside it closes it', {skip}, async t => {
  const {page, start, shown} = await open(t);
  await start();
  await page.mouse.click(200, 20);
  assert.equal(await shown(), false);
});

test('It fits from a small phone to one on its side, with large text, and can be tapped', {skip}, async t => {
  for (const viewport of [{width: 320, height: 568}, {width: 390, height: 844}, {width: 844, height: 390}, {width: 820, height: 1180}, {width: 1280, height: 800}]) for (const large of [false, true]) {
    const {page, start, tap} = await open(t, {viewport, reducedMotion: 'reduce'});
    if (large) await page.addStyleTag({content: 'html{font-size:200%!important}'});
    await start();
    await page.click('[data-size="64"]');
    await tap('0', 'sub', '1', 'equals');
    for (const how of [false, true]) {
      if (how) await page.click('[data-how]');
      const found = await page.evaluate(() => {
        const panel = document.querySelector('#calculator'), box = panel.getBoundingClientRect(), wrong = [];
        if (box.left < 0 || box.right > innerWidth || box.top < 0 || box.bottom > innerHeight + 1) wrong.push(`outside: ${[box.left, box.right, box.top, box.bottom]}`);
        if (panel.scrollWidth > panel.clientWidth) wrong.push('scrolls sideways');
        for (const button of panel.querySelectorAll('button')) {
          if (!button.checkVisibility({visibilityProperty: true})) continue;
          const {width, height} = button.getBoundingClientRect();
          if (height < 43.5 || width < (button.dataset.bit || button.dataset.key ? 24 : 43.5)) wrong.push(`${button.getAttribute('aria-label') ?? button.textContent} ${width}x${height}`);
          if (button.scrollWidth > button.clientWidth + 1) wrong.push(`${button.getAttribute('aria-label') ?? button.textContent} is cut`);
        }
        // The digits of the working do not touch.
        for (const cell of panel.querySelectorAll('.calc-work td')) {
          const words = document.createRange();
          words.selectNodeContents(cell);
          if (words.getBoundingClientRect().width > cell.getBoundingClientRect().width) { wrong.push('digits touch'); break; }
        }
        return wrong;
      });
      assert.deepEqual(found, [], JSON.stringify({viewport, large, how}));
    }
    await page.context().close();
  }
});
