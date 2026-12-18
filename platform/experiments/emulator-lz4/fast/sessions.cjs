// SPDX-License-Identifier: MIT
// Exercise the private Fast session loader using real loopback response failures.
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {readFileSync, realpathSync} = require('node:fs');
const {createServer} = require('node:http');
const {join, sep} = require('node:path');
const {chromium} = require('playwright');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const root = realpathSync(process.env.RUNTIME);
const receipt = readFileSync(join(root,'receipt.json'));
assert.equal(hash(receipt),'25bbae3215e9a134e7a845d4ee97f3c76a25f8d753911bdd17c4291834a2049e');
const {files,scope} = JSON.parse(receipt);
assert.equal(scope,'private-test-only');
const loader = readFileSync(process.argv[2]);
assert.equal(hash(loader),'e08856bad278070c17e9745adc65bda74c1ebca11d63083fbca8a3036a644b88');
function read(name) {
  const path = join(root,name);
  assert.ok(path.startsWith(root+sep) && path===realpathSync(path));
  const body = readFileSync(path);
  assert.deepEqual([hash(body),body.length],files[name]);
  return body;
}
Object.keys(files).forEach(read);
const hits = [], faults = [];
let disconnected = false;
const server = createServer((req,res)=>{
  if (req.method!=='GET' || req.headers.host!=='127.0.0.1:'+server.address().port ||
      !['none','same-origin'].includes(req.headers['sec-fetch-site'])) return res.writeHead(403).end();
  res.setHeader('Cache-Control','private, no-store');
  res.setHeader('Cross-Origin-Resource-Policy','same-origin');
  res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'self' 'wasm-unsafe-eval' blob:; worker-src 'self' blob:; object-src 'none'; base-uri 'none'");
  if (req.url==='/') return res.writeHead(200,{'Content-Type':'text/html'}).end('<title>Private test</title>');
  if (req.url==='/session.mjs') return res.writeHead(200,{'Content-Type':'text/javascript'}).end(loader);
  const match = /^\/(base|retry|fallback|stall|corrupt|short|large|redirect|badpart|badpack)\/(.+)$/.exec(req.url);
  if (!match || !Object.hasOwn(files,match[2])) return res.writeHead(404).end();
  const [,mode,name] = match;
  hits.push([mode,name]);
  let body;
  try { body=read(name); }
  catch (e) { faults.push(e.message);return res.writeHead(500).end(); }
  if (name==='c-dev.json') {
    if (mode==='stall') {
      res.writeHead(200);res.write(body.subarray(0,1));
      res.on('close',()=>{disconnected=true;});
      return;
    }
    if (mode==='corrupt') body[0]^=1;
    if (mode==='short') body=body.subarray(1);
    if (mode==='large') body=Buffer.concat([body,Buffer.alloc(1)]);
    if (mode==='redirect') return res.writeHead(302,{Location:'/retry/c-dev.json'}).end();
  }
  if (name.startsWith('packs/')) {
    if (mode==='fallback') return res.writeHead(503).end();
    if (mode==='badpack') body[0]^=1;
  }
  if (mode==='badpart' && name.startsWith('base/')) body[0]^=1;
  res.writeHead(200,{'Content-Type':'application/octet-stream'}).end(body);
});

async function main(){
  await new Promise((resolve,reject)=>server.once('error',reject).listen(0,'127.0.0.1',resolve));
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--disable-dev-shm-usage']});
  try {
    const page=await browser.newPage({serviceWorkers:'block'});
    page.on('pageerror',e=>faults.push(e.message));
    await page.goto('http://127.0.0.1:'+server.address().port+'/');
    await page.evaluate(async()=>{
      const {bootProfile}=await import('/session.mjs');
      const errors=globalThis.errors=[];
      globalThis.boot=(mode,signal,fail=e=>errors.push(String(e)))=>
        bootProfile(['base','badpart'].includes(mode)?'base':'c-dev','/'+mode+'/',fail,{signal});
      globalThis.prompt=async(vm,line,expected)=>{
        let text='';
        const recv=n=>{if(n!==13)text=(text+String.fromCharCode(n)).slice(-8192)};
        vm.add_listener('serial0-output-byte',recv);
        try {
          if(line)vm.serial0_send(line+'\n');
          const start=performance.now();
          while(!text.endsWith('# ') || !text.includes(expected)){
            if(errors.length || performance.now()-start>120000)
              throw Error('Guest did not answer '+errors.join(',')+' '+text.slice(-160));
            await new Promise(resolve=>setTimeout(resolve,25));
          }
        } finally { vm.remove_listener('serial0-output-byte',recv); }
      };
    });
    for(const [mode,message] of Object.entries({corrupt:/SHA-256/,short:/Truncated/,large:/Oversized/,redirect:/response/,badpack:/SHA-256/})){
      await assert.rejects(page.evaluate(mode=>boot(mode),mode),message);
    }
    assert.ok(!hits.some(([mode])=>mode==='retry'));
    await page.evaluate(()=>{
      globalThis.owner=new AbortController();
      globalThis.blocked=boot('stall',owner.signal).then(()=>'unexpected',e=>e.name);
    });
    for(let i=0;i<100&&!hits.some(([mode])=>mode==='stall');i++)await new Promise(r=>setTimeout(r,20));
    assert.equal(await page.evaluate(()=>{owner.abort();return blocked}),'AbortError');
    for(let i=0;i<100&&!disconnected;i++)await new Promise(r=>setTimeout(r,20));
    assert.ok(disconnected);
    console.log('PASS manifest, redirect, pack integrity and stop during incomplete transfer');
    await page.evaluate(async()=>{
      globalThis.primary=await boot('retry');
      await prompt(primary,null,'');
      const prepare=()=>primary.prepareCompiler();
      await Promise.all([prepare(),prepare()]);
      await prompt(primary,'touch /tmp/session-marker && echo PRIMARY','\nPRIMARY\n');
    });
    const requests=mode=>hits.filter(([m])=>mode===m).map(([,path])=>path);
    assert.equal(requests('retry').filter(n=>n.startsWith('packs/')).length,5);
    console.log('PASS retry and compiler deduplication');
    const reason=await page.evaluate(async()=>new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('Missing demand failure')),60000);
      boot('badpart',null,e=>{clearTimeout(timer);resolve(e.message)}).catch(reject);
    }));
    assert.match(reason,/SHA-256/);
    await page.evaluate(async()=>{
      const other=await boot('base');
      await prompt(other,null,'');
      await prompt(other,'test ! -e /tmp/session-marker && echo ISOLATED','\nISOLATED\n');
      await other.destroy();
      await prompt(primary,'test -e /tmp/session-marker && echo HERE','\nHERE\n');
      await primary.destroy();
      await primary.destroy();
    });
    assert.ok(requests('base').some(n=>n.startsWith('base/')));
    assert.ok(requests('base').every(n=>!n.startsWith('c-dev')&&!n.startsWith('packs/')));
    console.log('PASS bad demand chunk, independent base and C guests, repeated destroy');
    await page.evaluate(async()=>{
      const vm=await boot('fallback');
      await prompt(vm,null,'');
      await vm.prepareCompiler();
      await prompt(vm,'test ! -e /tmp/session-marker && echo "int main(void){return 0;}" | gcc -xc - -o /tmp/test && /tmp/test && echo FALLBACK','\nFALLBACK\n');
      await vm.destroy();
    });
    assert.ok(requests('fallback').some(n=>n.startsWith('c-dev/')));
    assert.equal(requests('fallback').filter(n=>n.startsWith('packs/')).length,5);
    assert.deepEqual(await page.evaluate(()=>errors),[]);
    assert.deepEqual(faults,[]);
    console.log('PASS fresh GCC compile and execution with all five optional bundles unavailable');
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{
  server.close();server.closeAllConnections();
});
