// SPDX-License-Identifier: MIT
// Browser journeys for typing into a running program: program-input.mjs and the
// frame's commands, on one small lesson (fixtures/runtime/typing.html) with the
// fake runtime frame. Skips if the Playwright package is missing.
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
const shell = fileURLToPath(new URL('..', import.meta.url)), fixture = join(shell, 'tests/fixtures/runtime');
const types = {html: 'text/html', mjs: 'text/javascript', css: 'text/css', json: 'application/json'};

async function open(t, {mode = 'typing', width = 390, height = 780} = {}) {
  const server = createServer(async (request, response) => {
    const path = new URL(request.url, 'http://localhost').pathname, name = path.replace('/course/', '');
    const send = body => response.writeHead(200, {'Content-Type': types[path.split('.').at(-1)] ?? 'text/plain'}).end(body);
    try {
      if (path.includes('..')) throw Error();
      if (path.startsWith('/runtime-demo/')) return send(await readFile(join(fixture, path)));
      if (name === 'runtime.json') return send((await readFile(join(fixture, name), 'utf8')).replace('__ORIGIN__', 'http://' + request.headers.host));
      return send(await readFile(join(fixture, name)).catch(() => readFile(join(shell, 'src', name))));
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => server.close());
  let browser;
  try { browser = await chromium.launch({channel: 'chromium'}); }
  catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  const context = await browser.newContext({viewport: {width, height}, hasTouch: true, isMobile: width < 800});
  await context.addInitScript(value => {
    localStorage.setItem('fake-runtime-mode', value);
  }, mode);
  const page = await context.newPage(), errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  t.after(() => assert.deepEqual(errors, [], 'no page errors'));
  await page.goto(`http://127.0.0.1:${server.address().port}/course/typing.html`);
  return page;
}
const says = (page, words) => page.waitForFunction(text => document.querySelector('#status').textContent.includes(text), words);
// The first start opens the runner's introduction. Closing it gives the focus back.
async function build(page) {
  await page.tap('#build');
  const back = page.locator('#code-runner-intro-dialog[open]').getByRole('button', {name: 'Back to lesson'});
  await back.click();
}
const field = '.program-input input', shown = page => page.textContent('#output');
const described = page => page.textContent('.program-input [id$="-question"]');
const answer = async (page, line) => { await page.fill(field, line); await page.press(field, 'Enter'); };

test('the learner types when the program asks, and the field keeps its place and the focus', {skip}, async t => {
  const page = await open(t);
  assert.equal(await page.isVisible('.program-input'), false, 'no field before the program asks');
  assert.equal(await page.isVisible('#stop'), false);
  await build(page);
  await says(page, 'waiting for you. Welcome. Number from 1 to 10:');
  assert.equal(await described(page), '', 'the field has the focus, so its question is said once');
  assert.equal(await shown(page), 'Welcome.\nNumber from 1 to 10: ');
  assert.equal(await page.textContent('.program-waiting'), 'The program is waiting for you.');
  assert.equal(await page.isVisible('#stop'), true);
  await page.tap(field);
  assert.equal(await page.getAttribute(field, 'inputmode'), 'numeric', 'the question asks for a number');
  const place = await page.locator(field).evaluate(node => { globalThis.first = node; return node.getBoundingClientRect().x; });

  await answer(page, '99');
  await page.waitForFunction(() => document.querySelector('#output').textContent.split('Number from').length === 3);
  await says(page, 'waiting for you. Not from 1 to 10. Number from 1 to 10:'); // The reason is announced too.
  assert.equal(await described(page), '');
  assert.equal(await shown(page), 'Welcome.\nNumber from 1 to 10: 99\nNot from 1 to 10.\nNumber from 1 to 10: ');
  assert.deepEqual(await page.locator('#output .program-typed').allTextContents(), ['99\n']);
  assert.deepEqual(await page.evaluate(() => [document.activeElement === globalThis.first, globalThis.first.value,
    globalThis.first.getBoundingClientRect().x]), [true, '', place]);

  // A name needs letters: the keyboard follows the question. A tap on Enter
  // keeps the focus in the field, so the phone's keyboard stays open.
  await page.fill(field, '5');
  await page.tap('.program-enter');
  await says(page, 'Your name:');
  assert.equal(await page.getAttribute(field, 'inputmode'), 'text');
  assert.equal(await page.evaluate(() => document.activeElement === globalThis.first), true);
  await answer(page, 'Ada <b>');
  await says(page, 'The program ended: exit 0');
  assert.match(await shown(page), /Your name: Ada <b>\nHello, Ada <b>\.\n$/);
  assert.equal(await page.isVisible('.program-input'), false);
  assert.equal(await page.isVisible('#stop'), false);
  assert.equal(await page.evaluate(() => document.activeElement.id), 'build', 'the focus goes to the next control');
});

test('a line entered early waits for the question; Ctrl+D ends the input; Stop ends the program only', {skip}, async t => {
  const page = await open(t);
  await build(page);
  await says(page, 'Number from 1 to 10:');
  // Both lines at once: the second one before the program has asked again.
  await page.evaluate(selector => {
    const input = document.querySelector(selector);
    for (const line of ['7', 'Bo']) { input.value = line; input.form.requestSubmit(); }
  }, field);
  await says(page, 'The program ended: exit 0');
  assert.match(await shown(page), /: 7\nYour name: Bo\nHello, Bo\.\n$/);

  await page.tap('#build');
  await says(page, 'Number from 1 to 10:');
  await page.press(field, 'Control+d');
  await says(page, 'The program ended: exit 1');

  await page.tap('#build');
  await says(page, 'Number from 1 to 10:');
  await page.tap('#stop');
  await says(page, 'The program ended: stop');

  // While it runs on and never asks.
  await page.tap('#build');
  await says(page, 'Number from 1 to 10:');
  await answer(page, '1');
  await says(page, 'Your name:');
  await answer(page, 'go');
  await page.waitForFunction(() => document.querySelector('#output').textContent.split('again').length > 4);
  assert.match(await page.textContent('.program-waiting'), /is running/);
  assert.equal(await page.textContent('#status'), 'The program is running.', 'a screen reader is not told that it still waits');
  await page.tap('#stop');
  await says(page, 'The program ended: stop');
  assert.deepEqual(await page.evaluate(() => [fakeRuntime.counts.start, fakeRuntime.counts.stop]), [1, 0], 'Linux ran all the time');
});

test('Linux stops while the program waits: the page says so at once and takes the field away', {skip}, async t => {
  const page = await open(t);
  await build(page);
  const frame = () => page.frames().find(item => item.url().endsWith('/frame.html'));
  for (const stop of [() => page.evaluate(() => typingTestCodeRunner.release()), () => frame().evaluate(() => loseFile())]) {
    await says(page, 'Number from 1 to 10:');
    await page.locator('#output').evaluate(() => document.activeElement.blur());
    assert.equal(await described(page), 'The program says: Number from 1 to 10:', 'for a learner who comes back to the field');
    await page.locator(field).focus();
    await stop();
    await says(page, 'Linux stopped. Build again to run this program.');
    assert.equal(await page.isVisible('.program-input'), false);
    assert.equal(await page.isVisible('#stop'), false);
    assert.equal(await page.evaluate(() => document.activeElement.id), 'build');
    await page.tap('#build');
  }
  await says(page, 'Number from 1 to 10:');
  assert.equal(await page.evaluate(() => fakeRuntime.counts.start), 3);
  // Linux stops while the program runs on: the reply says it, once.
  await answer(page, '1');
  await says(page, 'Your name:');
  await answer(page, 'go');
  await page.waitForFunction(() => /is running/.test(document.querySelector('.program-waiting').textContent));
  // Its last output is still on its way, and must not reach the page.
  await page.evaluate(() => localStorage.setItem('fake-hold', 'more'));
  await frame().waitForFunction(() => holding() === 1);
  const before = await shown(page);
  await page.evaluate(() => typingTestCodeRunner.release());
  await frame().evaluate(() => letGo());
  await page.waitForTimeout(200);
  assert.match(await page.textContent('#status'), /^Memory released/);
  assert.equal(await shown(page), before);
  assert.equal(await page.isVisible('.program-input'), false);
  assert.equal(await page.isVisible('#stop'), false);
});

test('a click on Enter gives the focus back to the field', {skip}, async t => {
  const page = await open(t, {width: 1024});
  await build(page);
  await says(page, 'Number from 1 to 10:');
  await page.fill(field, '5');
  await page.click('.program-enter');
  await says(page, 'Your name:');
  assert.equal(await page.evaluate(selector => document.activeElement === document.querySelector(selector), field), true);
});

test('a phone keeps the number keyboard until the learner chooses letters', {skip}, async t => {
  const page = await open(t);
  await build(page);
  await says(page, 'Number from 1 to 10:');
  const keys = page.getByRole('switch', {name: 'Letters keyboard'});
  assert.equal(await keys.getAttribute('aria-checked'), 'false');
  await page.tap(field);
  await keys.tap();
  assert.equal(await page.getAttribute(field, 'inputmode'), 'text');
  assert.equal(await page.evaluate(selector => document.activeElement === document.querySelector(selector), field), true);
  await answer(page, 'x');
  await page.waitForFunction(() => /Not from 1 to 10/.test(document.querySelector('#output').textContent));
  assert.equal(await page.getAttribute(field, 'inputmode'), 'text', 'the choice stays');
});

test('an older runtime says plainly that it cannot take typed input, and Linux stays', {skip}, async t => {
  const page = await open(t, {mode: 'rc2'});
  await build(page);
  await says(page, 'cannot do that');
  const words = await page.textContent('#status');
  assert.match(words, /^This program asks you to type/);
  assert.doesNotMatch(words, /reload|undefined|console|command/i);
  assert.equal(await page.isVisible('.program-input'), false);
  assert.equal(await page.isVisible('#stop'), false);
  await page.tap('#plain');
  await says(page, 'ran: ./program');
  assert.deepEqual(await page.evaluate(() => [fakeRuntime.counts.start, fakeRuntime.counts.stop]), [1, 0]);
});

for (const [width, height] of [[390, 380], [320, 330]]) {
  test(`${width} by ${height} px: the output is as tall as its text, so the question is in view`, {skip}, async t => {
    const page = await open(t, {width, height});
    await build(page);
    await says(page, 'Number from 1 to 10:');
    await page.locator(field).focus();
    const look = () => page.evaluate(() => {
      const output = document.querySelector('#output'), range = document.createRange();
      range.selectNodeContents(output);
      const lines = [...range.getClientRects()], row = document.querySelector('.program-row').getBoundingClientRect();
      return {last: lines.at(-1).toJSON(), row: row.toJSON(), empty: output.getBoundingClientRect().bottom - lines.at(-1).bottom, height: innerHeight};
    });
    for (const line of [null, '99', '99']) {
      if (line) await answer(page, line);
      await page.waitForFunction(() => document.querySelector('.program-input').classList.contains('is-waiting'));
      const seen = await look();
      assert.ok(seen.empty < 24, 'no empty lines under the question: ' + JSON.stringify(seen));
      assert.ok(seen.last.top >= 0 && seen.last.bottom <= seen.row.top && seen.row.bottom <= seen.height, JSON.stringify(seen));
    }
    // With the keyboard closed there is room again.
    await page.setViewportSize({width, height: 780});
    await page.waitForFunction(() => !document.querySelector('#output').classList.contains('program-tight'));
  });
}

for (const [width, height] of [[320, 330], [390, 420], [820, 600]]) {
  test(`${width} px, with the height that a keyboard leaves: the field, Enter and the last line are in view`, {skip}, async t => {
    const page = await open(t, {width, height});
    await build(page);
    await says(page, 'Number from 1 to 10:');
    const early = await page.locator('#output').evaluate(node => node.getBoundingClientRect().height);
    await page.locator(field).focus();
    for (let turn = 0; turn < 8; turn++) {
      await answer(page, '99');
      await page.waitForFunction(count => document.querySelector('#output').textContent.split('Number from').length === count, turn + 3);
    }
    const seen = await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect();
      const output = document.querySelector('#output'), range = document.createRange();
      range.selectNodeContents(output);
      return {last: [...range.getClientRects()].at(-1).toJSON(), output: box('#output').toJSON(), row: box('.program-row').toJSON(),
        five: 5 * parseFloat(getComputedStyle(output).lineHeight), end: output.scrollHeight - output.clientHeight - output.scrollTop,
        sizes: [...document.querySelectorAll('.program-input button:not([hidden]), .program-input input, #stop')].map(node => {
          const {width, height} = node.getBoundingClientRect(); return [width, height]; }),
        words: ['.program-waiting', '#status'].map(selector => parseFloat(getComputedStyle(document.querySelector(selector)).fontSize)),
        sideways: document.documentElement.scrollWidth > innerWidth, height: innerHeight};
    });
    assert.equal(seen.sideways, false);
    if (height > 330) assert.ok(early >= seen.five, 'room for five lines from the start, so the field does not move down');
    assert.ok(seen.end < 1, 'the output shows its last line');
    assert.ok(seen.last.top >= 0 && seen.last.bottom <= seen.row.top, JSON.stringify(seen));
    assert.ok(seen.row.bottom <= seen.height, 'the field and Enter are above the keyboard: ' + JSON.stringify(seen));
    for (const [w, h] of seen.sizes) assert.ok(w >= 44 && h >= 44, `${w} by ${h}`);
    assert.ok(seen.words[0] > seen.words[1], 'the waiting sentence is larger than ordinary text');
  });
}
