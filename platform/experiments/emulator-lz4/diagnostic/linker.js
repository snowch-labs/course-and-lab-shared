// SPDX-License-Identifier: MIT
mark('source');
for(const label of ['first','repeat']){
  await command('LD_DEBUG=statistics gcc -Wall -O2 main.c -o hello 2> /mnt/host/linker && LD_DEBUG=statistics ./hello 2>> /mnt/host/linker',/\nHello, World!\r?\n/);
  mark(label);
  if(label==='first')bytes.push(traffic());
  const info=new TextDecoder().decode(await vm.read_file('/linker'));
  const rows=info.split('runtime linker statistics:').slice(1).map(block=>{
    const find=pattern=>Number(block.match(pattern)?.[1]);
    return [find(/startup time in dynamic loader:\s*(\d+)/),find(/time needed for relocation:\s*(\d+)/),
      find(/number of relocations:\s*(\d+)/),find(/time needed to load objects:\s*(\d+)/)];
  }).filter(row=>row.every(Number.isFinite));
  diagnosis[label]=rows;
  if(!rows.length)throw Error('Missing loader statistics');
}
