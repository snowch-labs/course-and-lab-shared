// SPDX-License-Identifier: MIT
const all = ALL_RAM;
const held = new Map();
export const marks = {reads:[],misses:[],loaded:0};
async function prepare(root,m) {
  if (!all) return;
  const jobs = [];
  for (const name of ['base','c-dev']) {
    if (!m[name]) continue;
    m[name].parts.forEach((pin,i)=>jobs.push(async()=>{
      const size=Math.min(m.chunk,m[name].size-i*m.chunk);
      const data=await read(new URL(name+'/'+i+'.bin',root),pin,size);
      held.set(name+'/'+i,data);
      marks.loaded+=size;
    }));
  }
  let next=0;
  await Promise.all(Array.from({length:6},async()=>{
    while(next<jobs.length) await jobs[next++]();
  }));
}
async function loadPart(name,i,url,pin,size) {
  const key=name+'/'+i;
  marks.reads.push([key,Math.round(performance.now())]);
  if(held.has(key))return held.get(key);
  if(all)throw Error('Missing verified RAM block');
  marks.misses.push(key);
  return read(url,pin,size);
}
