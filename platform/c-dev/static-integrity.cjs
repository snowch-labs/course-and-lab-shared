// Chromium regression using an ordinary HTTP server and a damaged disk part.
const {chromium} = require('playwright');
const {createServer} = require('node:http');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {once} = require('node:events');
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');

async function test() {
  const original = Buffer.from('abcdef');
  const sha = createHash('sha256').update(original).digest('hex');
  const damaged = Buffer.from(original);
  damaged[0] ^= 1;
  const files = new Map([
    ['/lab/', ['text/html', '<link rel="icon" href="data:,">']],
    ['/lab/runtime.mjs', ['text/javascript', readFileSync(join(__dirname, 'runtime.mjs'))]],
    ['/lab/base/0.bin', ['application/octet-stream', damaged]],
    ['/lab/manifest.json', ['application/json', '{}']],
  ]);
  const server = createServer((req, res) => {
    const item = files.get(req.url);
    if (!item) return res.writeHead(404).end();
    res.writeHead(200, {'Content-Type': item[0]}).end(item[1]);
  });
  const browser = await chromium.launch(process.env.CHROMIUM ?
    {executablePath: process.env.CHROMIUM} : {channel: 'chromium'});
  try {
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    const page = await browser.newPage({serviceWorkers: 'block'});
    await page.goto('http://127.0.0.1:' + server.address().port + '/lab/');
    const messages = await page.evaluate(async pin => {
      const {disk, boot} = await import('./runtime.mjs');
      const manifest = await boot('./manifest.json', pin, () => {}).then(
        () => 'accepted', err => err.message);
      const block = await new Promise((resolve, reject) => {
        const drive = disk(location.href, 'base', {size: 6, parts: [pin]}, 6,
          error => resolve(error.message));
        drive.get(0, 1, () => reject(Error('Damaged bytes reached the guest')));
      });
      return [manifest, block];
    }, sha);
    for (const message of messages) assert.match(message, /^SHA-256 mismatch/);
    console.log('Chromium rejected a changed manifest and damaged disk part');
  } finally {
    server.close();
    await browser.close();
  }
}
test().catch(e => { console.error(e); process.exitCode = 1; });
