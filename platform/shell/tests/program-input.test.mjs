// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {questionIn, waitingMessage, transcript, clip, keyboardFor, followProgram} from '../src/program-input.mjs';

test('the question is the last line that the program printed', () => {
  assert.equal(questionIn('Hello\nNumber from 1 to 10: '), 'Number from 1 to 10:');
  assert.equal(questionIn('Type a number.\n'), 'Type a number.');
  assert.equal(questionIn(''), '');
});

test('the status line says that the program waits, and for what', () => {
  assert.deepEqual(waitingMessage('Number: ', false), {words: 'The program is waiting for you.', question: 'Number:'});
  assert.equal(waitingMessage('Not from 1 to 10.\nNumber: ', true).question, 'Not from 1 to 10. Number:', 'with the reason');
  assert.match(waitingMessage('again\n'.repeat(500) + 'Number: ', true).question, /^again .{200,290} Number:$/, 'the last lines only');
  assert.match(waitingMessage('', false).words, /has not said what it wants/);
  assert.match(waitingMessage('', true).words, /still waiting/);
});

test('a transcript marks typed lines, and its text is what a terminal shows', () => {
  const doc = {createTextNode: text => ({text}), createElement: () => ({})};
  const nodes = transcript([{kind: 'out', text: 'N: '}, {kind: 'in', text: '5\n'}, {kind: 'out', text: ''}], doc);
  assert.deepEqual(nodes, [{text: 'N: '}, {className: 'program-typed', textContent: '5\n'}]);
});

test('a very long part keeps its start and its end', () => {
  assert.equal(clip('short'), 'short');
  const text = clip('a'.repeat(5000) + 'z', 1000);
  assert.match(text, /^a{800}\n… 4,001 more characters …\na{199}z$/);
});

test('the number keyboard comes only for a question that clearly asks for a number', () => {
  for (const question of ['Number from 1 to 10:', '1 to 4, please:', 'How many coffees?', 'Your number:', 'Row 1-9:'])
    assert.equal(keyboardFor(question), 'number', question);
  // Letters have digits too, so they are the safe answer to anything else.
  for (const question of ['', 'Again:', 'Your name:', 'Word:', 'Yes or no?', 'Bus 42 or tram?'])
    assert.equal(keyboardFor(question), 'text', question);
});

test('a program is followed until it waits or ends, and Stop closes it', async () => {
  const run = async (stopAfter = Infinity) => {
    const calls = [], heard = [], more = [{state: 'run', out: 'b'}, {state: 'wait', out: 'Next: '}];
    const console = {more: async () => (calls.push('more'), more.shift()), close: async () => (calls.push('close'), {state: 'stop', out: ''})};
    const last = await followProgram({console}, Promise.resolve({state: 'run', out: 'a'}),
      {heard: (out, running) => heard.push([out, running]), stopping: () => heard.length > stopAfter});
    return {last: last.state, calls, heard};
  };
  assert.deepEqual(await run(), {last: 'wait', calls: ['more', 'more'], heard: [['a', true], ['b', true], ['Next: ', false]]});
  assert.deepEqual(await run(1), {last: 'stop', calls: ['more', 'close'], heard: [['a', true], ['b', true], ['', false]]});
  assert.equal((await followProgram({}, {state: 'exit', out: ''})).state, 'exit');
});
