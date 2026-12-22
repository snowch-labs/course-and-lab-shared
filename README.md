# Course and lab shared

**[Open GitHub Pages](https://snowch-labs.github.io/course-and-lab-shared/)** ·
[Try the UTF-8 lab](https://snowch-labs.github.io/course-and-lab-shared/lab/) ·
[Try Linux](https://snowch-labs.github.io/course-and-lab-shared/linux/)

| Lab | What runs in your browser | Uses WebAssembly? |
| --- | --- | --- |
| UTF-8 | Plain JavaScript calls the browser’s built-in `TextEncoder` and `TextDecoder` APIs. | No |
| Linux demo | A pinned [runtime-linux](https://github.com/snowch-labs/runtime-linux) release loads the v64 emulator compiled to WebAssembly. Linux boots inside it and runs Bash and GCC. | Yes |

## How the labs run

```mermaid
flowchart TD
    Pages["GitHub Pages · static files"] --> Text["UTF-8 lab · JavaScript"]
    Pages --> Demo["Linux demo · Start Linux"]
    subgraph Browser["In the learner's browser"]
        Text --> Encoder["Browser TextEncoder API"] --> Bytes["Byte count and prediction feedback"]
        Demo --> Loader["Runtime frame · verify files"]
        Loader --> Wasm["v64 emulator · WebAssembly"]
        Wasm --> Linux["Linux · 256 MiB"]
        Linux --> Tools["Bash and GCC"]
    end
    Runtime["runtime-linux · its own Pages site"] --> Loader
    Pin["runtime.json · version and SHA-256"] --> Demo
```

Pages serves files. The learner's browser runs the exercises. The UTF-8
page loads independently of Linux. Starting Linux fetches the runtime and
boot packs, then reads additional disk blocks as needed. Guest networking
is disabled. Resetting Linux discards its files.

## Walk through the UTF-8 lab

1. [Open the lab](https://snowch-labs.github.io/course-and-lab-shared/lab/).
   Enter `A`, predict `1` and choose **Check prediction**.
2. The browser calls `new TextEncoder().encode("A")`. The result has one
   byte, written as `41` in hexadecimal. Two hex digits represent one byte.
3. Replace `A` with `é` and try the same prediction. The result shows two
   bytes, `C3 A9`. Try `Aé` next. Can you predict its size before checking?

The [form](templates/minimal-lab/site/index.html) collects the prediction.
The [JavaScript](templates/minimal-lab/site/app.mjs) compares it with
`bytes.length` and displays the actual bytes. Text, prediction and theme
are saved in local browser storage when available. No text is submitted
to a server.

## Build a lesson

[Create a lab](https://snowch-labs.github.io/course-and-lab-shared/creating-a-lab.html) ·
[Migrate a lab](https://snowch-labs.github.io/course-and-lab-shared/migrating-a-lab.html) ·
[Licences and source access](https://snowch-labs.github.io/course-and-lab-shared/site-licensing.html)

- [Create a lab](docs/creating-a-lab.md) from the [working template](templates/minimal-lab/) or [migrate an existing lab](docs/migrating-a-lab.md).
- [Choose a runtime](docs/runtime-profiles.md) and check which capabilities require validation.
- [Review learning and accessibility](docs/lab-acceptance.md) and [verify licences](docs/licensing-checklist.md) before delivery. CI checks the example and its file inventory. People assess learning outcomes. An independent subagent reviews licensing evidence. Escalate unresolved rights to the owner for qualified advice.
- [Contributor and agent instructions](AGENTS.md) include local verification commands.
- [Archived performance research](docs/performance-research.md) and [private rc.4 verification](platform/fast-ci/README.md).

## Teaching and interaction standards

- [Shared course and lab quality guide](docs/course-design-guide.md): learning
  sequence, low learner tax (one idea per lesson), naming the surprises a lesson invites, precise wording, inline code and code blocks, concept diagrams, simplification without loss,
  interactive experiments, real software over simulated output, teaching learners to use the manual, accessibility and verification.

- [Learning review worksheet](docs/learning-review.md) for evaluating understanding,
  learner effort, retention and independent performance.

- **[v64 is required for browser guests](docs/course-design-guide.md#use-v64-for-browser-guests)**
  in new and migrated labs, with one [exception for a course that teaches another processor](docs/course-design-guide.md#exception-a-course-that-teaches-another-processor).
  See the [migration order](platform/README.md#lab-migration).

- [Lab platform design brief](docs/platform-design-brief.md): a proposal for
  one shared platform that runs real software on emulated machines for all
  current and future labs.

- [Shared execution environment](docs/shared-environment-design.md): starting
  the code runner or emulated machine on first use, sharing it across lessons,
  idle release, honest resource reporting and failure recovery.

- [Header and controls](docs/header-and-controls.md): the header pattern, icon
  and label contract, runner panel, first-start introduction, recovery dialog,
  App status panel and the optional Manuals control.

- [Offline copy and updates](docs/offline-update-design.md): the verified
  release, explicit save, update, repair and removal, the coordinated restart
  and what a course adapts.

The reusable code for these three designs is `@lab-platform/shell` in
[platform/shell](platform/shell/README.md).

The CUDA Python Lab guide and audit register informed this work. The
course-specific evidence is private. See the [opening lesson example](docs/course-design-guide.md#cuda-python-example)
and the [learning review framework](docs/learning-review.md) for guidance
you can use without access to the course.

## Browser Linux

[Try Linux](https://snowch-labs.github.io/course-and-lab-shared/linux/)
to run Bash and compile C with GCC in a WebAssembly guest. The demo starts
the runtime-linux release that [runtime.json](runtime.json) pins. Get its
[offline archive and matching source](https://github.com/snowch-labs/runtime-linux/releases/tag/runtime-linux-v0.2.0-rc.2)
or review the [Pages delivery checks](pages/README.md). The older runtime,
shared [v0.1.0-rc.4](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4),
stays available with its source. Earlier binary
releases remain withdrawn. The UTF-8 lab works independently.

## Licence

[Report a licence concern or missing source](docs/licence-compliance-and-remediation.md#report-a-concern).
See [licences and source access](docs/site-licensing.md) and the
[compliance and remediation policy](docs/licence-compliance-and-remediation.md).
The [licensing due diligence record](docs/licensing/due-diligence.md)
covers the evidence, hosting options and outstanding decisions.

The [MIT licence](LICENSE) covers the project's own work. Third-party
material retains its original terms. See the [shell notices](platform/shell/licenses/NOTICES.md),
[v64 patch terms](platform/spikes/v64/LICENSE.v64) and
[offline distribution notice](platform/distribution/NOTICE.md).
