const { chromium } = require('../templates/minimal-lab/tests/node_modules/playwright');
const assert = require('node:assert/strict');
const base = process.argv[2];

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || '/usr/bin/google-chrome' });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('response', r => { if (!r.ok() && r.status() !== 304) errors.push(r.url()); });
    page.on('request', r => { if (!r.url().startsWith(base)) errors.push(r.url()); });
    await page.goto(base);
    const guides = await page.locator('#guides a').evaluateAll(links => links.map(a => a.href));
    assert.equal(guides.length, 7);
    const runtime = 'https://snowch-labs.github.io/v64-0.1.0-rc.2/';
    const external = [runtime, runtime + 'terminal/'];
    for (const url of external) assert.equal(await page.locator('a[href="' + url + '"]').count(), 1);
    const links = new Set();
    const ids = new Map();
    for (const url of [base, ...guides, base + 'lab/']) {
      await page.goto(url);
      assert.equal(await page.locator('h1').count(), 1);
      ids.set(url, await page.locator('[id]').evaluateAll(nodes => nodes.map(n => n.id)));
      for (const href of await page.locator('a[href]').evaluateAll(nodes => nodes.map(a => a.href))) {
        if (href.startsWith(base)) links.add(href);
        else if (!external.includes(href)) assert.match(href, /^https:\/\/github\.com\/snowch-labs\/course-and-lab-shared(?:\/|$)|^http:\/\/127\.0\.0\.1:8000\/$/);
      }
      for (const width of [320, 1280]) {
        await page.setViewportSize({ width, height: 800 });
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), url + ' overflow');
      }
    }
    for (const link of links) {
      const [url, id] = link.split('#');
      if (!ids.has(url)) assert.ok((await page.request.get(url)).ok(), link);
      if (id) assert.ok(ids.get(url)?.includes(id), link);
    }
    await page.goto(base);
    await page.locator('.button[href="./lab/"]').click();
    assert.equal(page.url(), base + 'lab/');
    assert.deepEqual(errors, []);
    console.log('Pages navigation, links and viewport checks passed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
