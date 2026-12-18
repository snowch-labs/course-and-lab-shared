// SPDX-License-Identifier: MIT
// Only the throwaway guest. Do this after the measured commands.
await command('cat /proc/kallsyms > /mnt/host/table',/EXIT=0/);
const symbols=new TextDecoder().decode(await vm.read_file('/table'));
diagnosis.table=[];
for(const row of symbols.split('\n')){
  const match=row.match(/^ffffffff([0-9a-f]{8}) [tT] ([a-zA-Z_][.a-zA-Z0-9_]*)$/);
  if(match)diagnosis.table.push([parseInt(match[1],16),match[2]]);
}
