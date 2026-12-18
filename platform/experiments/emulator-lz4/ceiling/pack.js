// SPDX-License-Identifier: MIT
async function check(bytes,pin) {
  const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  if(Array.from(hash,n=>n.toString(16).padStart(2,'0')).join('')!==pin)
    throw Error('Block SHA-256 mismatch');
}

async function unpack(body,spec,m) {
  if(body.byteLength!==spec.bytes)throw Error('Pack length');
  await check(body,spec.sha256);
  const raw=new Uint8Array(spec.raw);
  const stream=new Blob([body]).stream().pipeThrough(new DecompressionStream('gzip'));
  const reader=stream.getReader();
  let offset=0;
  for(;;) {
    const {value,done}=await reader.read();
    if(done) break;
    if(offset+value.length>raw.length) {
      await reader.cancel();
      throw Error('Pack overflow');
    }
    raw.set(value,offset);
    offset+=value.length;
  }
  if(offset!==raw.length)throw Error('Truncated pack');
  const verified=new Map();
  offset=0;
  for(const key of spec.keys) {
    const [name,index]=key.split('/');
    const disk=m[name], len=Math.min(m.chunk,disk.size-index*m.chunk);
    if(!(len>0)||offset+len>raw.length||verified.has(key))throw Error('Pack layout');
    const block=raw.subarray(offset,offset+len);
    await check(block,disk.parts[index]);
    verified.set(key,block);
    offset+=len;
  }
  if(offset!==raw.length)throw Error('Trailing bytes');
  return verified;
}

async function install(root,spec,m,held,marks) {
  if(typeof DecompressionStream==='undefined') {
    marks.unavailable++;
    return;
  }
  const response=await fetch(new URL(spec.path,root),{redirect:'manual',credentials:'same-origin'});
  if([404,408,429,502,503,504].includes(response.status)) {
    marks.unavailable++;
    return;
  }
  if(response.status!==200||response.redirected)throw Error('Pack response');
  const items=await unpack(await response.arrayBuffer(),spec,m);
  for(const [key,block] of items)held.set(key,block);
}
