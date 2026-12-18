// SPDX-License-Identifier: MIT
// Private experiment restricted to one already authenticated input.
async function expandCourse(compressed) {
  const expected = '36a15748e36c347b48a05511eaeb05a6bd6da424529258b21cf0a36d9c9b7aa3';
  const raw = new Uint8Array(8980480);
  const reader = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip')).getReader();
  let pos = 0;
  for (;;) {
    const {value,done} = await reader.read();
    if (done) break;
    if (pos + value.length > raw.length) {
      await reader.cancel();
      throw Error('Too much course data');
    }
    raw.set(value, pos);
    pos += value.length;
  }
  if (pos !== raw.length) throw Error('Incomplete archive');
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
  if (Array.from(digest,b=>b.toString(16).padStart(2,'0')).join('') !== expected)
    throw Error('Wrong expanded archive');
  return raw;
}
