// Real loopback HTTP only. No browser request interception.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');

async function check(root) {
  const server = http.createServer((req, res) => {
    const file = req.url === '/openbsd/' ? '/openbsd/index.html' : req.url;
    if (!/^\/openbsd\/(?:cd\/\d+\.bin|[a-z0-9-]+\.(?:mjs|bin|json|wasm|html))$/.test(file))
      return res.writeHead(404).end();
    const type = file.endsWith('.html') ? 'text/html' :
      file.endsWith('.mjs') ? 'text/javascript' : 'application/octet-stream';
    fs.readFile(path.join(root, file), (error, bytes) => {
      if (error) return res.writeHead(404).end();
      res.writeHead(200, {'Content-Type': type, 'Cache-Control': 'no-store'}).end(bytes);
    });
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch({executablePath: process.env.CHROMIUM});
    const page = await browser.newPage({serviceWorkers: 'block'});
    let parts = 0;
    const origin = 'http://127.0.0.1:' + server.address().port;
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    page.on('request', req => {
      if (req.url().startsWith('blob:')) return;
      if (!req.url().startsWith(origin + '/')) errors.push('Non-local request');
      if (req.url().includes('/cd/')) parts++;
    });
    page.on('console', msg => { if (msg.type() === 'error') console.error(msg.text().slice(0, 180)); });
    async function start() {
      await page.locator('#start').click();
      await page.waitForFunction(() => !document.querySelector('#cmd').disabled ||
        document.querySelector('#status').textContent.startsWith('Stopped.'), null, {timeout: 90000});
      assert.equal(await page.locator('#status').textContent(), 'Ready in /tmp');
    }
    async function command(line, answer) {
      await page.locator('#cmd').fill(line);
      await page.locator('#cmd').press('Enter');
      await page.waitForFunction(expected =>
        document.querySelector('#transcript').textContent.includes('\n' + expected + '\n'),
        answer, {timeout: 160000});
      console.log('Verified', answer, parts, 'CD requests');
    }
    await page.goto(origin + '/openbsd/');
    assert.equal(parts, 0);
    await start();
    await command('uname -sr', 'OpenBSD 8.0');
    assert.ok(parts > 0 && parts < 876);
    await command('cc hello.c -o hello && ./hello', 'Hello, C!');
    await page.locator('#reset').click();
    await page.locator('#start:enabled').waitFor();
    await start();
    await command("test ! -e hello && echo fre''sh", 'fresh');
    assert.deepEqual(errors, []);
  } finally {
    if (browser) await browser.close();
    server.close();
  }
}
check(process.argv[2]).catch(error => { console.error(error); process.exitCode = 1; });
