// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');
const assert = require('node:assert/strict');

async function test() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    const url = process.argv[2];
    await page.goto(url);
    await page.keyboard.press('Tab');
    assert.equal(await page.locator(':focus').innerText(),
      'Licences, build instructions and corresponding source');
    const links = await page.locator('a').evaluateAll(nodes =>
      nodes.map(a => [a.href,a.hasAttribute('download'),a.parentElement.innerText]));
    assert.equal(links.filter(x=>x[1]).length,3);
    const contact = 'mailto:chsnow123@gmail.com';
    assert(links.some(([href]) => href === contact));
    for (const name of ['SHA256SUMS','output.sha256']) {
      assert(links.some(([href]) => href === new URL('../'+name,url).href));
    }
    for (const [href,download,label] of links) {
      if (href === contact) continue;
      assert.equal(new URL(href).origin,new URL(url).origin);
      const response = await page.request.head(href,{maxRedirects:0});
      assert.equal(response.status(),200);
      if (download) assert(label.includes(response.headers()['content-length']+' bytes'));
    }
    console.log('Keyboard access and source assets passed before guest launch');
  } finally {
    await browser.close();
  }
}
test().catch(error=>{console.error(error);process.exitCode=1;});
