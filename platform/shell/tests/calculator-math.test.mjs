// SPDX-License-Identifier: MIT
// What the calculator works out (calculator-math.mjs), against JavaScript's own integers.
import test from 'node:test';
import assert from 'node:assert/strict';
import {bitsIn, carries, flip, mask, press, read, resize, signed, SIZES, start, sum, work, working} from '../src/calculator-math.mjs';

const OPS = ['add', 'sub', 'and', 'or', 'xor', 'shl', 'shr', 'sar'];
const type = (state, keys) => keys.split(' ').reduce(press, state);

test('every pair of numbers at 8 bits, with each operation', () => {
  const plain = new Uint8Array(1), whole = new Int8Array(1), byte = value => { plain[0] = value; return BigInt(plain[0]); }, int = value => { whole[0] = value; return whole[0]; };
  for (let x = 0; x < 256; x++) for (let y = 0; y < 256; y++) {
    const want = {add: byte(x + y), sub: byte(x - y), and: byte(x & y), or: byte(x | y), xor: byte(x ^ y), ...y < 8 && {shl: byte(x << y), shr: byte(x >> y), sar: byte(int(x) >> y)}};
    for (const op of OPS) {
      const got = work(op, BigInt(x), BigInt(y), 8);
      if (!(op in want)) { if (!got.error) assert.fail(`${op} ${x} ${y}`); continue; }
      if (got.bits !== want[op]) assert.fail(`${x} ${op} ${y}: ${got.bits}`);
      const sx = int(x), sy = int(y);
      const notes = op === 'add' ? (x + y > 255) + (sx + sy > 127 || sx + sy < -128) : op === 'sub' ? (x < y) + (sx - sy > 127 || sx - sy < -128) : op === 'shl' ? Number(x << y > 255) : 0;
      if (got.notes.length !== notes) assert.fail(`${x} ${op} ${y}: ${got.notes}`);
    }
    // Carries and borrows, column by column as on paper.
    for (const op of ['add', 'sub']) {
      let over = 0, want = 0;
      for (let i = 0; i < 8; i++) { const p = x >> i & 1, q = y >> i & 1; over = Number(op === 'add' ? p + q + over > 1 : p - q - over < 0); want |= over << i + 1; }
      if (carries(op, BigInt(x), BigInt(y), 8) !== BigInt(want)) assert.fail(`${op} ${x} ${y}`);
    }
  }
});
test('the edges of the larger sizes', () => {
  for (const size of SIZES) {
    const all = mask(size), values = [0n, 1n, all, all >> 1n, (all >> 1n) + 1n];
    for (const a of values) for (const b of values) {
      assert.equal(work('add', a, b, size).bits, BigInt.asUintN(size, a + b));
      assert.equal(work('sub', a, b, size).bits, BigInt.asUintN(size, a - b));
    }
    for (const b of [0n, 1n, BigInt(size - 1)]) {
      assert.equal(work('shl', all, b, size).bits, BigInt.asUintN(size, all << b));
      assert.equal(work('shr', all, b, size).bits, all >> b);
      assert.equal(work('sar', all, b, size).bits, all);
    }
    assert.match(work('shl', 1n, BigInt(size), size).error, new RegExp(`0 to ${size - 1} places`));
  }
  assert.equal(bitsIn(255n, 16, 16), '00FF');
  assert.equal(bitsIn(5n, 8, 2), '0000 0101');
});
test('keys: a sum, a sum that goes on, and another operation in place of the first', () => {
  let state = type(start(8), '2 4 0 add 1 6');
  assert.equal(sum(state), '240 +');
  state = press(state, 'equals');
  assert.equal(state.bits, 0n);
  assert.equal(sum(state), '240 + 16 =');
  assert.equal(state.note, 'Unsigned: 256 does not fit in 8 bits, so it wraps to 0.');
  assert.equal(press(state, '7').bits, 7n, 'a digit after equals starts a new number');
  assert.equal(sum(press(state, '7')), '');
  assert.equal(type(start(), '2 add 3 add 4 equals').bits, 9n);
  assert.equal(type(start(), '9 add sub 4 equals').bits, 5n);
  assert.equal(type(start(), 'equals').last, null);
  assert.equal(type(start(), '1 2 back back back').bits, 0n);
  assert.deepEqual(type(start(16, 'hex'), 'F add 1 clear'), start(16, 'hex'));
});
test('keys: a shift that is too long keeps the sum open, so that the learner can type another number', () => {
  let state = type(start(8), '1 shl 8 equals');
  assert.equal(state.note, 'Shift by 0 to 7 places.');
  state = type(state, '3 equals');
  assert.equal(state.bits, 8n);
  assert.equal(sum(state), '1 << 3 =');
});
test('typing: hex letters only in hex, signed numbers, and numbers that do not fit', () => {
  assert.equal(type(start(8), 'A').bits, 0n);
  assert.equal(type(start(8, 'hex'), 'F F').bits, 255n);
  const minus = type(start(8), '5 sign');
  assert.equal(minus.reading, 'signed');
  assert.equal(signed(minus.bits, 8), -5n);
  assert.equal(signed(press(minus, '3').bits, 8), -53n);
  assert.equal(type(start(8, 'hex'), '1 sign').reading, 'hex');
  for (const [state, keys, want] of [[start(8), '2 5 5 0', 255n], [start(8), '2 5 6', 25n], [start(8, 'signed'), '1 2 8', 12n], [start(8, 'signed'), '1 sign 2 8', 128n]]) {
    assert.equal(type(state, keys).bits, want, keys);
  }
  assert.equal(type(start(8), '2 5 6').note, 'One more digit does not fit in 8 bits.');
});
test('sizes: a signed number keeps its value, and a cut number says so', () => {
  const minus = type(start(8), '5 sign');
  assert.equal(signed(resize(minus, 64).bits, 64), -5n);
  assert.equal(resize(read(minus, 'unsigned'), 16).bits, 251n);
  assert.equal(resize(resize(minus, 64), 8).note, '');
  const cut = resize(type(start(16), '2 5 8'), 8);
  assert.equal(cut.bits, 2n);
  assert.equal(cut.note, 'Only the lowest 8 bits are kept.');
  assert.equal(resize({...start(64), low: 7}, 16).low, 1);
});
test('a bit can be turned, and the number is then no longer the answer of the last sum', () => {
  const state = flip(type(start(8), '1 add 1 equals'), 0);
  assert.equal(state.bits, 3n);
  assert.equal(state.last, null);
  assert.equal(flip(start(64), 63).bits, 1n << 63n);
});
test('the working shows each sum on paper', () => {
  assert.equal(working(start()), null);
  const {columns, rows, why} = working(type(start(8), '2 4 0 add 1 6 equals'));
  assert.deepEqual(columns, [7, 6, 5, 4, 3, 2, 1, 0]);
  assert.deepEqual(rows.map(({name, cells}) => [name, cells.join('')]), [['Carry', '111'], ['240', '11110000'], ['+ 16', '00010000'], ['Result', '00000000']]);
  assert.match(why, /The carry out of bit 7 has no place, so it is lost\.$/);
  assert.match(working(type(start(8), '0 sub 1 equals')).why, /Bit 7 borrows too/);
  assert.match(working(type(start(8), '1 shl 1 equals')).why, /^Each bit moves 1 place to the left\. Zeros fill/);
  assert.match(working(type(start(8), '1 shl 0 equals')).why, /nothing changes/);
  assert.equal(working(type(start(8), '1 shl 2 equals')).rows.length, 2);
  assert.deepEqual(working({...type(start(16), '1 add 1 equals'), low: 1}).columns, [15, 14, 13, 12, 11, 10, 9, 8]);
});
