const { chromium } = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/usr/bin/google-chrome' });
  const page = await browser.newPage({serviceWorkers:'block', viewport:{width:375,height:800}});
  const errors = [];
  let parts = 0;
  page.on('pageerror', e => errors.push(e.message));
  page.on('response', r => {
    if (r.status() >= 400) errors.push(r.url());
    if (/\/\d+\.bin$/.test(r.url())) parts++;
  });
  try {
    await page.goto(process.argv[2]);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const button = await page.locator('#send').boundingBox();
    const input = await page.locator('#cmd').boundingBox();
    assert.ok(button.height < input.height + 5, 'Run label should fit on one line');
    assert.equal(parts, 0);
    async function run(selector) {
      await page.click(selector);
      await page.waitForFunction(() => !document.querySelector('#send').disabled ||
        !document.querySelector('#start').disabled, null, {timeout:600000});
      console.log(new Date().toISOString(), selector, await page.innerText('#status'), parts);
      assert.ok(await page.isEnabled('#send'));
    }
    await run('#start');
    assert.ok(parts > 0);
    await page.fill('#cmd', 'cat hello.c');
    await run('#send');
    assert.match(await page.innerText('#log'), /puts\("Hello"\)/);
    const compile = '[data-command^="gcc"]', execute = '[data-command="./hello"]';
    await run(compile);
    await run(execute);
    assert.match(await page.innerText('#log'), /Hello\n\[exit 0\]\s*$/);
    await page.fill('#source', (await page.inputValue('#source')).replace('Hello','Linux'));
    await run('#check');
    assert.match(await page.innerText('#feedback'), /Save your current/);
    await run('#write');
    await run(execute);
    assert.match(await page.innerText('#log'), /Hello\n\[exit 0\]\s*$/);
    await run(compile);
    await run('#check');
    assert.match(await page.innerText('#feedback'), /Correct/);
    await page.click('#restore');
    assert.equal(await page.innerText('#feedback'), '');
    await page.click('#undo');
    const now = await page.evaluate(() => Date.now());
    await page.clock.setFixedTime(new Date(now + 29.5 * 60000));
    await page.waitForSelector('#keep');
    await page.click('#keep');
    assert.ok(await page.isHidden('#warning'));
    await page.clock.setFixedTime(new Date(now + 61 * 60000));
    await page.waitForFunction(() => !document.querySelector('#start').disabled);
    assert.match(await page.innerText('#status'), /after inactivity/);
    await page.click('#start');
    await page.click('#stop');
    assert.match(await page.innerText('#status'), /Guest files reset/);
    await page.reload();
    assert.match(await page.inputValue('#source'), /Linux/);
    assert.ok(await page.isEnabled('#start'));
    assert.deepEqual(errors, []);
    console.log('Browser Linux lesson passed');
  } finally {
    console.log((await page.innerText('#log')).slice(-800), errors);
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
