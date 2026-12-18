# Course and lab shared

[Explore the live guides](https://snowch-labs.github.io/course-and-lab-shared/) ·
[Try the UTF-8 lab](https://snowch-labs.github.io/course-and-lab-shared/lab/) ·
[Licences and source access](https://snowch-labs.github.io/course-and-lab-shared/site-licensing.html) ·
[Create a lab](https://snowch-labs.github.io/course-and-lab-shared/creating-a-lab.html) ·
[Migrate a lab](https://snowch-labs.github.io/course-and-lab-shared/migrating-a-lab.html)

Start with one working lesson, then verify what learners can do independently.

- [Create a lab](docs/creating-a-lab.md) from the [working template](templates/minimal-lab/) or [migrate an existing lab](docs/migrating-a-lab.md).
- [Choose a runtime](docs/runtime-profiles.md) and check which capabilities require validation.
- [Review learning and accessibility](docs/lab-acceptance.md) and [verify licences](docs/licensing-checklist.md) before delivery. CI checks the example and its file inventory. People assess learning outcomes. An independent subagent reviews licensing evidence. Escalate unresolved rights to the owner for qualified advice.
- [Contributor and agent instructions](AGENTS.md) include local verification commands.
- [Archived performance research](docs/performance-research.md) and [private rc.4 verification](platform/fast-ci/README.md).

## Working example

- **[Text lab](templates/minimal-lab/)** runs directly in a browser. Predict a UTF-8 byte count and test it with the browser encoder. [Build the Pages site locally](pages/README.md).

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

Browser Linux downloads have been withdrawn. The terminal lab and binary
distribution remain on hold. The UTF-8 lab works independently.

Maintainers can review the [private rc.3 build](platform/distribution/rc3/README.md)
and [verification procedure](platform/distribution/RELEASE.md). Check the
[output inventory](platform/distribution/rc3/output.sha256) before testing
the base and C development profiles. Keep matching sources alongside the
site on loopback. The C supplement requires the base source archive.
The complete source archive covers both profiles.

## Licence

[Report a licence concern or request missing source](docs/licence-compliance-and-remediation.md#report-a-concern).
See [licences and source access](docs/site-licensing.md) and the
[compliance and remediation policy](docs/licence-compliance-and-remediation.md).
The [licensing due diligence record](docs/licensing/due-diligence.md)
covers the evidence, hosting options and outstanding decisions.

The [MIT licence](LICENSE) covers the project's own work. Third-party
material retains its original terms. See the [shell notices](platform/shell/licenses/NOTICES.md),
[v64 patch terms](platform/spikes/v64/LICENSE.v64) and
[offline distribution notice](platform/distribution/NOTICE.md).
