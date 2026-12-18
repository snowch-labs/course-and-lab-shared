// SPDX-License-Identifier: MIT
// Private loopback only. Use the versioned C development profile.
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {randomUUID} = require('node:crypto');
const {createServer} = require('node:http');
const {chromium} = require('playwright-core');
const source = path => readFileSync(join(__dirname, path), 'utf8');
const {buildProfile} = require('../../c-dev/rc5/profile.cjs');
const external = process.env.RC5_EXPERIMENT;
function stage() {
  const {assets, inventory, add} = buildProfile(process.env.B);
  const input = path => readFileSync(join(process.env.B, path));
  if (external) {
    require('./adapter.cjs').adapter(external,add);
  } else {
    const inputs={...JSON.parse(source('../harden-linux/course.json')).exchange,
      'first-program.tgz':'2343ac1398d4ea45fb89c144c8b24423e80e90c0b15c258a813cea78081f2c12',
      'building-libraries.tgz':'c47fd44398dee4b4313a8f388002ac0a9701767429fbcb3da2a7f5e7a945809f'};
    for(const [key,pin] of Object.entries(inputs)) add(key,input('exchange/'+key),pin);
    add('modules.tar',input('modules.tar'),'231b3031fa9ee21ff74bb6932157b00aa1b3f87aeb29309523c9718f2397760c');
  }

  assets.set('idle.mjs',Buffer.from(source('idle.mjs')));
  assets.set('startup.mjs',Buffer.from(source('startup.mjs')));
  assets.set('',Buffer.from('<!doctype html><title>Private RC.5 test</title>'));
  return {assets, inventory};
}

async function main() {
  const {assets, inventory} = stage();
  const device = process.argv[2]==='--device';
  if(device && external) throw Error('External trials require CLI mode');
  if(device) {
    assets.set('',Buffer.from(source('device.html')));
    assets.set('inventory.json',Buffer.from(JSON.stringify(inventory)));
  }
  const prefix='/'+randomUUID()+'/';
  const server=createServer((req,res)=>{
    const key=req.url.slice(prefix.length).split('?')[0];
    const data=req.url.startsWith(prefix) && assets.get(key);
    if(!data){res.writeHead(404);res.end();return;}
    res.writeHead(200,{'Content-Type':key.endsWith('.mjs')?'text/javascript':key?'application/octet-stream':'text/html',
      'Content-Length':data.length,'Cache-Control':'no-store','Referrer-Policy':'no-referrer'});
    res.end(data);
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  try {
    const url='http://127.0.0.1:'+server.address().port+prefix;
    if(device) {
      console.log('Local test only. Keep the temporary URL private.',url);
      await new Promise(resolve=>process.once('SIGINT',resolve));
      return;
    }
    for(const mode of process.argv.slice(2)) {
      const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium'});
      try {
        const page=await browser.newPage({serviceWorkers:'block'});
        await page.goto(url);
        const result=await page.evaluate(async ({entry,...args})=>(await import(entry)).trial(args),
          {entry:external?'./experiment/trial.mjs':'./startup.mjs',mode,inventory});
        console.log(JSON.stringify({mode,...result}));
      } catch(e) {
        console.log(JSON.stringify({mode,failed:e.message.split('\n')[0].replaceAll(url,'')}));
        process.exitCode=1;
      } finally { await browser.close(); }
    }
  } finally { server.close(); }
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
