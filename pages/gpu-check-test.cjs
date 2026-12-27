// Runs the test page for the simulated GPU, linux/gpu-check.html, with the real published runtime in a
// phone-sized Chrome. It says nothing about a real phone: that is what the page itself is for.
//   node pages/gpu-check-test.cjs SITE_DIR RUNTIME_DIR   see linux-test.cjs
const assert = require('node:assert/strict');
const path = require('node:path');
const {SITE, serve, launch} = require('./serve.cjs');

const version = require('../runtime.json').runtimes[0].tag.replace('runtime-linux-', '');
const address = SITE + 'linux/gpu-check.html';

(async () => {
  const server = await serve({'course-and-lab-shared': process.argv[2], 'runtime-linux': path.join(process.argv[3], 'runtime-linux')});
  // One visitor finds the add-on switched off. Its browser name says so.
  server.faults.set('/runtime-linux/status.json', (request, response) => {
    response.writeHead(200, {'content-type': 'application/json'});
    const off = request.headers['user-agent'] === 'off' ? {off: ['gpu']} : {};
    response.end(JSON.stringify({versions: {[version]: {state: 'hosted', ...off}}}));
  });
  const browser = await launch(server.port);
  const visitor = options => browser.newContext({...options, viewport: {width: 390, height: 780}, isMobile: true, hasTouch: true, ignoreHTTPSErrors: true});
  const over = page => page.waitForFunction(() => ['ready', 'error'].includes(document.querySelector('#status').dataset.state), null, {timeout: 400000});
  const start = async page => {
    await page.goto(address);
    await page.locator('#start:enabled').tap();
  };
  const works = async () => {
    const context = await visitor(), page = await context.newPage(), problems = [], requests = [];
    context.on('request', r => { if (r.url().startsWith('http') && !r.url().endsWith('/favicon.ico')) requests.push(r.url()); });
    page.on('pageerror', e => problems.push(e.message));
    page.on('console', m => { if (/Content Security Policy/i.test(m.text())) problems.push(m.text()); });
    await page.goto(address);
    await page.locator('#start:enabled').waitFor();
    assert(!requests.some(url => url.includes('/runtime-linux/')), 'No runtime file before the button');
    for (const words of ['Use trusted code only', 'Keep secrets out of the guest', 'independent of NVIDIA'])
      assert(await page.getByText(words).first().isVisible(), words);
    for (const colorScheme of ['light', 'dark']) for (const width of [320, 820]) {
      await page.emulateMedia({colorScheme});
      await page.setViewportSize({width, height: 780});
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'wide at ' + width);
      const box = await page.locator('#start').boundingBox();
      assert(box.height >= 44 && box.x + box.width <= width);
    }
    await page.setViewportSize({width: 390, height: 780});
    await page.locator('.launch [data-source-link]').tap();
    assert(await page.locator('.runtime-sources').isVisible(), 'The link opens the source block');
    assert.equal(await page.locator('.source-files').getByText('runtime-gpu-source.tar.gz', {exact: true}).count(), 1);

    // Every step works, and the page keeps no note afterwards.
    await page.locator('#start').tap();
    await over(page);
    const report = await page.inputValue('#report');
    assert.match(report, /^Everything works on this device\.\n1\. Start Linux: [\d.]+ s, fast start\n/, report);
    assert.equal(await page.locator('#steps li[data-state=ready]').count(), 9);
    assert.match(report, /\nMemory of the virtual computer: \d+ MB\nWhole test: /);
    assert.equal(await page.evaluate(() => localStorage.getItem('gpu-check:step')), null);
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    await page.locator('#copy').tap();
    await page.getByText('Copied.').waitFor();
    assert.equal(await page.evaluate(() => navigator.clipboard.readText()), report);
    assert(requests.every(url => url.startsWith('https://snowch-labs.github.io/')), 'Nothing goes to another site');
    assert.deepEqual(problems, []);
    console.log(report);
    await context.close();
  };
  // A tab that the browser ends says at which step, when it opens again.
  const ends = async () => {
    const context = await visitor(), ended = await context.newPage();
    await start(ended);
    await ended.locator('#steps li:nth-child(2)').waitFor({timeout: 200000});
    const cdp = await context.newCDPSession(ended);
    const crashed = ended.waitForEvent('crash');
    cdp.send('Page.crash').catch(() => {});
    await crashed;
    const back = await context.newPage();
    await back.goto(address);
    await over(back);
    assert.match(await back.innerText('#status'), /^Last time the page ended by itself during step [2-9]\. .* too little memory/);
    // A reader who leaves is not told that.
    await back.locator('#start').tap();
    await back.locator('#steps li').first().waitFor();
    await back.goto(address);
    await back.getByText('Ready.').waitFor();
    await context.close();
  };
  // A step that fails says why, in plain words, and the test ends there.
  const fails = async () => {
    const other = await visitor({userAgent: 'off'}), failing = await other.newPage();
    await start(failing);
    await over(failing);
    assert.equal(await failing.innerText('#status'), 'The test stopped at step 2. Add the simulated GPU.');
    assert.match(await failing.inputValue('#report'), /\n2\. Add the simulated GPU: failed after [\d.]+ s\. The simulated GPU is switched off on this site for now\.\n/);
    assert.equal(await failing.locator('#start').innerText(), 'Test again');
    console.log(await failing.innerText('#steps'));
    await other.close();
  };
  try {
    // Together, for time. A failure of one still lets the others say how they went.
    const all = await Promise.allSettled([works(), ends(), fails()]);
    const failed = all.filter(result => result.status === 'rejected');
    for (const {reason} of failed) console.error(reason);
    if (failed.length) throw Error(failed.length + ' of 3 visitors failed');
    console.log('The simulated GPU test page works in a phone-sized Chrome');
  } finally {
    await browser.close();
    server.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
