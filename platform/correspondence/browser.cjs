// Browser checks use a local staged site only. Do not follow unpublished links.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const lock = require('./review-lock.json');
const site = 'http://127.0.0.1:8432/';

async function main() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium'});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    const requests = [];
    page.on('request',r=>requests.push(r.url()));
    await page.goto(site);
    const controls = page.getByRole('button');
    assert.equal(await controls.count(),2);
    for (const [index,key] of ['base','complete'].entries()) {
      await controls.nth(index).focus();
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').innerText(),'Licences, build instructions and corresponding source');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').getAttribute('href'),lock.assets[key].url);
    }
    await page.getByRole('link',{name:'Licences, build instructions and corresponding source'}).first().focus();
    await page.keyboard.press('Enter');
    await page.waitForURL(site+'licences.html');
    const body = await page.locator('body').innerText();
    for (const entry of Object.values(lock.assets)) {
      assert(body.includes(entry.sha256));
      assert.equal(await page.locator('a[href="'+entry.url+'"]').count(),1);
    }
    for (const text of ['Bill Paul','NetBSD','Carnegie Mellon','sha256sum']) assert(body.includes(text));
    for (const [name,digest] of Object.entries(require('./rust-terms.json'))) {
      assert.equal(await page.locator('a[href="'+name+'"]').count(),1);
      const response = await page.request.get(site+name,{maxRedirects:0});
      assert.equal(response.status(),200);
      assert.equal(require('node:crypto').createHash('sha256').update(await response.body()).digest('hex'),digest);
    }
    const notices = page.locator('a[href$="-NOTICE.txt"]');
    assert.equal(await notices.count(),2);
    const pins = Object.values(require('./upstream-notices.json')).flatMap(Object.values);
    for (const href of await notices.evaluateAll(links=>links.map(a=>a.href))) {
      assert(href.startsWith(site+'licences/incorporated/'));
      const response = await page.request.get(href,{maxRedirects:0});
      assert.equal(response.status(),200);
      const hash = require('node:crypto').createHash('sha256').update(await response.body()).digest('hex');
      assert(pins.includes(hash));
      pins.splice(pins.indexOf(hash),1);
    }
    assert.equal(pins.length,0);
    assert(requests.every(url=>url.startsWith(site)));
    assert(!requests.some(url=>url.endsWith('.bin') || url.endsWith('.wasm')));
    console.log('Keyboard, pre-boot access and proposed link metadata passed');
  } finally { await browser.close(); }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
