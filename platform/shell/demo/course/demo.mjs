import {mountLessonStart} from '../../src/lesson-start.mjs';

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
// The step to fix has a program of its own, so the text above the steps is one closed line.
mountLessonStart(document.querySelector('[data-first-steps]')).fold(true);
