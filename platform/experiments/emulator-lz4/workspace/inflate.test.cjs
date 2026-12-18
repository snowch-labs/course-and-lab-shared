// SPDX-License-Identifier: MIT
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {gzipSync} = require('node:zlib');
const body = fs.readFileSync(path.join(__dirname,'inflate.js'), 'utf8');
const expand = new Function(body+';return expandCourse')();

test('reject malformed, short, oversized and substituted archives', async () => {
  await assert.rejects(expand(new Uint8Array(3)));
  await assert.rejects(expand(gzipSync('changed')), /Incomplete/);
  await assert.rejects(expand(gzipSync(Buffer.alloc(8980481))), /Too much/);
  await assert.rejects(expand(gzipSync(Buffer.alloc(8980480))), /Wrong expanded/);
});
