const assert = require('node:assert/strict');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/usr/bin/google-chrome' });
  try {
    const page = await browser.newPage({ viewport: { width: 320, height: 700 } });
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const requests = [];
    page.on('request', request => requests.push(request.url()));
    await page.addInitScript(() => Object.defineProperty(window, 'WebAssembly', { value: undefined }));
    await page.goto(process.argv[2]);
    const text = page.getByLabel('Text to encode');
    const prediction = page.getByLabel('Your prediction in bytes');
    const result = page.getByRole('status');
    await prediction.fill('1');
    await prediction.press('Enter');
    assert.match(await result.innerText(), /Correct.*1 byte \(41\)/);
    assert.equal(await page.locator('#bytes div').innerText(), '41\n01000001');
    await page.click('[data-text="é"]');
    assert.equal(await text.inputValue(), 'é');
    assert(await page.isHidden('#breakdown'));
    assert(await prediction.evaluate(el=>document.activeElement===el));
    assert.equal(await result.innerText(), '');
    await prediction.press('Enter');
    assert.match(await result.innerText(), /try again.*2 bytes \(C3 A9\)/);
    assert.deepEqual(await page.locator('#bytes strong').allTextContents(), ['C3', 'A9']);
    assert.match(await page.innerText('#roundtrip'), /→ é$/);
    await prediction.fill('2');
    assert.equal(await result.innerText(), '');
    await page.getByRole('button', { name: 'Check prediction' }).click();
    assert.match(await result.innerText(), /^Correct/);
    await page.reload();
    assert.equal(await text.inputValue(), 'é');
    assert.equal(await prediction.inputValue(), '2');
    await page.click('#reset');
    assert.equal(await text.inputValue(), 'A');
    await page.click('#undo');
    assert.equal(await text.inputValue(), 'é');
    await page.click('#theme');
    assert.equal(await page.getAttribute('#theme', 'aria-pressed'), 'true');
    for (const [value, count] of [['e\u0301', 3], ['A🙂', 5], ['🙂', 4], ['x'.repeat(64), 64]]) {
      await text.fill(value);
      await prediction.fill(String(count));
      await prediction.press('Enter');
      assert.match(await result.innerText(), /^Correct/);
      assert.equal(await page.locator('#bytes div').count(), count);
      assert.equal(await page.innerText('#roundtrip'), 'Decoded back to text → ' + value);
    }
    await page.click('[data-text="A🙂"]');
    assert(await page.isVisible('#challenge'));
    await prediction.fill('4');
    await prediction.press('Enter');
    assert.match(await result.innerText(), /1 byte over.*5 bytes/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.addInitScript(() => Object.defineProperty(window, 'localStorage', {
      get() { throw new Error('disabled'); }
    }));
    await page.reload();
    assert.match(await page.innerText('#save'), /Storage unavailable/);
    await prediction.fill('1');
    await prediction.press('Enter');
    assert.match(await result.innerText(), /^Correct/);
    assert(!requests.some(url => /\.wasm(?:$|[?#])|\/linux\//.test(url)));
    assert.deepEqual(errors, []);
    console.log('Browser exercise passed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
