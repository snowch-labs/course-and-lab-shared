// SPDX-License-Identifier: MIT
const {profile:cpuProfile} = await cdp.send('Profiler.stop');
const {metrics}=await cdp.send('Performance.getMetrics');
const origin=metrics.find(m=>m.name==='NavigationStart').value * 1e6;
const e=result.events;
const ranges=['ready','vm','init','handoff','shell','source','first','repeat'];
const byId=new Map(cpuProfile.nodes.map(n=>[n.id,n.callFrame]));
const groups={};
let when=cpuProfile.startTime;
for(let i=0;i<cpuProfile.samples.length;i++){
  when+=cpuProfile.timeDeltas[i];
  const at=(when-origin)/1000;
  const phase=ranges.find(k=>at<e[k]);
  if(!phase || phase==='ready')continue;
  const frame=byId.get(cpuProfile.samples[i]);
  const wasm=frame.url.startsWith('wasm:');
  const name=frame.functionName.replace(/[^a-zA-Z0-9_:.()[\] -]/g,'').slice(0,96);
  const key=[wasm?'wasm':'other',frame.scriptId,name].join('|');
  const row=groups[phase]??={};
  row[key]=(row[key]||0)+1;
}
assert(groups.init && groups.first && groups.repeat && (when-origin)/1000>=e.repeat);
result.diagnosis.cpu=groups;
const table=result.diagnosis.table;
delete result.diagnosis.table;
if(table){
  assert(table.length>1000);
  table.sort((a,b)=>a[0]-b[0]);
  result.diagnosis.pages={};
  for(const [boundary,bins] of Object.entries(groups)){
    const top=Object.entries(bins).filter(([key])=>key.includes('|x64_page_ffffffff'))
      .sort((a,b)=>b[1]-a[1]).slice(0,8);
    result.diagnosis.pages[boundary]=top.map(([key,samples])=>{
      const start=parseInt(key.slice(-8),16);
      const symbols=table.filter(([addr],i)=>addr<start+4096 && table[i+1]?.[0]>start)
        .map(([,symbol])=>symbol);
      return {samples,symbols};
    });
  }
}
