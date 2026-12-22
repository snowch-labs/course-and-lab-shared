// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {questionIn, waitingMessage, transcript} from '../src/program-input.mjs';

test('the question is the last line that the program printed', () => {
  assert.equal(questionIn('Hello\nNumber from 1 to 10: '), 'Number from 1 to 10:');
  assert.equal(questionIn('Type a number.\n'), 'Type a number.');
  assert.equal(questionIn(''), '');
});

test('the status line says that the program waits, and for what', () => {
  assert.equal(waitingMessage('Number: ', false), 'The program is waiting for you. It says: Number:');
  assert.match(waitingMessage('', false), /has not said what it wants/);
  assert.match(waitingMessage('', true), /still waiting/);
});

test('a transcript marks typed lines, and its text is what a terminal shows', () => {
  const doc = {createTextNode: text => ({text}), createElement: () => ({})};
  const nodes = transcript([{kind: 'out', text: 'N: '}, {kind: 'in', text: '5\n'}, {kind: 'out', text: ''}], doc);
  assert.deepEqual(nodes, [{text: 'N: '}, {className: 'program-typed', textContent: '5\n'}]);
});
