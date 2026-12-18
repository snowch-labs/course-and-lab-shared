// SPDX-License-Identifier: MIT
// Private loopback only. RC.4 disks, session template and pack protocol.
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {createHash, randomUUID} = require('node:crypto');
const {createServer} = require('node:http');
const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const source = path => readFileSync(join(__dirname, path), 'utf8');
const sha = b => createHash('sha256').update(b).digest('hex');
const fast = '../emulator-lz4/fast/';
const ceiling = '../emulator-lz4/ceiling/';
const pins = JSON.parse(source(fast+'inventory.json'));
const input = path => readFileSync(join(process.env.B, path));
const assets = new Map();
const inventory = {};
function add(name, data, pin) {
  assert.equal(sha(data), pin, name);
  assets.set(name, data);
  inventory['/'+name] = {sha256:pin, bytes:data.length};
}

const external=process.env.RC5_EXPERIMENT;
function stage() {
  const manifest = {version:'0.1.0-rc.4', chunk:262144, files:{}};
  for (const [name,path] of Object.entries({
    'libv86.mjs':'v64/build/libv86.mjs', 'v86.wasm':'control.wasm',
    'seabios.bin':'seabios.bin', 'vgabios.bin':'vgabios.bin',
    'linux.bin':'linux/arch/x86/boot/bzImage', 'boot.cpio':'boot.cpio',
  })) {
    const pin = name==='linux.bin' ? '34aa27c4febdf473b8d02198a6d9ed083e19af925c4144bc8d775e79ef29d01d'
      : pins['/'+name].sha256;
    add(name,input(path),pin);
    manifest.files[name]=pin;
  }
  for (const [name,path,pin] of [
    ['base','base.sqfs','0a1426b476f9bf6d1d53af5b9855e54d6c3847310940a81818cae2cfdd138f8c'],
    ['c-dev','lz44.sqfs','2d95495d536a699b957ffe9eb4751b0b824c540ae334b529d6680f4af5b93b59'],
  ]) {
    const bytes=input(path), parts=[];
    assert.equal(sha(bytes),pin);
    for(let i=0;i<bytes.length;i+=manifest.chunk) {
      const block=bytes.subarray(i,i+manifest.chunk);
      assets.set(name+'/'+parts.length+'.bin',block);
      parts.push(sha(block));
    }
    manifest[name]={size:bytes.length,parts};
  }
  const profile=Buffer.from(JSON.stringify(manifest));
  add('c-dev.json',profile,sha(profile));
  const layout=JSON.parse(source(ceiling+'working.json'));
  const packPins=JSON.parse(source(ceiling+'pins.json'));
  const packs={};
  for(const group of ['boot','gcc']) {
    const lanes=packPins[group];
    packs[group]=lanes.map(({sha256,raw,compressed},i)=>{
      const path=group+i+'.gz';
      add(path,input(path),sha256);
      return {path,sha256,raw,bytes:compressed,keys:layout[group].filter((_,j)=>j%lanes.length===i)};
    });
  }
  if (external) {
    require('./adapter.cjs').adapter(external,add);
  } else {
    const inputs={...JSON.parse(source('../harden-linux/course.json')).exchange,
      'first-program.tgz':'2343ac1398d4ea45fb89c144c8b24423e80e90c0b15c258a813cea78081f2c12',
      'building-libraries.tgz':'c47fd44398dee4b4313a8f388002ac0a9701767429fbcb3da2a7f5e7a945809f'};
    for(const [key,pin] of Object.entries(inputs)) add(key,input('exchange/'+key),pin);
    add('modules.tar',input('modules.tar'),'231b3031fa9ee21ff74bb6932157b00aa1b3f87aeb29309523c9718f2397760c');
  }

  const runtime=source('../../c-dev/runtime.mjs');
  const disk=runtime.slice(runtime.indexOf('export function disk'),runtime.indexOf('export async function boot'))
    .replace('export function','function').replace('read(url, parts[i], length)','loadPart(name, i, url, parts[i], length)')
    .replace('done(result);','if (!signal.aborted) done(result);');
  const machine=runtime.slice(runtime.indexOf('vm = new V86'),runtime.indexOf('    return vm;'))
    .replace('uart1: true,','uart1: true, uart2: compilerEvents,')
    .replace('768 *','256 *').replace('mitigations=off random.trust_cpu=on loglevel=5',
      'mitigations=auto random.trust_cpu=off random.trust_bootloader=off loglevel=5 v64_profile=c-dev')
    .replace('wasm_fn:', 'jit_switches:{x64_first_heat:16000,x64_recompile_misses:4096}, wasm_fn:');
  const loader=source(fast+'session.mjs')
    .replace('{signal: owner} = {}', '{signal: owner, compilerEvents=false} = {}')
    .replace('0.1.0-rc.3','0.1.0-rc.4')
    .replace('/* INPUTS */', 'const inventory='+JSON.stringify(inventory)+',packs='+JSON.stringify(packs)+';\n'+
      source(ceiling+'pack.js').split('async function install')[0])
    .replace('/* DISK */',disk).replace('/* MACHINE */',machine);
  assets.set('loader.mjs',Buffer.from(loader));
  assets.set('idle.mjs',Buffer.from(source('idle.mjs')));
  assets.set('compiler-channel.mjs',Buffer.from(source('compiler-channel.mjs')));
  assets.set('startup.mjs',Buffer.from(source('startup.mjs')));
  assets.set('',Buffer.from('<!doctype html><title>Private RC.5 test</title>'));
}

async function main() {
  stage();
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
