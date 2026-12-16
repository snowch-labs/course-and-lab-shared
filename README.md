# Course and lab shared

[Explore the live guides](https://snowch-labs.github.io/course-and-lab-shared/) ·
[Try the UTF-8 lab](https://snowch-labs.github.io/course-and-lab-shared/lab/) ·
[Run Browser Linux locally](templates/browser-linux/) ·
[Create a lab](https://snowch-labs.github.io/course-and-lab-shared/creating-a-lab.html) ·
[Migrate a lab](https://snowch-labs.github.io/course-and-lab-shared/migrating-a-lab.html)

Start with one working lesson, then verify what learners can do independently.

- [Create a lab](docs/creating-a-lab.md) from the [working template](templates/minimal-lab/) or [migrate an existing lab](docs/migrating-a-lab.md).
- [Choose a runtime](docs/runtime-profiles.md) and check which capabilities require validation.
- [Test the modular v64 base and C development profiles locally](platform/profiles/).
- [Review learning and accessibility](docs/lab-acceptance.md) and [verify licences](docs/licensing-checklist.md) before delivery. CI checks the example and its file inventory. Human review covers learning outcomes and redistribution rights.
- [Contributor and agent instructions](AGENTS.md) include local verification commands.

## Two example labs

- **[Text lab](templates/minimal-lab/)** runs directly in a browser. Predict a UTF-8 byte count and test it with the browser encoder. [Build the Pages site locally](pages/README.md).
- **[From C source to executable](templates/browser-linux/)** runs real GCC in a v64 Linux guest. Edit a C program and see why saving and compiling have different effects. This example requires a local export of rc.2. The public site does not serve the guest or its disks.

## Teaching and interaction standards

- [Shared course and lab quality guide](docs/course-design-guide.md): learning
  sequence, low learner tax (one idea per lesson), naming the surprises a lesson invites, precise wording, inline code and code blocks, concept diagrams, simplification without loss,
  interactive experiments, real software over simulated output, teaching learners to use the manual, accessibility and verification.

- [Learning review worksheet](docs/learning-review.md) for evaluating understanding,
  learner effort, retention and independent performance.

- **[v64 is required for browser guests](docs/course-design-guide.md#use-v64-for-browser-guests)**
  in new and migrated labs. See the [migration order](platform/README.md#lab-migration).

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

The rc.2 download has been withdrawn. The [private rc.3 build](platform/distribution/rc3/README.md)
provides base Linux and optional C development. It has no public download.
Keep both profiles private pending review. See [release verification](platform/distribution/RELEASE.md).

## Licence

[Report a licence concern or request missing source](docs/licence-compliance-and-remediation.md#report-a-concern).
The [compliance and remediation policy](docs/licence-compliance-and-remediation.md)
explains how maintainers investigate and correct problems.
See [licensing due diligence](docs/licensing/due-diligence.md) for the
evidence, hosting alternatives and decisions still awaiting review.

The [MIT licence](LICENSE) covers the project's own work. Third-party
material retains its original terms. See the [shell notices](platform/shell/licenses/NOTICES.md),
[v64 patch terms](platform/spikes/v64/LICENSE.v64) and
[offline distribution notice](platform/distribution/NOTICE.md).
