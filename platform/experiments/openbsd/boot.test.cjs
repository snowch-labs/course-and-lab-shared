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

const plans = require('./initialisation.cjs');

test('the linker experiment requires the driver recipe before a fixed direct invocation', () => {
  const commands = plans['link-driver'];
  const index = commands.findIndex(([label]) => label === 'recipe');
  assert.ok(index >= 0);
  const direct = commands.filter(([, cmd]) => cmd.startsWith('/usr/bin/ld '));
  assert.equal(direct.length, 2);
  for (const step of direct) {
    assert.ok(commands.indexOf(step) > index);
    const argv = step[1].split(' && ')[0].split(' ');
    assert.equal(argv.map(arg => JSON.stringify(arg)).join(' '), commands[index][3]);
  }
});

test('alternate edit order, require a fresh answer each time and recover from an error', () => {
  const edits = plans.validation.filter(([name]) => /^edit-[ab]/.test(name));
  assert.equal(edits.map(([name]) => name[5]).join(''), 'abbaabbaab');
  for (const [i, step] of edits.entries()) {
    const n = String(22 + i);
    const previous = plans.validation[plans.validation.indexOf(step) - 1];
    assert.equal(previous[0], 'edit-' + n);
    assert.equal(step[2], n);
    assert.match(step[1], / && \.\/linked$/);
  }
  assert.equal(plans.validation.at(-3)[4], 1);
  assert.equal(plans.validation.at(-1)[2], '88');
});
