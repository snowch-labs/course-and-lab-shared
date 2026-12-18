// Private Chromium runner. Record aggregate measurements only. No guest files exported.
const {chromium} = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const [kind, url, ram] = process.argv.slice(2);
const live = kind === 'jslinux';
const commands = [
  ['head', "echo '#include <stdio.h>' > lab.c"],
  ['body', "echo 'int main(void){puts(\"Hello, C!\");}' >> lab.c"],
  ['first', 'cc lab.c -o a1 && ./a1'],
  ['again', 'cc lab.c -o a2 && ./a2'],
  ['broken', "echo 'int main( {' > err.c"],
  ['diagnostic', 'cc -fsyntax-only err.c'],
  ['version', 'cc --version'],
];

async function main() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  const result = {kind, ram: Number(ram), browser: browser.version(), peakKiB: 0};
  let timer;
  try {
    const control = await browser.newBrowserCDPSession();
    const page = await browser.newPage({serviceWorkers: 'block'});
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Network.enable');
    let bytes = 0, requests = 0, measuring = false;
    cdp.on('Network.loadingFinished', event => {
      bytes += event.encodedDataLength;
      requests++;
    });
    async function sample() {
      if (measuring) return;
      measuring = true;
      try {
        const {processInfo} = await control.send('SystemInfo.getProcessInfo');
        let rss = 0;
        for (const {type, id} of processInfo) {
          if (type !== 'renderer') continue;
          try {
            const text = fs.readFileSync('/proc/' + id + '/status', 'utf8');
            rss += Number(text.match(/VmRSS:\s+(\d+)/)?.[1] || 0);
          } catch { /* renderer exited */ }
        }
        result.peakKiB = Math.max(result.peakKiB, rss);
      } catch { /* browser closed */ } finally { measuring = false; }
    }
    timer = setInterval(sample, 300);
    page.on('dialog', d => d.dismiss().catch(() => {}));
    page.on('pageerror', e => console.error(e.message));
    if (!live) assert.match(url, /^http:\/\/127\.0\.0\.1:\d+\/$/);
    await page.goto(live ? 'https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=' + ram : url,
                    {waitUntil: 'domcontentloaded', timeout: 60000});
    const milestone = ms => ({ms: Math.round(ms), bytes, requests});
    let ready;
    if (live) {
      await page.waitForFunction(() => document.querySelector('#term_container')
        .innerText.trimEnd().endsWith('localhost:~#'), null, {timeout: 150000});
      ready = await page.evaluate(() => performance.now());
    } else {
      page.on("console", msg => { if (msg.type() === "debug") console.error(msg.text()); });
      ready = await page.evaluate(async kind => {
        const {bootProfile} = await import('./profiles.mjs');
        let serial = "", fatal;
        const vm = await bootProfile('c-dev','./',e => {fatal = e;});
        const prompt = kind === 'debian' ? '# ' : 'LAB> ';
        const tick = setInterval(() => console.debug(serial.slice(-160)), 5000);
        vm.add_listener('serial0-output-byte', n => {
          serial = (serial + String.fromCharCode(n)).slice(-2500);
          // BusyBox ash can request the terminal cursor position after its prompt.
          if (serial.endsWith('\x1b[6n')) serial = serial.slice(0, -4);
        });
        async function wait(test) {
          const stop = performance.now() + 150000;
          while (!test()) {
            if (fatal || performance.now() > stop) throw Error(String(fatal) + ' ' + serial.slice(-500));
            await new Promise(f => setTimeout(f, 5));
          }
        }
        window.issue = async line => {
          serial = '';
          const start = performance.now();
          vm.serial0_send(line + '\n');
          await wait(() => /\nEXIT=\d+\r?\n/.test(serial) && serial.endsWith(prompt));
          return {ms: performance.now() - start, text: serial};
        };
        window.finishTrial = () => vm.destroy();
        await wait(() => serial.endsWith(prompt));
        clearInterval(tick);
        return performance.now();
      }, kind);
    }
    result.shell = milestone(ready);
    console.error(kind, 'ready', result.shell);
    async function terminal(line) {
      if (!live) return page.evaluate(s => window.issue(s), line);
      const term = () => page.locator('#term_container').evaluate(
        el => el.innerText.replaceAll('\xa0', ' ').trimEnd());
      await page.keyboard.type(line, {delay: 12});
      await page.waitForTimeout(130);
      if (!(await term()).endsWith(line)) throw Error('Unexpected input echo');
      await page.evaluate(() => {
        const node = document.querySelector('#term_container');
        const observer = new MutationObserver(() => {
          const text = node.innerText.replaceAll('\xa0',' ').trimEnd();
          if (window.jBegin && /EXIT=\d+\s+localhost:~#$/.test(text)) {
            window.jDone = performance.now();
            observer.disconnect();
          }
        });
        window.jDone = window.jBegin = 0;
        observer.observe(node, {childList:true, subtree:true, characterData:true});
        document.addEventListener('keydown', () => {window.jBegin = performance.now();},
                                  {capture:true, once:true});
      });
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => window.jDone > 0, null, {timeout:150000});
      const ms = await page.evaluate(() => window.jDone - window.jBegin);
      const screen = await term();
      return {ms, text:screen.slice(screen.lastIndexOf(line))};
    }
    if (!live) assert.match((await terminal('cd /tmp; echo EXIT=$?')).text, /\nEXIT=0\r?\n/);
    else await page.waitForTimeout(550);
    for (const [name, cmd] of commands) {
      const {ms, text} = await terminal(cmd + '; echo EXIT=$?');
      if (name === 'diagnostic') {
        assert.match(text, /error:/);
        assert.match(text, /\nEXIT=1\r?\n/);
      } else assert.match(text, /\nEXIT=0\r?\n/);
      if (name === 'first' || name === 'again') assert.match(text, /\nHello, C!\r?\n/);
      if (name === 'version') {
        result.gcc = text.match(/\ncc [^\n]+ (\d+\.\d+\.\d+)/)?.[1];
        assert.equal(result.gcc, kind === 'debian' ? '12.2.0' : '15.2.0');
      }
      result[name] = milestone(ms);
      console.error(kind, name, result[name]);
      if (name === 'first') result.pageToOutputMs = Math.round(await page.evaluate(() => performance.now()));
      if (live) await page.waitForTimeout(200);
    }
    if (live) {
      const r = await terminal('cat /etc/alpine-release; echo EXIT=$?');
      result.release = r.text.match(/\n(3\.\d+\.\d+)/)?.[1];
      if (!result.release) console.error("Release probe inconclusive", r.text.slice(-145));
    } else await page.evaluate(() => window.finishTrial());
    assert(result.peakKiB > 0);
    result.ok = true;
  } finally {
    clearInterval(timer);
    console.log(JSON.stringify(result));
    await browser.close();
  }
}
main().catch(e => {console.error(e); process.exitCode = 1;});
