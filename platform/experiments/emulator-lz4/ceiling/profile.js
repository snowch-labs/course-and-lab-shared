// SPDX-License-Identifier: MIT
// Dedicated local-only diagnostic. Record aggregate times. Never retain code.
const original=WebAssembly.instantiate;
const stats={count:0,pending:0,sum:0,active:0,largest:0};
let busySince;
WebAssembly.instantiate=function(input,imports,...rest) {
  if (!imports?.e || input instanceof WebAssembly.Module)
    return original.call(this,input,imports,...rest);
  const begin=performance.now();
  if(stats.pending++===0)busySince=begin;
  stats.count++;
  return original.call(this,input,imports,...rest).finally(()=>{
    const end=performance.now();
    const elapsed=end-begin;
    stats.sum+=elapsed;
    stats.largest=Math.max(stats.largest,elapsed);
    if(--stats.pending===0)stats.active+=end-busySince;
  });
};
marks.jit=()=>{
  const {count,pending,sum,active,largest}=stats;
  return [count,pending,Math.round(sum),
          Math.round(active+(pending?performance.now()-busySince:0)),Math.round(largest)];
};
