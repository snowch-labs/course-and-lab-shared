// What the lesson script of a course does for these pages: from 48rem the program and its
// run stand on the left, beside the steps. On a phone they stand in the open step.
const wide = matchMedia('(min-width: 48rem)');
for (const form of document.querySelectorAll('[data-form]')) {
  const parts = [...form.querySelectorAll('[data-bench]>*')], slot = form.querySelector('[data-bench]'), bench = form.querySelector('.steps-bench');
  if (!slot) continue;
  const place = () => {
    form.classList.toggle('is-wide', wide.matches);
    (wide.matches ? bench : slot).append(...parts);
  };
  wide.addEventListener('change', place);
  place();
}
// A course's script puts a mark at its line: 24 pixels for each line above it.
[4, 5, 6].forEach((line, i) => { const mark = document.querySelectorAll('.marker')[i]; if (mark) mark.style.top = `calc(.6rem + ${(line - 1) * 24}px)`; });
