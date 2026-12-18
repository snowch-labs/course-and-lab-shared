// SPDX-License-Identifier: MIT
mark('source');
diagnosis.steps=[];
for(const run of ['first','repeat']){
  for(const [stage,line] of [
    ['preprocess','gcc -Wall -O2 -E main.c -o main.i'],
    ['compile','gcc -Wall -O2 -S main.i -o main.s'],
    ['assemble','gcc -c main.s -o main.o'],
    ['link','gcc main.o -o hello'],
    ['execute','./hello']
  ]){
    const duration=await command(line,stage==='execute'?/\nHello, World!\r?\n/:/EXIT=0/);
    diagnosis.steps.push({run,stage,duration,at:now(),v:vm.measureTier()});
  }
  mark(run);
  if(run==='first')bytes.push(traffic());
}
