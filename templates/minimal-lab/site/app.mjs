const get = id => document.getElementById(id);
const form = document.querySelector('form');
const { sample, guess } = form.elements;
const key = 'text-lab:v1:' + location.pathname;
let previous;
function restore(state) {
  sample.value = state.text;
  guess.value = state.prediction;
  document.documentElement.classList.toggle('dark', state.dark);
  get('theme').setAttribute('aria-pressed', String(state.dark));
  get('result').textContent = '';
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
  get('result').textContent = '';
  get('undo').hidden = true;
  save();
};
form.onsubmit = event => {
  event.preventDefault();
  const bytes = new TextEncoder().encode(sample.value);
  const hex = Array.from(bytes, b => b.toString(16).padStart(2, '0')).join(' ').toUpperCase();
  const feedback = bytes.length === guess.valueAsNumber ? 'Correct.' : 'Count each pair of digits as one byte and try again.';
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
