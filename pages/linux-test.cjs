const {chromium} = require('../templates/minimal-lab/tests/node_modules/playwright');
const assert = require('node:assert/strict');
const base = process.argv[2];

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/usr/bin/google-chrome'});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    const problems = [], requests = [];
    page.on('request', r => { if (r.url().startsWith('http')) requests.push(r.url()); });
    page.on('pageerror', e => problems.push(e.message));
    page.on('console', m => { if (m.type() === 'error') console.log(m.text().slice(0,150)); });
    page.on('response', r => { if (r.status() >= 400) problems.push(r.url()); });
    await page.goto(base);
    await page.locator('.linux-link').click();
    assert.equal(page.url(), base+'linux/');
    for(const width of [320, 1280]) {
      await page.setViewportSize({width,height:850});
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    assert(!requests.some(url => url.includes('/linux/site/')));
    await page.locator('#start').focus();
    await page.keyboard.press('Tab');
    assert.equal(await page.evaluate(() => document.activeElement.href),base+'linux/site/index.html');
    await page.keyboard.press('Tab');
    assert.equal(await page.evaluate(() => document.activeElement.href),base+'linux/complete-corresponding-source.tar.gz');
    const [download] = await Promise.all([page.waitForEvent('download',{timeout:60000}),page.keyboard.press('Enter')]);
    const file = await download.path();
    const hash = require('node:crypto').createHash('sha256');
    await require('node:stream/promises').pipeline(require('node:fs').createReadStream(file),
      require('node:zlib').createGunzip(), hash);
    assert.equal(hash.digest('hex'),'9979ae93bf509671d94be769a554af8a1d70cc9c28f0adfc15f3e3780a6a7e08');
    await download.delete();
    console.log('Verified keyboard download and source digest before launch');
    const wait = async () => {
      await page.waitForFunction(() => document.querySelector('#status').dataset.state !== 'busy',null,{timeout:150000});
      const text = await page.innerText('#log');
      console.log(text.slice(-180));
      assert(await page.isEnabled('#compile'),text);
      return text;
    };
    await page.locator('.architecture summary').click();
    assert.match(await page.innerText('.architecture'), /v86\.wasm/);
    await page.locator('.architecture summary').click();
    await page.click('#start');
    assert.match(await wait(),/6\.1\.195-lab-rc4/);
    assert(requests.includes(base+'linux/site/v86.wasm'));
    assert.match(await page.innerText('#versions'), /Linux 6\.1\.195-lab-rc4 x86_64 .*Bash 5\.\d.*GCC 12\./);
    await page.fill('#command','uname -m && gcc -dumpmachine');
    await page.press('#command','Enter');
    assert.match(await wait(),/x86_64\nx86_64-linux-gnu/);
    await page.click('#compile');
    assert.match(await wait(),/Hello from Linux!/);
    await page.fill('#command', "printf '%s\\n' \"$BASH_VERSION\" && ./hello");
    await page.press('#command','Enter');
    assert.match(await wait(),/5\.\d.*\nHello from Linux!/);
    await page.fill('#code','int main(void) { missing; }');
    await page.click('#compile');
    assert.match(await wait(),/error:.*missing/);
    await page.fill('#code','#include <stdio.h>\nint main(void) { puts("Second run"); }');
    await page.click('#compile');
    assert.match(await wait(),/Second run/);
    await page.click('#stop');
    assert(await page.isEnabled('#start'));
    assert(await page.isHidden('#versions'));
    assert(requests.every(url=>url.startsWith(base)));
    assert.deepEqual(problems,[]);
    // Negative cases are local only. Exercise real HTTP without interception first.
    if (new URL(base).hostname !== '127.0.0.1') return;
    await page.route('**/complete-corresponding-source.tar.gz', route => route.fulfill({status:404}));
    const before = requests.length;
    await page.click('#start');
    await page.waitForSelector('#start:enabled');
    assert.match(await page.innerText('#log'), /Source download unavailable/);
    assert(!requests.slice(before).some(url => url.includes('/site/')));
    await page.unroute('**/complete-corresponding-source.tar.gz');
    await page.route('**/linux.bin', async route => {
      const response = await route.fetch();
      const body = await response.body();
      body[0] ^= 1;
      await route.fulfill({response, body});
    });
    await page.click('#start');
    await page.waitForSelector('#start:enabled');
    assert.match(await page.innerText('#log'), /SHA-256 mismatch/);
    await page.unroute('**/linux.bin');
    await page.click('#start');
    await page.click('#stop');
    assert(await page.isEnabled('#start'));
    console.log('Source outage, kernel corruption and startup cancellation passed');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e); process.exitCode=1;});
