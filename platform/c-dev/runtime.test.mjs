import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createServer} from 'node:http';
import {once} from 'node:events';
import {disk} from './runtime.mjs';

test('static disk verifies bytes before use and reuses successful reads', async t => {
  const input = Buffer.from('abcdxy');
  const sha = data => createHash('sha256').update(data).digest('hex');
  const meta = {size: 6, parts: [sha('abcd'), sha('xy')]};
  let requests = 0, corrupt = false;
  const server = createServer((request, response) => {
    requests++;
    assert.equal(request.headers.range, undefined);
    if (request.url === '/project/base/0.bin') response.end(corrupt ? 'abcd!' : input.subarray(0, 4));
    else if (request.url === '/project/base/1.bin') response.end(corrupt ? 'xx' : input.subarray(4));
    else response.writeHead(404).end();
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(() => server.close());
  const url = new URL('http://127.0.0.1:' + server.address().port + '/project/manifest.json');
  let reject;
  const make = name => disk(url, name, meta, 4, e => reject(e));
  const get = (drive, start, len) => new Promise((resolve, fail) => {
    reject = fail;
    drive.get(start, len, b => resolve(Buffer.from(b).toString()));
  });
  const drive = make('base');
  assert.equal(requests, 0);
  assert.equal(await get(drive, 2, 4), 'cdxy');
  assert.equal(await get(drive, 0, 6), 'abcdxy');
  assert.equal(requests, 2);
  await assert.rejects(get(drive, 4, 3), /Invalid disk read/);
  corrupt = true;
  await assert.rejects(get(make('base'), 4, 1), /SHA-256 mismatch/);
  await assert.rejects(get(make('base'), 0, 1), /Wrong size/);
  await assert.rejects(get(make('missing'), 0, 1), /HTTP 404/);
});
