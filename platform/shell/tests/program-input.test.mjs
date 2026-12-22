// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {questionIn, waitingMessage, transcript, clip, keyboardFor} from '../src/program-input.mjs';

test('the question is the last line that the program printed', () => {
  assert.equal(questionIn('Hello\nNumber from 1 to 10: '), 'Number from 1 to 10:');
  assert.equal(questionIn('Type a number.\n'), 'Type a number.');
  assert.equal(questionIn(''), '');
});

test('the status line says that the program waits, and for what', () => {
  assert.deepEqual(waitingMessage('Number: ', false), {words: 'The program is waiting for you.', question: 'Number:'});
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
