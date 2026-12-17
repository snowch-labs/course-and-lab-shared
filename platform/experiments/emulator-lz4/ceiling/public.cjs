// SPDX-License-Identifier: MIT
// Public demo, normal browser and visible console only. No response bodies.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const promptOnly = process.argv.includes('--reload-first');
const url = 'https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256';
const sleep = ms => new Promise(done => setTimeout(done,ms));
const source = ["cat > main.c <<'EOF'", '#include <stdio.h>', '', 'int main(void) {',
  '    printf("Hello, World!\\n");', '    return 0;', '}', 'EOF'];
const line = 'echo "" && cat main.c && echo "" && gcc -Wall -O2 main.c -o hello && echo "" && time ./hello';
async function main() {
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM});
  try {
    const context=await browser.newContext({serviceWorkers:'block'});
    const page=await context.newPage();
    const visible=async()=> (await page.locator('#term_container').innerText({timeout:10000}))
      .replaceAll('\xa0',' ').replaceAll('\r','').trimEnd();
    const prompt=s=>s.endsWith('localhost:~#');
    const net=await context.newCDPSession(page);
    await net.send('Network.enable');
    let bytes=0, requests=0;
    net.on('Network.loadingFinished', e=>{bytes+=e.encodedDataLength;requests++;});
    for(const kind of ['new','reload']) {
      const r={kind,browser:browser.version(),ok:false};
      let step='navigate';
      bytes=requests=0;
      const start=performance.now(), now=()=>Math.round(performance.now()-start);
      async function wait(test) {
        const stop=now()+100000;
        while(now()<stop){
          const text=await visible();
          if(test(text)) return text;
          await sleep(20);
        }
        throw Error('Deadline');
      }
      try {
        if(kind==='new') await page.goto(url,{waitUntil:'domcontentloaded'});
        else await page.reload({waitUntil:'domcontentloaded'});
        assert.equal(page.url(),url);
        step='prompt';
        await wait(s=>prompt(s)&&s.includes('JS/Linux'));
        r.prompt=now();r.promptBytes=bytes;
        if(kind==="new" && promptOnly){r.ok=true;r.promptOnly=true;continue;}
        console.error(kind,'prompt',r.prompt);
        step='source';
        for(const text of source){
          await page.keyboard.type(text,{delay:6});
          if(text.trim()) await wait(s=>s.endsWith(text.trimEnd()));
          await page.keyboard.press('Enter');
          await sleep(80);
        }
        await wait(prompt);
        step='command';
        await page.keyboard.type(line,{delay:6});
        await wait(s=>s.endsWith('time ./hello'));
        // Match the observed 13.52 s gap from prompt to visible listing.
        if (process.argv.includes("--tablet-gap")) {
          await sleep(Math.max(0,r.prompt+13460-now()));
          r.gapBytes=bytes;
        }
        r.submit=now();
        await page.keyboard.press('Enter');
        step='listing';
        await wait(s=>s.split('time ./hello').at(-1).includes('return 0;'));
        r.listing=now();
        step='result';
        await wait(s=>prompt(s)&&/\nHello, World!\n/.test(s.split('time ./hello').at(-1)));
        r.first=now();r.firstBytes=bytes;r.requests=requests;
        step='repeat';
        await page.keyboard.type('gcc -Wall -O2 main.c -o again && ./again && echo AGAINOK',{delay:6});
        await wait(s=>s.endsWith('echo AGAINOK'));
        const at=now();
        await page.keyboard.press('Enter');
        await wait(s=>prompt(s)&&s.includes('\nHello, World!\nAGAINOK\n'));
        r.repeat=now()-at;r.ok=true;
      } catch(e) { r.failure=step;console.error(e.message.slice(0,120));throw e; }
      finally { console.log(JSON.stringify(r)); }
    }
  } finally { await browser.close(); }
}
main().catch(()=>{process.exitCode=1;});
