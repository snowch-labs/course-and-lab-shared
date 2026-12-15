// Exercise the exact generated reader against the real loopback export.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const source = resolve(process.argv[2], 'course/linux/planned.mjs');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
assert.equal(sha(await readFile(source)), '6486ba8cb42b2ddc51e09701dc195a020790fea8227784ebc98c59d242f7e34b');
const {disk} = await import(pathToFileURL(source));
const root = new URL('http://127.0.0.1:8411/v64-0.1.0-rc.2/');
const bytes = await (await fetch(new URL('manifest.json', root))).arrayBuffer();
assert.equal(sha(Buffer.from(bytes)), '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a');
const manifest = JSON.parse(new TextDecoder().decode(bytes));
for (const name of ['base','c-dev']) {
  const desc = manifest[name];
  const last = desc.parts.length-1;
  const good = disk(root, name, desc, manifest.chunk, assert.fail);
  const pending = good.part(last);
  assert.equal(pending, good.part(last));
  const offset = last * manifest.chunk;
  const demand = new Promise(resolve=>good.get(offset, desc.size-offset, resolve));
  assert.equal(sha(await demand), desc.parts[last]);
  assert.equal(sha(await pending), desc.parts[last]);
  for (const [edit,reason] of [
    [{parts:desc.parts.with(last,'0'.repeat(64))}, /SHA-256 mismatch/],
    [{size:desc.size-1}, /Wrong size/]
  ]) {
    let delivered = false;
    let reject;
    const failed = new Promise(resolve=>reject=resolve);
    const bad = disk(root,name,{...desc,...edit},manifest.chunk,reject);
    await assert.rejects(bad.part(last),reason);
    bad.get(offset,1,()=>{delivered=true;});
    assert.match((await failed).message,reason);
    assert.equal(delivered,false);
  }
}
console.log('Verified cache reuse, corrupt hash and incorrect length on both disks');
