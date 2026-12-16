const { test } = require('node:test');
const assert = require('node:assert/strict');
const { prompt } = require('./boot.cjs');

test('recognise sh even when the kernel immediately reports a device', () => {
  assert.match('\n# fd0 at fdc0 drive 1: 1.44MB 80 cyl, 2 head, 18 sec\n', prompt);
  assert.match('# ', prompt);
  assert.match('Hello, C!\nEXIT=0\n# ', prompt);
  assert.doesNotMatch('OpenBSD 8.0 (GENERIC) #82\n', prompt);
  assert.doesNotMatch("echo '#include <stdio.h>' > hello.c\n", prompt);
  assert.doesNotMatch('message # unfinished\n', prompt);
});
