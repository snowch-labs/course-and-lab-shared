// SPDX-License-Identifier: MIT
let starters=0, passes=0;
for (const {id,count,solution} of answers) {
  const cmd='make exercise EXERCISE='+id;
  consoleText='';
  vm.serial0_send(cmd+'; echo STARTER=$?\n');
  await wait('starter '+id,()=>ready() && /\nSTARTER=\d+\r?\n/.test(consoleText));
  if (!/\nSTARTER=[1-9]\d*\r?\n/.test(consoleText) || !/TRY AGAIN|Build failed/.test(consoleText))
    throw Error('Unexpected starter result '+id);
  starters++;
  await vm.create_file('/'+id+'.c',new TextEncoder().encode(solution));
  const result=await command(id,'cp /mnt/host/'+id+'.c native/exercises/'+id+'.c && '+cmd,/\nPASS /);
  const tests=[...result.matchAll(/^PASS (.+)$/gm)].map(m=>m[1]);
  if (tests.length!==count || new Set(tests).size!==count || /TRY AGAIN|Build failed/.test(result))
    throw Error('Incomplete reference run '+id);
  passes+=tests.length;
}
if (starters!==6 || passes!==24) throw Error('Incomplete exercise set');
mark('practice');
