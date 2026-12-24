// SPDX-License-Identifier: MIT
// NEW in @lab-platform/shell: what the calculator works out, without a page.
// A number is kept as its bits, a BigInt from 0 to 2^size - 1, so that no answer
// is ever rounded.

export const SIZES = [8, 16, 32, 64];
export const mask = size => (1n << BigInt(size)) - 1n;
export const signed = (bits, size) => BigInt.asIntN(size, bits);
export const bitsIn = (bits, size, base) => bits.toString(base).toUpperCase().padStart(base === 16 ? size / 4 : size, '0').replace(/\B(?=(.{4})+$)/g, ' ');
const number = value => value.toLocaleString('en').replace('-', '−');

// How a number is shown, and typed.
export const READINGS = {unsigned: bits => number(bits), signed: (bits, size) => number(signed(bits, size)), hex: (bits, size) => bitsIn(bits, size, 16)};
export const SHIFTS = ['shl', 'shr', 'sar'];
export const OPERATIONS = {add: '+', sub: '−', and: 'AND', or: 'OR', xor: 'XOR', shl: '<<', shr: '>>', sar: '>> sign'};

// {bits, notes}, or {error}. A note says what the size did to the answer.
export function work(op, a, b, size) {
  const all = mask(size);
  if (SHIFTS.includes(op) && b >= BigInt(size)) return {error: `Shift by 0 to ${size - 1} places.`};
  if (op === 'add' || op === 'sub') {
    const sign = op === 'add' ? 1n : -1n, plain = a + sign * b, whole = signed(a, size) + sign * signed(b, size), bits = plain & all, notes = [];
    if (plain !== bits) notes.push(`Unsigned: ${number(plain)} does not fit in ${size} bits, so it wraps to ${number(bits)}.`);
    if (whole !== signed(bits, size)) notes.push(`Signed: ${number(whole)} does not fit in ${size} bits, so the bits read as ${number(signed(bits, size))}.`);
    return {bits, notes};
  }
  const bits = {and: () => a & b, or: () => a | b, xor: () => a ^ b, shl: () => a << b & all, shr: () => a >> b, sar: () => signed(a, size) >> b & all}[op]();
  return {bits, notes: op === 'shl' && a << b !== bits ? ['Some 1 bits went out at the left and are lost.'] : []};
}

// The carries of an addition, or the borrows of a subtraction. Bit n is the one that enters
// column n. The bit above the top column is the one that is lost.
export function carries(op, a, b, size) {
  if (op === 'add') return a ^ b ^ (a + b);
  const room = mask(size + 1);
  return a ^ b ^ (a - b & room);
}

// The calculator between two keys.
//   bits: the number shown.              left, op: what waits for the second number.
//   last: the last sum, {op, a, b, bits}. fresh: the next digit starts a new number.
//   low: the byte whose bits show.       note: what the learner should know now.
export const start = (size = 32, reading = 'unsigned') => ({size, reading, bits: 0n, left: null, op: null, last: null, fresh: true, low: 0, note: ''});
const value = state => state.reading === 'signed' ? signed(state.bits, state.size) : state.bits;
const base = state => state.reading === 'hex' ? 16n : 10n;
// A changed number is no longer the answer of the last sum.
const changed = (state, bits) => ({...state, bits: bits & mask(state.size), fresh: false, last: state.op ? state.last : null, note: ''});

function digit(state, key) {
  const add = BigInt('0x' + key);
  if (add >= base(state)) return state;
  const old = state.fresh ? 0n : value(state), next = old * base(state) + (old < 0n ? -add : add);
  const most = state.reading === 'signed' ? mask(state.size) >> 1n : mask(state.size), least = -(1n << BigInt(state.size - 1));
  if (next > most || next < least) return {...state, note: `One more digit does not fit in ${state.size} bits.`};
  return changed(state, next);
}
function equals(state) {
  if (!state.op) return state;
  const {op, left: a, bits: b, size} = state, answer = work(op, a, b, size);
  if (answer.error) return {...state, note: answer.error, fresh: true};
  return {...state, bits: answer.bits, left: null, op: null, last: {op, a, b, bits: answer.bits}, fresh: true, note: answer.notes.join(' ')};
}
// Keys: 0 to F, the names in OPERATIONS, equals, clear, sign and back.
export function press(state, key) {
  state = {...state, note: ''};
  if (/^[0-9A-F]$/.test(key)) return digit(state, key);
  if (Object.hasOwn(OPERATIONS, key)) {
    // Another operation in place of the one just chosen.
    if (state.op && state.fresh) return {...state, op: key};
    const done = equals(state);
    return done.op ? done : {...done, left: done.bits, op: key, last: null, fresh: true};
  }
  if (key === 'equals') return equals(state);
  if (key === 'clear') return start(state.size, state.reading);
  // A minus sign shows only in the signed reading and leaves hex as it is.
  if (key === 'sign') return changed({...state, reading: state.reading === 'hex' ? 'hex' : 'signed'}, -state.bits);
  if (key === 'back') return changed(state, state.fresh ? 0n : value(state) / base(state));
  return state;
}
export const flip = (state, bit) => changed(state, state.bits ^ 1n << BigInt(bit));
export const read = (state, reading) => ({...state, reading});
export function resize(state, size) {
  // A signed number keeps its value in a larger size. A smaller size keeps the lowest bits.
  const fit = bits => (state.reading === 'signed' ? signed(bits, state.size) : bits) & mask(size);
  const same = bits => state.reading === 'signed' ? signed(fit(bits), size) === signed(bits, state.size) : fit(bits) === bits;
  const lost = !same(state.bits) || state.left !== null && !same(state.left);
  return {...state, size, bits: fit(state.bits), left: state.left === null ? null : fit(state.left), last: null, low: Math.min(state.low, size / 8 - 1),
    note: lost ? `Only the lowest ${size} bits are kept.` : ''};
}

// The line above the numbers: 240 + 16 =
export function sum(state) {
  const {last, op, left, size, reading} = state, tell = bits => READINGS[reading](bits, size);
  if (last) return `${tell(last.a)} ${OPERATIONS[last.op]} ${SHIFTS.includes(last.op) ? number(last.b) : tell(last.b)} =`;
  return op ? `${tell(left)} ${OPERATIONS[op]}` : '';
}

// The last sum on paper, for eight columns: {columns, rows: [{name, kind, cells}], why}.
export function working(state) {
  const {last, low, size, reading} = state;
  if (!last) return null;
  const columns = [7, 6, 5, 4, 3, 2, 1, 0].map(bit => low * 8 + bit), {op, a, b, bits} = last;
  const tell = part => READINGS[reading](part, size), short = part => tell(part).length <= 9;
  const cells = from => columns.map(bit => String(from >> BigInt(bit) & 1n)), rows = [], adds = op === 'add', sums = adds || op === 'sub';
  let why = {
    add: 'A carry comes from the column on its right, where the sum was 2 or 3.',
    sub: 'A borrow comes from the column on its right, where the upper bit was too small.',
    and: 'A result bit is 1 where both bits are 1.',
    or: 'A result bit is 1 where at least one bit is 1.',
    xor: 'A result bit is 1 where the two bits differ.',
  }[op] ?? (b === 0n ? 'The bits move 0 places, so nothing changes.' : `Each bit moves ${b === 1n ? '1 place' : `${b} places`} to the ${op === 'shl' ? 'left' : 'right'}. ` +
    (op === 'sar' ? 'Copies of the leftmost bit fill the empty places.' : 'Zeros fill the empty places.'));
  if (sums) {
    const over = carries(op, a, b, size);
    rows.push({name: adds ? 'Carry' : 'Borrow', kind: 'carry', cells: cells(over).map(cell => cell === '1' ? cell : '')});
    if (over >> BigInt(size) & 1n) why += adds ? ` The carry out of bit ${size - 1} has no place, so it is lost.` : ` Bit ${size - 1} borrows too, but no column is left to borrow from.`;
  }
  rows.push({name: short(a) ? tell(a) : 'First', kind: '', cells: cells(a)});
  if (!SHIFTS.includes(op)) rows.push({name: `${OPERATIONS[op]} ${short(b) ? tell(b) : 'second'}`, kind: '', cells: cells(b)});
  rows.push({name: 'Result', kind: 'result', cells: cells(bits)});
  return {columns, rows, why};
}
