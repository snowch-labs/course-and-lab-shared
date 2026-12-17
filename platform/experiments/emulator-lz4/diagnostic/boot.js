// SPDX-License-Identifier: MIT
// Only named kernel milestones, relative wall time and counters leave the page.
const samples=[];
let line='', finished=false;
vm.bootSamples=()=>samples;
vm.add_listener('serial0-output-byte', byte=>{
  if(finished)return;
  if(byte!==10){line=(line+String.fromCharCode(byte)).slice(-512);return;}
  const message=line.trim().replace(/^\[[ 0-9.]+\]\s*/, '');
  line='';
  const begin=message.match(/^calling\s+([A-Za-z0-9_.]+)\+/);
  const end=message.match(/^initcall ([A-Za-z0-9_.]+)\+.* after (\d+) usecs/);
  const labels=['Linux version','Kernel command line','Memory:', 'Calibrating delay',
    'Freeing initrd','Run /init','Freeing unused kernel','v64-init: loading',
    'Unpacking initramfs','Mount-cache','clocksource: Switched','VFS: Mounted'];
  const label=labels.find(item=>message.startsWith(item));
  if(label||begin||end){
    const v=vm.measureTier();
    samples.push([label||begin?.[1]||end[1],begin?'begin':end?'end':'event',
      Math.round(performance.now()),v.at(-1),v[0],v[13],end?Number(end[2]):0]);
  }
  if(label==='v64-init: loading')finished=true;
});
