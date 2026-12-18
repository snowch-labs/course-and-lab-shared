// SPDX-License-Identifier: MIT
const data=Uint8Array.from(atob(CONTENT),ch=>ch.charCodeAt(0));
const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),
  b=>b.toString(16).padStart(2,'0')).join('');
if(hash!==PIN)throw Error('Unexpected probe');
await vm.create_file('/instrument',data);
await command('cat /mnt/host/instrument > ./probe && chmod 700 ./probe',/EXIT=0/);
const phases=diagnosis.phases=[];
let fragment='';
vm.add_listener('serial0-output-byte',n=>{
  if(n===10){
    const fields=fragment.trim().split(/ +/);
    fragment='';
    if(!['START','FINISH'].includes(fields[0]))return;
    const [kind,stage,...metrics]=fields;
    if(!['cc1','as','collect2','hello'].includes(stage))return;
    phases.push({kind,stage,at:now(),v:vm.measureTier(),usage:metrics.map(Number)});
  }else fragment=(fragment+String.fromCharCode(n)).slice(-220);
});
mark('source');
for(const label of ['first','repeat']){
  await command('PREFIXgcc -wrapper ./probe -Wall -O2 main.c -o hello && PREFIX./probe ./hello',
    /\nHello, World!\r?\n/);
  mark(label);
  if(label==='first') bytes.push(traffic());
}
const sequence=['cc1','as','collect2','hello'];
if(phases.length!==16 || phases.some(({stage,kind,usage},i)=>
    stage!==sequence[(i>>1)%4] || kind!==(i%2?'FINISH':'START') ||
    usage.length!==(i%2?12:0) || !usage.every(Number.isSafeInteger)))
  throw Error('Missing measurements');
