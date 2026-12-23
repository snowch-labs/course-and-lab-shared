# One style for every course

A proposal for the owner. Nothing here is in force and no course has changed.
The owner has decided one point: C Foundry's cards are the home page of both courses.

Today each course has its own style sheet: 28 kB in C Foundry and 18 kB in the
RISC-V course. Both style the same parts, with other names and other values. So
the pages drift apart, and each new course would add a third version.

## What is shared

A new sheet, `course-parts.css` in `platform/shell/src`, holds everything that
every course has. The first draft is
[`platform/experiments/course-style/course-parts.css`](../../platform/experiments/course-style/course-parts.css), 14 kB:

- the colours, light and dark, the type sizes and the spacing
- the page frame, the home page and the chapter page
- the four lesson steps, the choices of a guess, the answer and hint boxes
- the code block, the editor with line numbers, Output and the wanted output

A course sets its name, its mark and its accent colour, light and dark. The
accent comes with the colour of the text on it. Both courses may keep today's accent.

A course's own sheet holds only the parts that it alone has. For the RISC-V course
these are the registers, the memory table, the loop view, the marker on the next line
and the playground. For C Foundry little is left.
The draft does not yet cover its notes while a step waits for a run, or its tables.

The colour names are the ones that the shell reads: `--page` is the background of the
page and `--paper` is the background of a card. The RISC-V course uses these two names
the other way round today, so its Settings panel gets the wrong one of the two.
Two line colours replace one: `--line` for the edge of a control and `--soft` for a
card or a rule. C Foundry's line has a contrast of 1.8 to 1 on a card, and the edge of a
control needs 3 to 1. The RISC-V line has 3.5 to 1, so it becomes `--line`.

## The markup that courses must share

The class names are the interface. Each is one part, and the draft sheet lists them all.

| Page | Shared names |
|---|---|
| Every page | `site-header`, `brand`, `header-actions`, `place`, `pager`, `source-details`, `button`, `primary`, `notice`, `lead` |
| Home | `home-main`, `home-facts`, `home-next`, `home-meter`, `home-chapters`, `home-chapter`, `home-soon`, `home-label` |
| Home and chapter | `lessons` with, in each row, `tick`, `n`, `what`, `name`, `objective`, `state` |
| Lesson | `lesson-form is-steps`, `steps`, `step`, `step-title`, `step-body` and the other step names, which both courses use already |
| Parts of a lesson | `lesson-question`, `lesson-choices`, `lesson-choice`, `lesson-letter`, `lesson-out`, `lesson-feedback`, `lesson-problem`, `wanted-output`, `editor`, `numbers`, `code-block`, `output`, `takeaway`, `lesson-done` |

C Foundry's `pilot-` names go. Its scripts find some parts by class, so a name and
the script that uses it change together.

The script of the steps should be shared too. The RISC-V copy was made from C Foundry's
and says so. That is a step of its own, after both courses have the same markup. Then a
fault can be traced to the style or to the script, not to both.

## Every difference, and which one to keep

"C" is C Foundry and "RV" is the RISC-V course.

| Where | C | RV | Keep | Why, for the learner |
|---|---|---|---|---|
| **Every page** | | | | |
| Name and mark | Larger, tight letters | Smaller | RV | It leaves room for the controls on a phone. |
| Header height | 0.6rem padding | 0.4rem | RV | More of the lesson is in view. |
| Runtime button | Every page | Pages that run programs | RV | A page with nothing to run needs no control for it. |
| Manuals button | Yes | No | Where a course has manuals | It is content, not style. |
| Row of chapter links under the header, wide screens | Yes | No | RV | Contents already lists the chapters. |
| Buttons | 44 to 48 px high | 48 px | RV | Easier to tap. |
| Edge of a control | Pale | Dark | RV | A weak edge is hard to see. |
| Previous and next | Two lines | One line, "Next: 1.3 …" | RV | It reads as one sentence, also aloud. |
| **Home** | | | | |
| Contents | Cards, two columns on a tablet | Full-width rows | C (decided) | The whole course fits in fewer screens. |
| Place of the cards | In rows, with a gap under a short card | | Each card straight under the one above | A long chapter leaves no large empty space. See below. |
| Number of lessons | "12 short lessons so far" | None | Both: "10 short lessons and 2 tasks so far" | It says how long the course is. The build counts, so it stays right. |
| Chapter title | Plain text | Underlined link | RV | The learner can see that it opens. |
| Lesson descriptions | No | Yes | C | They make the list twice as long. The chapter page has them. |
| Optional pages of a chapter | None | Under each chapter | On the chapter page | The home page shows the main way through. |
| Main heading | Up to 2.7rem | Up to 2.3rem | C | The first page needs one clear start. |
| Space above the heading | 1.5rem | Little | C | The heading stands apart from the header. |
| "Contents" heading | 1.02rem | 1.2rem | RV | Headings are how a learner scans a page. |
| "START", "CHAPTER 1" | Capitals | "Start", "Chapter 1" | RV | Words in capitals are slower to read. |
| Facts under the lead | Dark edge | Pale edge | RV | They are not buttons and must not look so. |
| Chapter summary | Muted, small | Full ink | C, a little larger | The title comes first. |
| Lesson number | On the first line of the title | In the middle of the row | RV | The circle, number and title line up. |
| Progress | Bar and words | Words | C | A bar shows at a glance how far the learner is. |
| Next chapter | Dashed card | One sentence | C | It has its place in the order. |
| "What you will learn", playground | None | Yes | Where a course has them, below Contents | They are content. |
| **Chapter page** | | | | |
| Lessons | Linked title, paragraph below | Row with circle, number, title and description | RV | Same row as at home, and the whole row can be tapped. |
| Main heading | Up to 4rem | Up to 2.3rem | RV | On a phone a 4rem heading fills the screen. |
| Link back to Contents | No | Yes | RV | There is a way up. |
| Notice above the heading | Yes | No | RV | The page starts with what it is about. |
| "Start with 1.1" and the count | Yes | No | RV | The circles show it, and the card at home continues. |
| Versions and manuals | Above the lessons | None | C, below the lessons | It is for looking up, not for starting. |
| **Lesson** | | | | |
| Place line | Dot between the parts | Space | RV | Less to read out. |
| Intro text | Full width | Up to 44rem | RV | Long lines are hard to follow. |
| Line numbers in the editor | No | Yes | RV | Questions and compiler errors name lines. |
| Size of the code | 13 to 14 px | 16 px, less when a line would not fit | RV | It is easier to read, and a phone does not zoom in on a tap. |
| Height of the editor | The learner can drag it | As tall as the program | RV | Nothing is hidden, and there is no small corner to drag. |
| Output inside a choice | In a box, on its own lines | Plain | C | Line breaks are part of the answer. |
| Choices | Text at the top | Text in the middle | C | With two or more lines the circle stays at the first. |
| Letters A, B, C | In every choice but one, lesson 1.2 | Yes, in a column of their own | RV, in every choice | The row of the closed step says "Your guess: A", so the learner must find A in the list. |
| Line asked about | Named in the question | Also shown | RV, when the question is about one line | The learner need not scroll back. |
| Wanted result of a fix | In the sentence | A list | A block for output (CDG-137), a list for values | It can be compared with Output line by line. |
| Answer to a guess | First words on their own line | In the text | C | "Yes" or "No" is seen first. |
| "Remember" or "Takeaway" | "Takeaway:" | "Remember:" | RV | The plainer word. |
| Main colour on "Skip the guess" | No | Yes | C | The guess is the main thing to do. |
| "Source and licences" beside Run | Soon | Soon | Both | Already decided. |

The pictures show C Foundry 1.2 with letters and a wanted-output block, which its live page does not have.

Lesson 1.2 of C Foundry saves the words Yes and No as the guess. Those saved values stay,
so that a saved guess still fits. The page shows the letter that belongs to the value,
also in the row of the closed step and in the answer.

**The cards on a tablet.** Chapters 1 and 3 are on the left, 2 and 4 on the right, and each
card is straight under the one above it. The page keeps the order 1, 2, 3, 4, so the Tab key
and a screen reader go through them in that order. No card starts higher on the page than
the chapter before it. A trial of 600 made-up courses, with 1 to 10 chapters of any length and
three widths, found no exception. To keep that order, a gap stays when a short chapter follows
a very long one. The style sheet does this alone, without a script.

## The check that keeps it so

A script beside the sheet reads a course's own sheet and its built pages. It fails when:

1. the own sheet names a shared class or a plain element such as `h1` or `button`.
   A part of a course's own may stand inside a shared part, never the other way round.
2. the own sheet holds a colour as a value, other than the accent and its text colour.
   Own parts use the shared names. A colour that a course truly needs is added to the shared sheet.
3. a page has a `<style>` block, a `style` attribute that sets a look, or a class that neither sheet knows.
4. the accent has less contrast than 4.5 to 1, on the page, on a card, or under its text, light or dark.
5. the course's copy of the shared sheet differs from the version that it pins.

A trial count of points 1 and 2 on today's sheets: 166 of C Foundry's 315 rules and 119 of
the RISC-V course's 218 rules name a shared class. They hold 35 and 47 colour values.
All of these go when the course moves. The script itself is not written.
A check cannot see whether a page looks right, so the pictures stay part of each review.

## The order

Each step is its own pull request, with pictures before and after. Each can be undone alone.

1. Shared: the sheet, a demo page with every part, and the check. No course changes.
2. RISC-V course: colours and page frame, then home and chapter pages, then lessons. It goes
   first because it is closest to the draft and has no copy saved for offline use.
3. C Foundry, in the same three parts, after the chapters that are open for review are merged. Otherwise
   each of them would have to be rewritten. Test that a copy saved for offline use gets its
   pages and its style sheet from the same release.
4. The check goes into each course's CI when that course has moved.
5. The script of the steps moves to shared, one course at a time.

Saved work does not change. The steps above keep each lesson's address, its `data-lesson`
name, the storage keys, the values of the choices and the text of the programs. A test
in each course opens a record saved by the live version and finds the same program, guess, step and done mark.

## Not tested

The pictures come from Chrome, with today's pages rewritten to the shared markup. At
320, 390, 820 and 1440 px no page scrolls sideways when it opens. Firefox, Safari, a
real phone, print, a screen reader and very large text are not tested. Neither are the pages
after a run, a wrong answer or a finished lesson.
