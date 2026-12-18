// SPDX-License-Identifier: MIT
// Validate machine inputs before exposing any runtime assets.
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {createHash} = require('node:crypto');


const assert = require('node:assert/strict');
const source = path => readFileSync(join(__dirname, path), 'utf8');
const sha = b => createHash('sha256').update(b).digest('hex');
const fast = '../../experiments/emulator-lz4/fast/';
const ceiling = '../../experiments/emulator-lz4/ceiling/';
const pins = JSON.parse(source(fast+'inventory.json'));
function buildProfile(root) {
  const input = path => readFileSync(join(root, path));
  const assets = new Map();
  const inventory = {};
  function add(name, data, pin) {
    assert.equal(sha(data), pin, name);
    assets.set(name, data);
    inventory['/'+name] = {sha256:pin, bytes:data.length};
  }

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

  inventory['/loader.mjs'] = {sha256:sha(source('loader.mjs'))};
  // This module is part of the trusted build, never fetched as untrusted configuration.
  assets.set('profile-data.mjs', Buffer.from(
    'export const inventory = '+JSON.stringify(inventory)+';\nexport const packs = '+JSON.stringify(packs)+';\n'));
  for (const name of ['loader.mjs','compiler-channel.mjs']) assets.set(name,Buffer.from(source(name)));
  return {assets, inventory, add};
}
module.exports = {buildProfile};

// Preserve the inherited guest notices separately from the machine code.
// Only names from the authenticated terms list may enter the served tree.
function buildNotices(root) {
  const assets = new Map();
  function include(name,pin) {
    const data = readFileSync(join(root,'terms',name));
    assert.equal(sha(data),pin,name);
    assets.set(name,data);
    return data;
  }
  include('LICENSE','89b9a52a43577e6aa215eeea3abf69008130d744bee3040ef6bf7e401072969b');
  include('NOTICE.txt','a8174ac9dd1cc83535e211fa64ccbdd93f01b05fc919413fc7eb344a8872cdb6');
  include('INIT-NOTICES.txt','797938df0508283189ef8f52fbc5125dcbe16ff0c4720c0244754fb4d507f06c');
  include('SETUP-NOTICES.txt','6a01b4a0ea2f24bd5f016c6868abbdc431bbabe6e5edd8b73e3a4d543f791f60');
  const terms = include('terms.sha256','282951b648c44cfd2b2326901c615625532354ee5d36ce09cb94e5616ed7a7b5');
  for (const line of terms.toString().trimEnd().split('\n')) {
    const [pin,name] = line.split('  ');
    include(name,pin);
  }
  return assets;
}
module.exports.buildNotices = buildNotices;
