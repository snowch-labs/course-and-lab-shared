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
    assert.equal(new Set(guides).size, 9);
    assert.ok(guides.includes(base + 'site-licensing.html'));
    const policy = base + 'licence-compliance-and-remediation.html';
    assert.ok(guides.includes(policy));
    const links = new Set();
    const ids = new Map();
    for (const url of [base, ...guides, base + 'lab/']) {
      await page.goto(url);
      assert.equal(await page.locator('h1').count(), 1);
      assert.doesNotMatch(await page.locator('main').innerText(), /1\.41 GB|Set up the Browser Linux terminal|rc\.2 prerelease/);
      if (url === policy) assert.equal(await page.locator('a[href^="mailto:"]').getAttribute('href'), 'mailto:chsnow123@gmail.com');
      ids.set(url, await page.locator('[id]').evaluateAll(nodes => nodes.map(n => n.id)));
      for (const href of await page.locator('a[href]').evaluateAll(nodes => nodes.map(a => a.href))) {
        assert.doesNotMatch(href, /\/releases\/(download|tag)\/|\/templates\/browser-linux/);
        if (url === policy && ['mailto:chsnow123@gmail.com', 'https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html#section4',
          'https://www.gnu.org/licenses/gpl-3.0.en.html#section8', 'https://docs.kernel.org/process/kernel-enforcement-statement.html'].includes(href)) continue;
        if (url === base + 'lab/' && href === 'https://snowch-labs.github.io/course-and-lab-shared/') continue;
        if (href.startsWith(base)) links.add(href);
        else assert.match(href, /^https:\/\/github\.com\/snowch-labs\/course-and-lab-shared(?:\/|$)|^http:\/\/127\.0\.0\.1:8000\/$/);
      }
      for (const width of [320, 1280]) {
        await page.setViewportSize({ width, height: 800 });
        if (await page.locator('table').count()) {
          assert.equal(await page.locator('.records').first().isVisible(), width === 320);
          assert.equal(await page.locator('table').first().isVisible(), width === 1280);
        }
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), url + ' overflow');
      }
    }
    for (const name of ['index', 'terms', 'rust']) {
      await page.goto(base+'linux/site/'+name+'.html');
      await page.setViewportSize({width:320,height:740});
      await page.evaluate(() => document.querySelectorAll('details').forEach(d => d.open = true));
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name);
      for (const href of await page.locator('a[href]').evaluateAll(nodes => nodes.map(a => a.href)))
        if (href.startsWith(base) && !href.includes('#')) links.add(href);
    }
    for (const link of links) {
      const [url, id] = link.split('#');
      if (!ids.has(url)) assert.ok((await page.request.head(url)).ok(), link);
      if (id) assert.ok(ids.get(url)?.includes(id), link);
    }
    await page.goto(base);
    await page.locator('.button').click();
    assert.equal(page.url(), base + 'lab/');
    assert.deepEqual(errors, []);
    console.log('Pages navigation, links and viewport checks passed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
