// Use a real local HTTP connection and deterministic synthetic disk contents.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {once} from 'node:events';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const path = resolve(process.argv[2], 'course/linux/candidate.mjs');
assert.equal(hash(await readFile(path)), '88897c9e14e59c256f0398a37cd2551b9980df19b9fdf45e6712ebfc385fd1b3');
const {disk} = await import(pathToFileURL(path));
const data = Buffer.from('verified test bytes');
const desc = {size:data.length, parts:[hash(data)]};
let actions, requests;
const server = createServer((req,res)=>{
  requests++;
  assert.equal(req.url, '/base/0.bin');
  const action = actions.shift();
  if (action==='cut') {
    res.writeHead(200, {'Content-Length':data.length});
    res.write(data.subarray(0,3));
    setTimeout(()=>res.destroy(),10);
  } else if (action==='503') {
    res.writeHead(503).end();
  } else if (action==='wrong') res.end(Buffer.alloc(data.length));
  else if (action==='short') res.end(data.subarray(1));
  else {
    assert.equal(action,'ok');
    res.end(data);
  }
});
server.listen(0,'127.0.0.1');
await once(server,'listening');
const root = new URL('http://127.0.0.1:'+server.address().port+'/');
try {
  for (const sequence of [['ok'],['cut','ok'],['503','ok'],['503','503'],
                          ['cut','wrong'],['wrong'],['short']]) {
    for (const race of [true,false]) {
      requests = 0;
      actions = [...sequence];
      const errors = [], delivered = [];
      const dev = disk(root, 'base', desc, data.length, err=>errors.push(err));
      const attempt = dev.part(0,true).catch(err=>err);
      if (!race) await attempt;
      for (let i=0;i<2;i++) dev.get(0,data.length,b=>delivered.push(hash(b)));
      const result = await attempt;
      for (let n=0;n<200 && errors.length+delivered.length<2;n++)
        await new Promise(done=>setTimeout(done,10));
      assert.equal(requests,sequence.length);
      assert.equal(actions.length,0);
      if (sequence.length===2) assert.equal(result,null);
      if (sequence.at(-1)==='ok') {
        assert.deepEqual(delivered,[desc.parts[0],desc.parts[0]]);
        assert.equal(errors.length,0);
      } else {
        assert.equal(delivered.length,0);
        assert.equal(errors.length,2);
        const pattern = {wrong:/SHA-256 mismatch/,short:/Wrong size/,503:/HTTP 503/}[sequence.at(-1)];
        for (const error of errors) assert.match(error.message,pattern);
        if (sequence.length===1) assert.match(result.message,pattern);
      }
    }
  }
  console.log('14 transport and integrity scenarios passed');
} finally { server.close(); }
