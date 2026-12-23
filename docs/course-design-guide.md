# Shared course and lab quality guide

[Design a lesson](course-design-guide.md#teach-as-simply-as-possible) ·
[Review a lesson](learning-review.md) ·
[Check the controls](course-design-guide.md#interactive-experiments)

This is the common teaching, content and interaction standard for the courses
and interactive labs. Apply it to new material and when reviewing existing
pages. Each course should retain its own subject-specific curriculum,
prerequisites, examples, technical contracts, accessibility requirements and
verification evidence. The course guide may refine the shared rules, not
duplicate or weaken them.

## Teach as simply as possible

**Teach each concept as simply as possible without sacrificing accuracy,
learning outcomes or useful capabilities.** Spend the learner's effort on
understanding the subject, not operating the application.

- Start with the smallest meaningful example. Introduce concepts and vocabulary
  in prerequisite order, before asking the learner to use them.
- Make abstract relationships tangible with real values, appropriate worked
  examples and visuals. Add complexity only where it teaches something new.
- Keep an unbroken beginner path. Do not recommend jumping forward to a
  challenge that requires untaught concepts. Keep the outline freely navigable
  for experienced learners and make relevant advanced investigations optional.
- Progress from worked examples to guided experiments to independent tasks.
  Ask learners to predict, act/run, observe and explain. Where a lesson
  asks for a prediction, do not reveal its answer before the learner has
  had the chance to choose
  ([the lesson form](course-design-guide.md#the-lesson-form)).
- Keep required explanations and actions visible. Reinforce the essential
  concept at the end; do not reteach it with duplicate prose or diagrams.

### Teach specialist concepts and tools at the point of need

**Expose information, controls and measurements only when they serve the
current learning objective.** A tool's ability to produce information does
not establish its educational value. Before including a diagnostic, metric,
technical detail or additional experiment, identify the learning question it
answers, the prerequisites needed to interpret it, and the decision or action
it enables.

**Learner readiness is a presentation requirement, not an assumption.**
Judge each explanation against the stated prerequisites and what the learner
has encountered so far, not what an expert author knows. Apply this rule to
shared component copy, labels, tooltips, feedback, error messages and opened
disclosures as well as the main lesson text.

- Ask: can the learner interpret this information now, and does it help them
  predict, act, observe or explain the current activity? If it is essential
  but unfamiliar, teach the smallest necessary prerequisite before asking
  them to use it.
- If the information is not needed yet, defer it to the point where it
  becomes meaningful. Collapsing it behind a disclosure does not make it
  suitable for a beginner. Offer a clearly labelled reference for experienced
  readers when it has independent value, without making it required reading.
- Preserve complete editable examples and inspectable support code. If a
  runnable example includes untaught constructs, identify the part the
  learner needs to understand or change now and what they are not expected
  to understand yet. Do not replace real behaviour with unexplained magic.
- Keep necessary limitations, correctness and recovery information visible
  in terms the learner can understand. For example, an introductory
  hardware lab can explain that building creates a file, loading it runs the
  board, and the expected output is a message or named result. Defer
  startup code, target-specific syntax and calling conventions until those
  mechanisms are taught.

- Keep routine experiment feedback focused on the learner's prediction, the
  actual result, meaningful differences and their interpretation. For example,
  when teaching how work is assigned to array elements, identify an unwritten
  element and its expected and observed values rather than listing execution
  metadata. Avoid repeating instructions to run or inspect results when the
  primary action already makes that clear.
- Distinguish evidence needed to learn the current concept from information
  useful to diagnose, optimise or investigate the implementation. Do not
  introduce execution traces, compiler internals, resource statistics, timing
  measurements or profiler output merely because the platform exposes them.
- Move specialist teaching and its tools to the lesson or chapter where they
  become relevant: for example, compiler stages and first-run behaviour in a
  compilation lesson, resource allocation and transfers in a memory lesson,
  execution traces in a debugging lesson, and timing and utilisation in a
  performance lesson. The exact placement depends on the course's objectives
  and prerequisite sequence.
- An independently optional activity should still reinforce the current
  objective or provide a necessary capability. Preserve advanced
  investigation in its appropriate destination without sending beginners
  away from the required learning path.
- Keep limitations necessary to interpret the evidence visible where that
  evidence is used. For instance, functional execution or browser elapsed time
  does not demonstrate physical hardware scheduling or performance. Relocate
  unnecessary measurements together with their associated definitions and
  caveats; do not retain misleading claims or remove actionable errors,
  correctness feedback or recovery controls.

For each relocation, record the original item, the reason it distracts from
the current objective, its destination and the teaching or capability
preserved there. Verify that the original lesson remains independently
completable and that the destination teaches the material with the necessary
context and evidence. If no destination exists, identify the curriculum gap
rather than silently discarding the content.

**Every sentence earns its place**

The owner approved these rules on 2026-12-23.

- Ask of each sentence: what does the learner do, notice or understand now
  because of this sentence? If the answer is nothing, delete the sentence.
- Names, versions, settings and full forms of abbreviations wait until the
  learner needs them. Then a few words are enough.
- The full form of an instruction or function name stays where the learner
  first meets the name, and says how the name fits what it does.
- Do not mention a choice in Settings inside a lesson, unless the lesson is
  about this choice or the learner is stuck without it.
- A review of a lesson lists the sentences that fail this test. "None" is an
  answer. Silence is not.

Source, licence and safety notes stay.

**Example.** The first lesson of a C course said: "This page builds with GCC,
short for GNU Compiler Collection, unless you choose TinyCC in Settings." The
learner does nothing with that sentence there, so it goes. This one stays,
where an assembly course first uses `ecall`: "`ecall` is short for environment
call. The environment is the system around the program." It ties the short name
to what the instruction does.

### Keep the learner tax of each lesson low

**Learner tax** is everything a lesson asks the learner to hold in mind
or do that is not the idea being taught. That includes new terms they
must keep in memory, setup to follow, a second concept competing for
attention, extra cases to work through and long passages to read before
the first action. Every lesson charges some tax. Keep it as low as the
idea allows, so that the learner spends their effort on that one idea.

- **One idea per lesson.** State the lesson's objective in one sentence
  without "and". If the sentence needs "and" to join two ideas that the
  learner could understand separately, split the lesson. Do not split an
  idea whose parts only make sense together.
- **Begin from the gap the previous lesson left.** Open by naming the
  limitation or question the learner has just met, then introduce the one
  new idea that resolves it. For example: "The previous lesson left
  `out[2]` unwritten when the launch ran out of threads. A loop removes
  that limit." Use the next lesson for the next gap.
- **Bring in vocabulary when the current task needs it.** Define a term in
  the lesson whose experiment needs it, not earlier in case it is useful
  later. For example, introduce blocks when a thread has to locate its
  element, and warps only when the learner compares groups of memory
  accesses.
- **One core loop.** The required path should be one cycle of predict,
  run, explain and fix on one prepared example: at most one prediction,
  which is optional, and one checked fix step
  ([the lesson form](course-design-guide.md#the-lesson-form)).
  Make further cases, variations and diagnostics optional, or move them
  to the lesson they serve.
- **Short reading before the first action.** Learners should reach the
  runnable example after a few short paragraphs. In
  [the lesson form](course-design-guide.md#the-lesson-form) that is at most
  two. Explain each part of the
  code next to the part it describes. Do not front-load background the
  learner cannot use until later.
- **Keep the simple form once a later idea generalises it.** When a lesson
  introduces a more general technique, later lessons may return to the
  simpler form so that each new idea stands alone. Say so explicitly, so
  the learner knows the general technique has not been abandoned.
- **Review lessons that are much longer than their neighbours.** If a
  lesson is much longer, has more steps, or introduces more new terms than
  the lessons around it, review it for a second idea to split out. This is
  a review prompt, not a fixed word or step limit. Some ideas
  legitimately need more room, and padding or cutting text to reach a
  number does not lower the tax.

**One lesson per page.** A chapter's lessons all on one long page
overwhelm the learner. They must scroll past other lessons, keep their
place and judge how much is left. All of that is learner tax. The owner
decided on 2026-12-21 that every course shows one lesson per page. This
is a design rule about what is on screen, not a word or length limit.

- **One lesson on screen at a time.** A learner never scrolls past other
  lessons to reach theirs. Each lesson has its own address, so a link,
  back and forward, and a reload land on the same lesson.
- **The chapter page lists its lessons.** Where a course groups lessons
  into chapters, the chapter page is a short list of the chapter's
  lessons, each with a one-line objective and a done mark. It does not
  hold the lessons themselves.
- **Each lesson shows where it sits.** Show the chapter and the lesson's
  place in it, such as "Lesson 2 of 5", with links to the previous and
  next lessons. The last lesson leads to the chapter task, or to the
  next chapter.
- **Moving between lessons keeps everything.** A lesson change never
  restarts the runtime and never loses the learner's work or progress.
  A course that runs learner code keeps one document and swaps only the
  lesson content, as the
  [shared environment design](shared-environment-design.md#why-the-environment-survives-a-lesson-change)
  describes. One lesson per page does not mean one document per lesson.
  Leaving a lesson while the runtime starts must not stop it, from any
  page, the home page included. Until the shared shell can cancel a
  single build, two known limits remain: leaving a lesson while a build
  is running, or while a program is running, may stop the runtime. These
  are limits to remove, not permissions. Work and progress must still be
  kept in both cases. One exception: a course whose runtime
  [starts fast on a phone](shared-environment-design.md#exception-a-runtime-that-starts-fast-on-a-phone)
  may start a fresh machine on each lesson page, within the limits given
  there. It keeps work and progress all the same.
- **Each lesson opens from a plain link.** A lesson's address is an
  ordinary link, so it opens in a new tab and from the saved offline
  copy, as well as by the course's own navigation.
- **Move focus and announce the change.** On a lesson change, move focus
  to the new lesson's heading and announce the change to screen readers,
  for example by updating the page title and naming the lesson in a
  polite live region.

<a id="cuda-python-example"></a>

**Example — the opening lessons of CUDA Python Lab.** The first four
lessons in `src/course.mjs` each add one idea to the same small program.

1. *Write your first GPU value*: one thread writes one value, and the CPU
   copies it back.
2. *What happens at the first launch?*: the same kernel is reused. The
   lesson looks only at what happens the first time it runs.
3. *One thread, one element*: several threads each own one array index.
   Threads past the end of the array do nothing.
4. *Grid-stride loops*: one loop lets a single launch cover any array
   length.

Each lesson opens from the gap the previous one left. For example, the
grid-stride lesson begins with the element the previous lesson left
unwritten. It also says that later lessons return to the simpler
one-element form "so each new idea stands alone". Terms arrive with the
task that needs them: blocks when a thread must locate its element, and
warps only in later lessons that compare memory accesses. Each lesson's
required path is one predict, run, change and explain loop with about
three short exercise steps. The lesson text runs about 150–320 words, not
counting code. These figures describe one course, not a target for others.

Lowering the tax must not cost accuracy, the complete runnable program,
necessary caveats, accessibility or recovery. When you split a lesson,
apply the preservation map in the simplification audit below. Check that
each resulting lesson can be completed on its own in prerequisite order.

### Name the surprises a lesson's own wording invites

A lesson can be accurate, low in learner tax and well sequenced, and
still lead the learner to a wrong prediction. Review each lesson with one
question: *what would a reasonable learner predict here that turns out to
be wrong?* Look in particular for:

- **A pattern with a missing member.** A list implies a counterpart that
  does not exist. For example, `INT_MIN`, `INT_MAX` and `UINT_MAX` suggest
  a `UINT_MIN`, but there is none: the unsigned minimum is 0.
- **A type or conversion the learner cannot see.** The example only works
  because of a type that is not visible in the text. For example, `0 - 1`
  is `int` arithmetic and gives -1; only `0u - 1u`, or an `unsigned int`
  variable, wraps to `UINT_MAX`. If `printf("%u", 0 - 1)` prints
  4294967295, that is the mismatched format misreading -1, not a wrap.
- **Behaviour that works in a quick test but is not guaranteed.**
  Undefined, unspecified or platform-dependent behaviour that looks fine
  when run once. For example, signed overflow usually appears to wrap, yet
  a compiler may treat `x + 1 > x` as always true.
- **The natural next step that is wrong.** The code a learner would write
  straight after reading the lesson. For example, after "check before
  calculating", testing `sum < a` after the addition: that works for
  unsigned values, but for `int` the overflow has already happened.
- **Asymmetric edges.** Limits, off-by-one, empty and zero cases that
  break an apparent symmetry. For example, `INT_MIN` is one further from
  zero than `INT_MAX`, so `-INT_MIN` overflows.

Handle each surprise you find in one of three ways:

1. **If the text is wrong, fix it.** An example that is wrong as written
   is a defect, not a surprise to explain.
2. **If the surprise is central to the lesson's idea, state it.** Use one
   line and a concrete example the learner can run or change.
3. **If it is a separate idea, move it.** Put it in the practice or the
   lesson it belongs to, following the one-idea rule, and say where it is
   covered.

Address the surprises the lesson's own examples and wording invite. Do
not try to pre-empt every possible misconception: a lesson that answers
every question nobody asked raises the learner tax it was meant to lower.

## Simplification audit

A review must investigate simpler alternatives, not just polish existing
components. Walk the entire rendered learner journey, including optional
content, results, errors, stale states, and recovery.

For each heading, sentence, diagram, statistic, label, control, screen and
disclosure, ask:

1. What unique learning or functional value does this element add?
2. What would be lost if it were removed, combined, shortened or moved to
   relevant optional detail?
3. What simpler arrangement would deliver the same value without forcing
   additional navigation, memory or configuration work?

For each line or block in the starter, ask what it helps the learner predict,
change or observe. Remove code that serves none of those purposes and is
unnecessary to run the example. Keep required setup and cleanup visible in the
starter and label each block with a short comment explaining its purpose.

Apply the same test to what learners see when they run or step through
the example. For each panel, row, value and required click, ask which
prediction it helps them check. Show the result once, where they act, and
keep it available long enough to compare. For example, when one source line
expands into two instructions, show those steps and the value each produces.
Keep the exit code visible in the editor without requiring learners to step
through it. Check the display again after an edit. It must reflect the
current run, and errors must remain visible.

Classify each item as **keep, simplify, combine, make optional, relocate, or remove**.
Avoid competing workflows for the same purpose; use one identifiable action
or entry point where possible. Do not create a second workflow just to
replace an awkward control. Preserve necessary concepts, limitations,
accessibility, full editable examples, real evidence, learner control, useful
optional exploration and data preservation/recovery. Do not expose operational
implementation details as routine learning steps. A safeguard may need
simpler presentation, not removal.

Record a **preservation map**: original item; unique value; disposition;
replacement/location of retained teaching or capability; evidence that the
simpler path still works. Compare competing headings/actions, mandatory
configuration, scroll distance and backtracking, focus, and the proximity of
the question, action and evidence. Fewer words or clicks alone do not establish
a better learning experience.

### Navigation and configuration impose a mental-model cost

Every menu, dropdown, hidden section, alternate task selector and change of
view requires the learner to build and maintain an additional mental model:
what choices exist, what is hidden, where they are, what state is selected,
how to reach the next action and how to return to the result. That effort
competes with learning the subject. Assess the *reasoning and memory burden*,
not merely the number of clicks or the visual compactness of a closed control.

Keep the required path linear, visible and self-explanatory. Prefer direct
selection of represented objects and a small number of visible meaningful
actions when choosing is part of the concept. Do not introduce a dropdown,
nested disclosure or alternate navigation scheme simply to organise a short
sequence. Use a menu when the choice itself genuinely matters and a disclosure
when its contents are independently optional, not essential instructions,
controls or evidence. Give optional sections specific benefit-oriented labels
and keep a single way to perform or recover an action.

**Avoid learner tax: do not turn instructions into interactive controls
unless the interaction itself adds learning value or provides an essential
capability.** A short sequence of actions belongs in a visible numbered list;
use bullets for independent suggestions. For example, if learners only need
to run a starter, edit one value and run again, list those steps beside the
existing editor and Run control. Do not make them open a section, select an
instruction from a dropdown and press an extra button to reach the same
editable code.

The owner approved one exception on 2026-12-23: the buttons that open the
[four steps of a lesson](course-design-guide.md#the-lesson-form). They keep the
learner from moving up and down a long page. Inside a step, the actions are
still a visible list, and no further button only shows the next instruction.

For every proposed instructional control, ask whether replacing it with a
sentence or a short list would preserve the learning outcome and necessary
functionality. Prefer the simpler alternative when it does. Keep controls
when they enable meaningful exploration, execute an action the learner needs,
provide accessible operation, or protect and recover learner work. Measure
learner tax across the full journey, including choices, navigation, waiting,
remembering state and returning to evidence.

Treat optional content as part of the complexity budget. A disclosure is not a
reason to keep a duplicate workflow, redundant summary or weak exercise. Ask
whether the opened content teaches a distinct idea or provides a necessary
capability; if not, remove or combine it. Prefer a single meaningful transfer
question or small follow-up experiment over multiple checks that ask the
learner to restate the same answer. Put interpretation beside the actual
result; do not repeat the same output in a separate expected-result panel
unless that independent reference serves a different purpose. Preserve
authentic evidence, a way to check understanding and the ability to recover or
explore independently.


### Antipattern: a configuration dashboard instead of a worked example

**Never require learners to configure a visualisation to reconstruct a
predetermined worked example. Present the authored example directly.**
Introduce configuration controls only when independently exploring the
parameters is itself a learning objective or provides a necessary capability
that cannot be delivered more simply.

- If instructions prescribe a sequence of selector values, object selections
  and reveal actions, the author has already chosen the example. Render the
  relevant cases and their relationships directly, preferably side by side
  when comparing them. Ask the learner to reason about the subject, not to
  translate written instructions into an application state.
- Do not make learners manage separate model and executable-program settings
  merely to see the same example. Make a fixed model's identity explicit;
  editable experiments should use the actual source and local evidence.
- A small number of meaningful comparisons or a direct source edit can
  preserve the capability without a dashboard. Retain open-ended exploration
  when it teaches something specific; explain the learning question and
  justify each parameter, keep control and effect together, and make the
  selected state and its scope unmistakable.
- Apply this rule to optional investigations as well as required material.
  Moving a configuration dashboard to another page or disclosure does not
  make it educationally justified. Review the destination's own learning
  purpose and simplify its predetermined cases too; preserve useful advanced
  experiments and tools in the place where they become meaningful.

**Example — grouping memory accesses.** If the instruction says to select a
matrix shape, block coordinates and a lane count, then select particular
lanes and reveal the writes to compare address groups, show that exact
read/write comparison directly. Show a second fixed edge case if it teaches
a different relationship. An independently chosen alignment or stride is
worth a control only when exploring alternative values is the learning
question.

## Clear wording

Follow instructions and learner-facing content sentence by sentence as a
learner, using the stated prerequisites. Include headings, labels, examples,
diagram captions, notebook/export cells, feedback and error messages.

- Distinguish what the page prepares automatically from what the learner must
  do. Identify the actual control or editable location, the exact change,
  when to run or act and what evidence to inspect.
- Verify every requested action is possible. Never ask learners to edit
  read-only setup. Name any disclosure that must first be opened.
- Explain comparisons: identify the cases, what changes and stays fixed,
  units and output fields, and the question the learner should answer.
- Define necessary terms and API arguments before relying on them. Explain
  only the helpers and implementation details relevant to the current task.
- Match claims to the example. Distinguish actual observations, illustrative
  models, assumptions, estimates and production claims; say which conclusions
  need further measurement or evidence.
- Remove repetition, filler and meaningless labels without losing context.
- Flag vague references such as "this", "it" or "the result". Name the thing
  itself wherever the immediate context does not.
- Do not use "them", "they" or "these" for things that only another sentence
  names. Name the things again.
- Say what to decide, which results to compare and what to check. Name the
  missing detail wherever the immediate context does not.
- Make the words of each link name what it opens, so that the link makes
  sense when it is read alone. Screen reader users often move from link to
  link without the text between.
- When words such as "matters", "helps" or "better" appear, ask: for what goal,
  under what conditions, and how would it change the learner's choice?
  If the condition is only hinted at, state it directly. Use the surrounding
  text and add only the missing detail.

**Example — a word that points out of its sentence.** Before: "Lesson 1.4
shows how to read them", as a link after a sentence about the compiler's
error messages. The learner has to look back for what "them" means, and
somebody who hears only the link cannot. After: "Lesson 1.4 shows how to read
the compiler's error messages".

### Inline code names things; blocks show things to run or read

**Use inline code for a single name, and a block for anything the learner
would run, edit or read as a unit.** A command or expression embedded in a
sentence makes the learner work out where the code ends and the prose
resumes. It cannot be copied or run, it wraps unpredictably on a narrow
screen, and punctuation beside it can be mistaken for part of the code.

- Use inline code only for one name that the sentence is about: a command
  name, flag, field, variable, file path or literal value.
- Put every command with arguments, pipeline, assignment, expression and
  piece of output in its own block. As a test, code that contains a space
  or an operator belongs in a block.
- Do not start a sentence with inline code. Do not place punctuation
  directly after inline code where it could be read as part of the code.
  Reword the sentence.
- Use at most about two inline code spans in a sentence. A sentence that
  needs more is describing code that should be shown in a block.
- Give a runnable block the page's run and copy controls where the page has
  a terminal or an editor.
- Keep the question, the code and any catch-up links separate. Show the
  block, ask the question in plain sentences beneath it, and list links on
  their own line.
- Make each block scroll or wrap without clipping at phone width.

**Example — a starting-skills check.** Avoid: "In
`printf 'one\ntwo\n' | wc -l`, what is passed to `wc`?" followed by a row
of links. Prefer the pipeline in its own block, then "What does the pipe
pass to `wc`? How would you save the count?", then a separate line of
catch-up links.

During review, flag inline code that contains a space, pipe, equals sign or
bracket, and any sentence with three or more inline code spans. Where the
course has a build step, enforce the first check there.

### Anchor code explanations to visible source

**Explain an unfamiliar code construct where the relevant source is
visible.** An unanchored code reference forces learners to remember an
unseen or off-screen statement, find it elsewhere and mentally reconnect it
to the explanation. This split attention adds effort unrelated to learning
the subject, even for experienced programmers who are new to the API or
domain.

- Present the concept before its implementation when the concept needs a
  mental model. Let a diagram and its explanation stand on their own using
  the depicted components, relationships, operations and values.
- Introduce unfamiliar syntax, API arguments, variables and implementation
  details alongside the relevant visible source. Explain what the statement
  does and how it implements the concept. Use the smallest sufficient
  excerpt with its necessary context, or place the explanation beside the
  actual editable source; avoid duplicating the whole program merely to
  explain a few lines.
- **Introduce unfamiliar commands, instructions, directives and API names
  by name and purpose.** At their first meaningful use, give the established
  full name or expansion where one exists, and explain in plain language
  what the operation does. Explain the relevant arguments or operands in
  the example; a name on its own is not an explanation. Do not invent an
  expansion for a name that has none. For example, RISC-V `addi` means
  *add immediate*: it adds a constant encoded in the instruction to a
  register value and writes the sum to the destination register. In
  `addi t0, x0, 3`, it adds 3 to zero and stores 3 in t0.
  Do this before asking the learner to predict, execute or modify the
  operation. Apply learner-readiness guidance: incidental constructs
  required for a complete runnable example need not all be taught at once;
  identify which ones matter now and defer the rest.
- Keep the relevant code and its explanation visible together, including
  on narrow and short viewports. Placing an explanation immediately before
  a tall editor is not enough if the relevant lines are still off-screen.
  Prefer a local excerpt or an appropriate source annotation to compulsory
  navigation, stepping, or a second editor.
- Distinguish explanations from experiment instructions. For an edit or
  search task, identify the actual editable location and exact change near
  the action; do not expect a learner to remember instructions from an
  earlier section. Keep the full editable program and ensure any worked
  excerpt is accurate and labelled as fixed if it does not track edits.

**Example — host/device execution.** First explain that the host creates
an array, a separate device copy is modified, and the result is copied back.
Do not follow the architecture diagram with a list explaining unseen
decorators, launch syntax and transfer API calls. Teach those constructs
alongside their source, then ask the learner to run or edit the program.

During review, flag references to code constructs that have not been
introduced or are not visible when explained. Inspect actual reading order
and scrolling at representative viewport sizes. Ask whether the learner can
understand the concept and connect the implementation without having to
hold off-screen code or instructions in memory.

## Concept diagrams

For example, the [Linux lab](https://snowch-labs.github.io/course-and-lab-shared/linux/)
uses nesting to show where a program runs. Each indentation means “runs inside”.

```text
Browser tab
  v64 emulator (WebAssembly)
    Linux (virtual x86-64)
      Bash, GCC and your program
```

Ask which layer runs as WebAssembly. If readers describe GCC as Wasm,
show how the guest executes the x86-64 program they just built.

Flag passages where the learner must build a mental picture from prose.
Look for inputs feeding a process, dependent steps or branches, thresholds
that change outcome classification, and transitions from an individual
result to an aggregate.

Name the question the learner could answer more easily by seeing the
relationship. Use the prerequisites and context. If clearer words solve the
problem, suggest a short edit instead of a diagram.

For each recommended visual:

1. Quote the passage and name the learning question.
2. Specify the parts, relationships, connections and concrete example values,
   units, thresholds or constraints.
3. Specify where it belongs and which sentences it replaces.
4. Keep essential assumptions and caveats visible, including whether the
   picture is illustrative, calculated or based on observed data.

Do not add an overview that nearby material already teaches effectively.
Never represent a calculated model as a recorded execution trace.

### Make components and relationships visible

**A diagram should expose relationships that are difficult to see in code
or prose, not simply reproduce the code or prose in graphical form.** Its
primary purpose is to help learners construct a mental model of the subject.

- Make the significant components and their boundaries recognisable before
  adding implementation details. Use layout, grouping and connections to
  show how the parts relate: containment, ownership, dependencies, direction
  of movement, or changes over time, as relevant to the learning question.
- Use short labels, example values and code excerpts to annotate the
  depicted relationships. Do not let code, long explanations or repeated
  boxes dominate the visual hierarchy or obscure the components and their
  connections. Keep the complete source available separately.
- Distinguish a structural picture (what exists and how parts relate) from
  a procedural sequence (what happens and when). If both matter, preserve
  the structural relationships while showing the relevant progression;
  a list of steps in boxes is not a substitute for an architecture diagram.
- Review the rendered visual before reading its supporting explanation:
  can a learner with the stated prerequisites identify the principal parts,
  trace the important relationships and answer the learning question?
  If the picture requires reading most of the code or mentally reconstructing
  its structure, redesign it or use clearer prose instead.

**Example — host/device execution.** Show the host and device as distinct
parts, with their own memory, the execution location and the direction of
data transfers. Annotate the connections with the relevant copy and launch
operations and concrete values. A vertical sequence of code snippets and
array values may show the order of operations but obscure the architecture
and why modifying device memory leaves the original host array unchanged.

### Static first; contain every justified interactive visualisation

**Rule out interactive visualisations when a static diagram or table
communicates the same concept.** Apply this test using the learner's
prerequisites. For example, experienced programmers do not need to step
through a familiar loop to calculate a short sequence of indices. A fixed
table of thread-to-index relationships can teach the concept without
selection controls, highlighting states, or a navigation legend.

Static is a preference conditional on learning effectiveness, not an end in
itself. Compare the actual rendered alternatives: changing an interactive
diagram into a static one is not a simplification if the structural
relationships become harder to see, repeated states create clutter, or
the learner must reconstruct the mental model from code and prose. Preserve
the useful visual relationships and simplify the interaction when a static
alternative cannot communicate them as clearly.

An exception must justify the additional learner tax: name the relationship
or reasoning process that the interaction teaches more effectively than a
static example. Use direct selection only when exploration itself matters;
use a stepper only when progression itself teaches the concept.

**Every interactive visualisation must have a clear visual boundary
surrounding all of its controls, changing content and feedback.**

- Use one coherent containment box or equivalent unmistakable visual
  boundary, not a series of separate panels that the learner must mentally
  connect. Everything outside that boundary stays unchanged when the
  learner explores the visualisation.
- Keep the relevant control and its observable effect visible together,
  including on narrow or short mobile viewports. A border around several
  screens of content is not containment. Simplify the interaction if the
  learner must scroll or hunt for what changed.
- Never silently alter editable code, change the selected experiment, or
  update results elsewhere as a side effect of exploring a visualisation.
  Keep fixed worked examples visibly labelled and independent of later
  source edits. Put evidence from the learner's actual run beside its
  output, not in a model that changes silently higher up the page.
- Keep the accessible labels, focus and local feedback within the same
  meaningful interaction. Do not require interpreting a legend of UI
  states when the relationship can be shown directly.

For each exception, record its learning justification and the visual
boundary, list the elements that can change, and inspect action and effect
together in mobile, tablet and desktop layouts (including short viewports
and reflow/zoom). Exercise every meaningful state with touch and keyboard.
Verify that surrounding lesson content and editable work remain unchanged
and that focus and scroll stay local. If these conditions cannot be met,
redesign the interaction to satisfy them or find a static worked example that
preserves the relevant components, relationships and learning outcome.

For connector diagrams check actual rendered strokes/heads, intended endpoints
or shared junctions, label and object clearance, crossings and clipping in all
relevant states. Where appropriate use deterministic geometry checks together
with screenshot inspection (not just page-overflow metrics). Include text
alternatives and accessible ways to explore meaningful relationships.

## Interactive experiments

- Provide complete, editable examples with realistic setup and result
  handling. Match worked excerpts, prompts and evidence to current source and
  selected case, or label them explicitly as fixed examples.
- Keep question, relevant code, controls, prediction, Run/action and result
  close together. Avoid making learners scroll back to change one parameter
  after observing a result. Preserve the entire program and local code
  scrolling/reveal where useful.
- Give one primary execution action whose label matches the instructions.
  Choosing a configuration or preparing code is not execution. Show what
  changes, whether previous output is stale, and what the learner must do next.
- Use named, small purpose-driven experiments rather than a required menu
  of settings. Change one variable at a time where practical. Offer more
  flexible settings only when the learner can benefit from exploring them.
- Separate a run failure, a comparison against a reference result, and
  feedback on the learner's reasoning. A successful intentional edit need
  not match a starter reference. Do not infer correctness of execution
  merely from a matching value, nor represent previous output as current.
- Preserve code, predictions, case and completion state through navigation.
  Keep the last output too, but on a later visit show it only as the
  [lesson form](course-design-guide.md#the-lesson-form) allows.
  Make deliberate preparation/replacement reversible, warn about affected
  work, and retain recovery/export when persistence fails or versions
  conflict. Consolidate duplicate recovery entry points without dropping
  review or confirmation safeguards.
- If optional native/external execution or advanced tools are offered, explain
  prerequisites, what is actually measured and what remains unverified.
  Do not make them required to complete an otherwise self-contained lesson.

### The lesson form

**Guess, run, see why, then fix one fault.** The owner decided on
2026-12-21 how a lesson that runs code asks its question and how it ends.
On 2026-12-22, after using a lesson on a phone, the owner chose a form in
four steps. One long page had made learners jump up and down between the
question, the code and the result. On 2026-12-23 the owner approved the
rules for the four steps, for repeating a lesson and for programs that ask
for input.

- **Four steps.** The steps are: read the program and guess, run it, what
  happened, and fix a program and check it. One step is open. The others
  are rows with a title and, when finished, their result. Without scripts,
  and on paper, all four are open in this order. A chapter task or an
  optional practice page may have a form of its own.
- **One main button.** At most one button stands out at a time, and it does
  what is needed next. The text names only what is in view.
- **Nothing is locked.** The learner can open any step at any time. No step
  opens or closes by itself: a Next button waits for the learner. A step
  opened early says what it needs first, and its main button leads there.
- **At most one prediction.** A lesson asks at most one prediction. Put
  it where a beginner is likely to be wrong (see "Name the surprises a
  lesson's own wording invites" above).
- **Little to read first.** Before the choices the learner reads the
  program, the question and at most two short things more. Two short
  paragraphs are two things, and so are a paragraph and a note. The rest
  comes after the run.
- **Choose, do not type.** The learner answers by choosing one of two to
  four choices. A choice that is output is shown as output, in a small
  output block. Ask for a typed answer only when it is one word or one
  number that the lesson checks.
- **Every wrong choice is a real mistake.** Each wrong choice is a
  mistake that real beginners make, and the author can name it. If there
  is no such mistake, the lesson has no prediction.
- **Ask only what is in doubt.** The question asks only the part in
  doubt and names the line it is about.
- **The prediction is optional.** It never blocks the run. With no choice
  made, the button that goes on says "Skip the guess". The button opens the
  next step and does not run the program, so it does not name the run. It
  need not stand out, because the choice comes first.
- **Code before the question.** At every width the program comes before
  the question about it. On wide screens the program stays in view
  beside the steps. The program for a prediction fits on one phone
  screen.
- **Mark the choice after the run.** When the run has shown the answer,
  the lesson marks the choice and gives one or two sentences of why. This is
  the step called what happened. If the learner changed the program first,
  the lesson says that the question is about the program as given, and
  offers to bring it back. Where only one step shows at a time, as on a
  phone, the finished step's row and the result repeat the whole choice, for example "Your guess: 3.5 1". A letter alone makes the
  learner remember what it stood for.
- **No earlier output before this visit's run.** Output from an earlier
  visit stays hidden until the learner has run the program on this visit
  or has answered the prediction. The lesson still keeps that output,
  with the learner's code and choice.
- **End with a program to fix.** A lesson that runs code ends with a
  checked fix step. The editor then holds a program with one fault, with a
  short statement of what it should do. The fault tests this
  lesson's idea and uses nothing a later lesson teaches. The lesson
  checks the result and says when it is fixed. A wrong attempt gets a hint,
  not the answer. After three wrong tries the learner can
  [ask for the answer](course-design-guide.md#the-answer-after-three-wrong-tries).
- **The example is not the answer.** The learner can look at the example
  while fixing. So the program to fix is a different program, and copying the
  example, or any one of its lines, does not fix it. The course has a test
  for this. In every lesson it tries the whole example, and each line of the
  example in place of each line of the program to fix.
- **Show why a build failed.** When the program does not build, the reason
  is in view beside the code: a hint, or the tool's first error and its line.
  The learner does not have to look for it further down the page.
- **The fix step marks the lesson done.** Passing it marks the lesson
  done (see "When a lesson is done" under
  [the home page](course-design-guide.md#the-home-page)).
- **Accessible by default.** The choices are a labelled radio group.
  Feedback is announced once. The title of each step is a heading with a
  button in it. Every target is at least 44 px.

**The lesson moves forward, never back**

The owner approved these rules on 2026-12-23.

- Each step has everything the learner needs in it: the program, the button
  and the output. On a wide screen the program stays beside the steps.
- No step sends the learner to an earlier step to read, change or run a
  program.
- A step may repeat something from an earlier step, such as the example, but
  it's folded and optional.
- When something appears, the button or step the learner is using stays
  where it is on the screen.
- Each course tests this on a phone and a tablet size.

**Exception:** if the learner opens a later step before running the program,
that step's button takes the learner to the run first.

A course that has no such test yet answers `partly` or `does-not-meet` for the
last rule, says that the test is missing, and links the issue for it.

### Repeating a lesson

The owner asked for this on 2026-12-22. Without it, a learner who wanted to
try a lesson again had to clear the browser's data.

- **A learner can repeat any lesson.** Every lesson and chapter task that
  keeps the learner's work has "Start this lesson again", or "Start this
  task again", as its last control, in a quiet style. It shows only when
  there is something to clear. It asks once, and names what goes. After that
  the page is as on a first visit: the guess, the code, the output, the fix
  step and the done mark. Never ask a learner to clear the browser's data.
- **It clears that lesson only.** Other lessons, course settings and a
  saved copy of the runtime stay. A runtime that is running is not stopped.
- **Each part can be repeated by itself.** The learner can answer the
  question or the quiz again, load the program to fix again and check a fix
  again. Answering again hides what gives the answer away until the next
  run, and keeps the done mark.

### Programs that ask for input

The owner tried this on a tablet and a phone on 2026-12-22. The rules apply
to a lesson whose program reads what the learner types. The shared shell has
the field and the loop that follows the program (`program-input.mjs`; see
[Typing into a program](../platform/shell/README.md#typing-into-a-program-new-component)).

- **Type while it runs.** The learner types when the program asks, as in
  a terminal. A box of input filled in before the run is not a
  substitute: it hides the question and the waiting.
- **One field, under the question.** The field comes next after the
  output, in a block of its own with clear space around it. It has a
  visible label. Only Enter stands beside it. What the learner types
  appears in the output, on the line of the question, marked by more
  than colour. The field stays in place and keeps the focus from one
  question to the next, so a phone's keyboard stays open. The program is in
  the same step, above the button that runs it, so the learner can look at
  the line that waits.
- **The question stays in view.** The output has room for at least five
  lines from the start. It grows with its content up to a limit, then
  scrolls inside and shows its last line. Where the screen has no room for
  those lines and the field together, the output is only as tall as its
  text, because empty lines would push the question out of view. With half of a phone's screen
  covered by the keyboard, the field, Enter and the last line of the
  output are all in view.
- **Say that it is waiting.** When the program waits, a sentence directly
  above the field says so. It is larger than ordinary text. A screen
  reader hears it once, politely, with what the program has written since
  the last answer: the question and, after a wrong answer, the reason. If
  Linux stops while the program waits, the page says so at once and takes
  the field away. A question without a
  newline appears before the program waits, and the code needs no
  `fflush` for that.
- **Waiting is not running.** The time limit counts only the time the
  program runs. Stop ends the program and leaves Linux and the last
  build ready to run again. It stands with the controls that start the
  program, and shows only while a program runs.
- **Letters can always be typed.** The page may open the number keyboard
  when the question clearly asks for a number. A switch under the field,
  named "Letters keyboard", then changes it, and the learner's choice
  stays. A learner must be able to type a wrong answer.
- **Values stay in the code unless typing is the point.** A prediction
  has one answer. The value is in the program, or the question says what
  is typed.
- **The page types the inputs of a fix step.** The learner runs the
  program first. When that run ends, the page types its own input. What the
  learner typed never decides the result. The check runs the program with
  several sets of input: an ordinary value and, for each limit that the goal
  mentions, the last value on each side of it. For "80 marks or more" these
  are 80 and 79. It types a wrong word only if the
  lesson has taught what to do with one. Each set has one right answer
  that the goal states, and ends the program without running out of
  input, unless the lesson teaches the end of input.
- **Compare each answer where it is due.** The check types a line only
  when the program waits, and compares what the program shows before and
  after each line. One set that differs fails the check. The result
  shows what was typed and, at most one tap away, what the program showed
  and what it should show. So the learner can type the same.
- **Prove the check.** Test each fix step with at least three correct
  fixes written in different ways, and with wrong ones that pass some of
  the sets.
- **Say it when the runtime cannot do it.** Typing needs a published
  release of the course's runtime that supports typed input. For
  `runtime-linux` that means v0.2.0-rc.3 or later. With an older one the page says plainly that this
  version of Linux cannot take typed input and that trying again will not
  help. Linux and the learner's code stay as they are. Move the pin
  before a lesson that needs typing goes live.

### The goal and hints of a fix

The owner approved these rules on 2026-12-23, after getting stuck in a live
lesson. The goal said in a sentence that
the program should show two words on two lines, joined by "and". The owner
typed "and" as part of the text. The hint named what was missing, but not
where it goes. The rules apply to the fix step and to a chapter task.

- **Show the wanted output.** The goal shows the wanted output as a block,
  exactly as Output shows it: the same lines, spaces and punctuation, and
  nothing else. A sentence may say what the program is for. The sentence does
  not list the output, because the learner cannot see which of its words
  belong to the output. The block is the target to reach, so it is not the
  repeated result that the guide warns about elsewhere.
- **Each hint is more exact than the last.** The first hint may name what is
  wrong. The hint after the second wrong try says where in the program the
  change goes. For example: "Add the line after the first printf line." It
  still does not give the code to type.
- **The general hint stands alone.** Some wrong tries match no other hint.
  The general hint repeats the wanted output. "Read the goal again" is not a
  hint, because the learner has read the goal and understood it differently.

### The answer after three wrong tries

The owner approved this on 2026-12-23. A learner who is still stuck after the
hints must not have to leave the lesson or look for the answer elsewhere.

- **The hints come first.** After the third wrong try a small link, "Show the
  answer", stands under the hint. The hint stays. The link does not show
  before, and nothing announces it as a failure. A wrong try is a run of a
  program that the learner changed since the last try, which does not pass or
  does not build. A stopped run, or a fault of the runtime, is not a try.
- **The learner types the answer.** The link shows the changed line or lines,
  where they go, and one sentence on why. It does not change the program in the
  editor, and there is no button that copies the answer there.
- **Only the right program passes.** The step passes when the learner runs the
  right program, as without the answer. The lesson is then done like any other.
  The page does not say, there or on the home page, that the answer was shown.
- **The count belongs to the lesson.** The page keeps the number of wrong tries
  with the learner's work in that lesson, so a reload or a visit to another
  lesson does not start the count again. An answer that was shown stays
  shown. "Start this lesson again" clears both.
- **A chapter task does the same.** It has no faulty line to change, so the
  answer is one whole program that passes, with one sentence on its main idea.
  The page says that other programs can pass too.

The owner added this later on 2026-12-23:

- **Playground challenges and practice pages do the same.** Where the page
  checks the learner's program, the link comes after the same three wrong
  tries, in the same form. Where the learner writes the whole program, the page
  says that other programs can pass too. Where a challenge has no "Start again",
  the count belongs to the learner's program for it, and goes when the learner
  deletes that program.

## Execution backend portability

Changing the execution backend should not require changing the learner’s
program. Teach the real programming language, public APIs and normal execution
workflow (for example, editing Python and running the same source from a
terminal). Implement supported simulation or emulation behind those APIs;
configure the execution environment separately from the program. Do not
introduce simulator-only imports, flags, code branches or required controls
merely to make an example run.

Make the active backend and its limitations visible where results appear.
In a course with a choice of compiler, the result names the compiler when it
is not the default one ([Settings](header-and-controls.md#settings-panel)).
Distinguish functional results, model estimates and physical measurements.
An API-compatible simulation is not proof of hardware behavior or timing;
state unsupported APIs or unverified native execution rather than claiming
equivalence. Verify that exported source is identical to the edited program
and that the same supported API calls work across the intended backends.
Optional environment choices are justified only when comparing environments
teaches the current concept; they must not replace the normal Run action.

Start the execution environment on first use and share it across lessons in
the reading window; the environment never owns saved work. A runtime that
[starts fast on a phone](shared-environment-design.md#exception-a-runtime-that-starts-fast-on-a-phone)
may instead start on each lesson page. The
[shared environment design](shared-environment-design.md) gives the
lifecycle, reuse, idle release and resource-reporting rules.

### Use v64 for browser guests

**Every emulated OS guest in a new or migrated `snowch-labs` lab must use
the shared v64 emulator.** This includes
each endpoint in a multi-guest exercise. Use the [amd64 Linux guest](../platform/guest/README.md)
for Linux labs. Do not add an alternative emulator or a 32-bit fallback.

Apply this rule when creating a lab and when transferring a lab from
`snowch` into `snowch-labs`. Existing labs adopt it during their scheduled
[migration](../platform/README.md#lab-migration). A specialist worker or
device simulator can support a lesson without providing a second OS emulator.

Record the shared revision, machine configuration, image hashes and browser
checks in the lab's audit evidence. Before committing, check the provenance,
licences and copyright notices for every addition. Before distribution,
provide required licence texts, notices and matching source access for the
exact versions shipped.

### Exception: a course that teaches another processor

When a lesson teaches a processor that v64 cannot run, the course may use
one other emulator for that processor. The exception covers that course
only. All of these must hold:

- **Source.** The emulator and the whole guest system are built from pinned
  source. Their source and licences are published with each release.
- **Release.** The emulator is released from its own runtime repository,
  under the [runtime release contract](design/runtime-release-contract.md).
- **Owner.** A named role or team fixes faults in it.
- **Tests.** The runtime repository names the instruction groups that
  lessons may use. Each named group is tested against a second emulator or
  real hardware, in a check that must pass before a merge. The repository
  also lists what is not tested.
- **Scope.** Any part of the course that does not need that processor still
  uses v64.

In the audit evidence, the runtime's release and inventory hash take the
place of the shared revision.

The first use is TinyEMU, in `runtime-riscv`, for the RISC-V assembly
course. The `snowch-labs` maintainers own its faults. Its required check
compares it with QEMU. These groups must be tested: integer arithmetic and
logic, loads and stores, branches and jumps, multiplication and division,
atomics, single and double precision, conversions, 16-bit instructions, and
loads and stores at misaligned addresses. Paging is not compared yet.

### Phones with little memory

The owner approved these rules on 2026-12-23.

- A course loads a large part only when the learner needs it.
- A course saves the learner's work before it loads a large part.
- A course doesn't warn at the start. It shows a message only after a real
  problem, and says what the learner can do.
- The message never tells the learner to use a computer instead.
- Each runtime records how much memory a browser tab uses, and which phones it
  was tried on.

The figures need a real phone, so an agent cannot fill them in. Until they
exist, a course answers `needs-person` for the last rule, with "not measured
yet" as the evidence. No course fails because of that.

### Use real software for the concept being taught

**Where a lesson teaches a tool, service or protocol, the learner uses the
real one.** Output that is replayed from a recording, or assembled from a
template for each command, only supports the commands the author
anticipated. The learner cannot change a flag, pipe the result elsewhere or
try a different route, and learns the script instead of the system.

Emulate at the lowest practical boundary and run real software above it.
Prefer these tiers in order:

1. **Real tool on real system state.** The actual program runs in the lab's
   emulated machine and reads that machine's own kernel, files, processes
   and network.
2. **Faithful client of a simulated device.** Where the real tool is closed
   source or needs hardware that cannot be emulated, provide a real program
   that reports what a simulated device exposes. The tool computes nothing
   itself.
3. **Analytic model inside the device.** Where physical behaviour cannot be
   simulated at realistic scale, place the model in the simulated device and
   label its values as modelled wherever they appear.

- Do not generate a command's output from stored text or a per-command
  template, whether the text was recorded or built from configuration.
- Use real captures as test fixtures that the lab's tools must match, not
  as lesson content.
- Introduce faults the way they occur in practice, such as a stopped
  service, a broken link, a wrong configuration or a missing key, so the
  learner diagnoses them with the real tools.
- Draw diagrams, checks and explanations from the live system state, not
  from a separate description of it.
- Simplify what lies outside the lesson's concept. Realism is owed to the
  concept being taught, not to everything on the page.
- When a real tool cannot run, fall back one tier and record why. State in
  the lesson what is real software, what is a lab implementation of a
  closed tool and what is modelled.

During review, run a command the lesson does not list, change a flag and
pipe one command into another. Each should behave as it would on a real
system, or fail with a clear statement that it is unsupported.

The [lab platform design brief](platform-design-brief.md) proposes a shared
implementation of this standard for all labs.

### Teach learners to use the manual

**A learner who finishes the course should be able to find answers in the
tool's own reference.** On a real system the manual is what they will have.
A course that answers every question in its own text leaves them dependent
on the course.

- When a lesson introduces a tool, say where its authoritative reference is:
  the manual page, the built-in help, or the official documentation. Name the
  version the lesson was checked against.
- For each tool taught, include at least one task whose answer is in the
  manual and not in the lesson text. For example, ask the learner to find the
  option that prints numeric identifiers. State how to open the manual, then
  let them search it.
- Teach how to read a manual page once, at the point of first need: the
  synopsis, the options list, the examples, and how to search within the page.
- Where the lab has a terminal, the manual and the built-in help must work in
  that terminal for every tool the lesson teaches. Ship the manual pages for
  the tools taught, even in a small image, where their licences allow.
- For a lab-built implementation of a tool, link to the real tool's manual.
  Ship or quote the manual only where its licence allows; otherwise describe
  the supported forms in the course's own words. List every option the lab
  version does not implement, and make the lab version report an
  unimplemented option as such. It must not fail silently or invent output.
- Check the licence before shipping or quoting any manual. Manual pages
  under free licences, such as most Linux tools', may be shipped with their
  notices. Vendor manuals that come with proprietary software, such as
  NVIDIA's driver tools, generally may not be copied: link to them, and write
  option descriptions in the course's own words without pasting manual
  sentences.
- Do not copy the manual into the lesson. Quote the few lines the learner
  needs, from a manual whose licence allows it, with attribution, and send
  them to the source for the rest.

A course may add a **Manuals** control to the header. It opens a panel that
lists the references for the tools in the current lesson, with the command
that opens each one in the lab terminal and a link to the official
documentation. The control supports the tasks above and does not replace
them. Leave it out of a course that teaches no tool with a reference. The
[header and controls design](header-and-controls.md) describes the control.

## Layout and accessibility

Use a consistent, calm reading order: location, learning question, worked
example, experiment, evidence, short takeaway, optional resources,
completion and next lesson. Let the subject guide the visual treatment.
Use readable typography, clear hierarchy, useful whitespace, distinct focus
and selected states; group related content instead of adding decorative
cards or borders. Avoid persistent status and controls unrelated to the
task. Use accurate, discoverable action labels and sensible touch targets.

Course-wide controls (Code runner, Manuals and Settings) belong in the header, following the
[header and controls design](header-and-controls.md). Every course offers
offline support and follows the [offline and update design](offline-update-design.md).
A lessons-only copy is allowed only until the course pins a runtime that can
save itself. A course that pins a runtime offers offline use by keeping
as the learner goes: it starts at once, keeps the files the learner's
visits fetch, and leaves saving the rest to Settings, with no offer in the
lesson for a new learner ([keep as you go](offline-update-design.md#keep-as-you-go)).

### The home page

**The home page orients the learner and lists the chapters.** The owner
decided on 2026-12-21 how a course's home page is laid out. A learner
arrives, sees what the course teaches and whether it suits them, and
starts or continues in one step.

- **Orientation first.** The page opens with what the course teaches,
  who it is for and what the learner needs. Say plainly when nothing
  needs installing, when no sign-up is needed and when the course works
  offline once saved. Keep it to a heading, a sentence or two and a few
  short facts.
- **One Start or Continue link near the top.** Before any lesson is
  done it reads "Start" and leads to the first lesson. After that it
  reads "Continue: Lesson X", with the lesson's number and title, and
  leads to the first lesson in course order that is not done. It is a
  plain link.
- **The home page lists chapters, not lessons.** The owner decided this on
  2026-12-23. Before, the home page listed every lesson, and one course's
  home page was about seven phone screens long.
  - One row per chapter: number, title, and how much is done. The row leads
    to the chapter page, which lists the lessons and the task.
  - Only the part where the learner is stands open. Other parts are one line
    each, and parts with nothing to read yet share one folded row.
  - Start or Continue stays at the top.
- **Say where progress is kept.** Done marks and the Continue link come
  from the learner's browser only. Say so on the page, for example
  "Your progress is kept in this browser."
- **No try-it exercise needed.** A course with chapters does not need a
  try-it exercise on the home page. The Start link leads to the first
  lesson, where the learner first runs code. The home page still
  carries what the
  [runtime release contract](design/runtime-release-contract.md#its-own-html)
  asks of it, with or without an exercise. The contract names the home
  page, and the header's Code runner can start the runtime there. So it
  keeps both warnings, "Use trusted code only" and "Keep secrets out of
  the guest", as static text at the start of its source block's content,
  as every page that can start the runtime does. They no longer sit near
  the start of the page: the owner changed this on 2026-12-22, because
  repeated text is not read. It keeps
  the "Source and licences" block. The Code runner panel carries the link to
  it. A visible link to the block stands on the page itself too, beside its Run
  button if it has one. It keeps the link that the release
  pipeline's home page check needs
  ([release rule 5](../platform/release/README.md#contract-with-c-foundry)).
- **No decorative images.** Use no image whose only purpose is
  decoration. A diagram belongs on the home page only if it teaches
  something, such as how the chapters build on each other.
- **Phone first.** Design the home page for a 390 px phone first, then
  widen it. The header stays one row at that width, as the
  [header design](header-and-controls.md#phones) says. The rows of
  chapters are one column on a phone and may be two columns on wider screens.

**When a lesson is done.** A lesson is marked done when the learner
passes its fix step
([the lesson form](course-design-guide.md#the-lesson-form)).
A lesson with no fix step is marked done when the learner opens the
next lesson. A chapter task is done when the learner
passes its check. The chapter page and the lesson's own place marker show
the same marks. The home page counts the marks: it shows how much of each
chapter is done. Keep them with the course's other
learner state, under the course's own storage key, so two courses never
share marks.

### Reserve prime page space for learning

**Prime page space should be reserved for learning.** Give the greatest visual
prominence and the most convenient positions in the reading path to the
current learning question, relevant explanation, experiment, necessary
action and evidence. Treat space between these elements and the space around
the primary action as especially valuable: secondary functionality must not
separate a prediction from the action or the action from its result.

- Evaluate the purpose of every prominent button, banner, status and panel.
  Routine application administration (saving, exporting, history, backup and
  configuration) is useful functionality, not normally a learning activity.
  Put it in a clearly named secondary location, with a quiet indication when
  that information is relevant. Put optional resources and exports with their
  related material, rather than competing with the primary learning action.
- Keep one discoverable entry point and preserve accessible operation and
  recovery. Moving a control must not make necessary capabilities
  unavailable or create an additional required navigation step.
- Interrupt the learning path only when an issue genuinely requires the
  learner's attention, for example an unsuccessful save, conflicting current
  work, or a blocked experiment. Explain the specific problem and provide
  the action needed to resolve it, without automatically replacing learner
  work. Return to the quiet state when the issue is resolved; avoid
  unnecessary scrolling, focus changes or expansion of unrelated panels.

**Example — an interactive programming lesson.** Keep Run and the program
output close to the learner's prediction. When work has saved successfully,
show a small save indication near the editor; keep backup export and review
of already-preserved recovery copies in Editor tools. Put the optional
notebook download with lesson-end resources. If a save fails or the open
program differs from a newer saved version, surface that actionable warning
and its retry/export/review controls near the work at risk. Do not show both
the full recovery panel and a second recovery button in the learning path.

Review both a fresh page and a page with existing work and recovery history.
Verify the ordinary, expanded, urgent and resolved states, including that
the primary action remains clear, the exact work is recoverable, and
secondary tools do not reappear prominently after a successful save.

Make layouts responsive to available space rather than device names. Inspect
phone, tablet and desktop widths (for web, 320, 390, 820 and 1440 CSS px are
useful reference points), relevant themes, and reflow/zoom. No page-wide
horizontal overflow; label any necessary local code/table scrolling. Keyboard
navigation, screen-reader names, visible focus, direct selection and text
alternatives must preserve the intended learning path. Do not remove an
accessibility-only control merely because it appears in a text extraction.

Use shared component markup as well as its CSS: a component that assumes
icon, content and affordance columns must receive that structure, not a plain
text node that can fall into a narrow icon column. Scope typography to the
intended element; for example, styling a step title as a block must not also
turn bold words inside its sentence into separate lines. Check continuous
reading, wrapping, alignment, spacing, content/column widths and focus, not
just horizontal overflow.


Recordings and supporting media should add a useful demonstration or
explanation, not read the page aloud. Give clear titles, duration, captions
and transcripts where applicable. Ensure they fit the lesson's prerequisite
order; avoid making optional media necessary to complete a task.

## Humanisation review

Before publication, run the `humanizer` skill from `blader/humanizer` on all
prose that AI wrote or substantially rewrote. Use `/humanizer` if your editor
supports skill shortcuts. Review lessons, exercises, explanations,
README files, other documentation and release notes. Check short text too,
including button labels, hints, feedback, error messages, captions and
accessibility descriptions.

Review each message where the reader sees it. If it appears in code,
edit only the wording. Leave source code, literal commands,
actual program output, quotations, licence texts and machine-readable
configuration unchanged.

If the skill is unavailable, carry out the review manually. In either case,
check the final wording against the same questions.

- Would you say this to the intended reader? Cut filler and repetition.
- Can the reader tell what happened and what to do next? For example,
  if a download failed, name the file and suggest a way to retry.
- Does the wording match the lesson, controls and observed behaviour?
  Check technical terms, numbers, warnings and qualifications against
  the source.

Recheck any passages you change. In the pull request or lab review record,
identify the text you checked, the method you used and what you changed
or verified. Explain any fallback or exclusions. If no prose qualifies,
say why. Leave the review pending until you have checked all applicable text.

## Review and verification

Use the [learning review worksheet](learning-review.md) for a full course,
lesson or lab review. It turns these standards into a beginner walkthrough,
section decisions, an evidence scorecard and a plan to test learning.

Review the actual built course as a learner, including course outline,
preceding/current/following material, normal and optional tasks, current
source, prediction, output, exports, feedback, error/recovery states and
completion. Read earlier audits first; preserve historical pins and evidence
rather than rerunning them indiscriminately. Recheck changed and genuinely
missing paths.

For every finding record:

| Field | What to record |
| --- | --- |
| Scope | Route/lesson, reviewed revision or build, learner prerequisites |
| Learning objective | What a learner should be able to explain or do |
| Finding | Exact wording or UI state; missing premise/action/evidence; consequence |
| Alternative | Proposed wording, diagram, interaction or simplification |
| Preservation | Retained learning, optional capabilities and safeguards |
| Verification | Reproduction, observed result, screenshot/test and any remaining limits |
| Status | Proposed, implemented, verified, historical, candidate or untested |

Before marking a visual review complete, inspect actual rendered screenshots
of the full reading path and each relevant opened/closed disclosure,
configuration, empty/current/stale result and recovery state. Include
representative phone, tablet and desktop widths and themes. A screenshot of a
collapsed page or a passing overflow/geometry assertion does not establish
that the open contents, inline formatting or shared components look correct.
Use deterministic assertions for known regressions and human visual inspection
for hierarchy, readability and coherent layout; record the exact states
inspected and any unverified variants.

Run examples and suggested edits using their actual execution environment.
Check comparison fields, source/case/result identity, keyboard/touch,
focus/scroll, responsive geometry, and relevant save/restoration paths.
Download/read exported notebooks where applicable. Do not claim physical
hardware measurements, real-device touch, assistive-technology testing or
independent learner validation without that evidence. Distinguish a passing
functional test from demonstrated learning effectiveness.

Keep one canonical generic standard in this repository. A course's own
review instructions should link here and add its domain-specific guidance.
