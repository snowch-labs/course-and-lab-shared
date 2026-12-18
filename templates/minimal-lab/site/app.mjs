const get = id => document.getElementById(id);
const form = document.querySelector('form');
const { sample, guess } = form.elements;
const key = 'text-lab:v1:' + location.pathname;
let previous;
function clearResult() {
  get('result').textContent = '';
  get('breakdown').hidden = true;
  get('bytes').replaceChildren();
  get('roundtrip').textContent = '';
}
function restore(state) {
  sample.value = state.text;
  get('challenge').hidden = state.text !== 'A🙂';
  guess.value = state.prediction;
  document.documentElement.classList.toggle('dark', state.dark);
  get('theme').setAttribute('aria-pressed', String(state.dark));
  clearResult();
}
function snapshot() {
  return { text: sample.value, prediction: guess.value,
    dark: document.documentElement.classList.contains('dark') };
}
function unavailable() {
  get('save').textContent = 'Storage unavailable. Copy your work before leaving.';
}
function save() {
  try {
    localStorage.setItem(key, JSON.stringify(snapshot()));
    get('save').textContent = 'Saved in this browser.';
  } catch { unavailable(); }
}
try {
  const stored = JSON.parse(localStorage.getItem(key));
  if (stored) restore(stored);
} catch { unavailable(); }
get('theme').onclick = () => {
  const dark = document.documentElement.classList.toggle('dark');
  get('theme').setAttribute('aria-pressed', String(dark));
  save();
};
form.oninput = () => {
  clearResult();
  get('challenge').hidden = sample.value !== 'A🙂';
  get('undo').hidden = true;
  save();
};
for (const button of document.querySelectorAll('[data-text]')) {
  button.onclick = () => {
    sample.value = button.dataset.text;
    if (sample.value === 'A🙂') guess.value = '';
    form.oninput();
    guess.focus();
    guess.select();
  };
}
form.onsubmit = event => {
  event.preventDefault();
  const bytes = new TextEncoder().encode(sample.value);
  const boxes = get('bytes');
  boxes.replaceChildren();
  for (const byte of bytes) {
    const box = document.createElement('div');
    const digits = document.createElement('strong');
    digits.textContent = byte.toString(16).padStart(2, '0').toUpperCase();
    box.append(digits, byte.toString(2).padStart(8, '0'));
    boxes.append(box);
  }
  get('roundtrip').textContent = 'Decoded back to text → ' + new TextDecoder('utf-8', {ignoreBOM:true}).decode(bytes);
  get('breakdown').hidden = false;
  const hex = Array.from(bytes, b => b.toString(16).padStart(2, '0')).join(' ').toUpperCase();
  const hint = new Map([
    ['A🙂', 'A uses 1 byte and 🙂 uses 4. That’s 1 byte over the four-byte limit.'],
    ['é', 'One visible letter can take two bytes.'],
    ['e\u0301', 'The e takes one byte and the combining accent takes two.']
  ]).get(sample.value);
  const feedback = bytes.length === guess.valueAsNumber ? 'Correct.' :
    (hint || 'Count each pair of digits as one byte.') + ' Please try again.';
  get('result').textContent = `${feedback} UTF-8 uses ${bytes.length} byte${bytes.length === 1 ? '' : 's'} (${hex}).`;
};
get('reset').onclick = () => {
  if (get('undo').hidden) previous = snapshot();
  restore({ ...snapshot(), text: 'A', prediction: '' });
  get('undo').hidden = false;
  sample.focus();
  save();
};
get('undo').onclick = () => {
  restore({ ...previous, dark: snapshot().dark });
  get('undo').hidden = true;
  sample.focus();
  save();
};
