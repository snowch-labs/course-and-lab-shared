# Course and lab shared

Shared teaching, content-quality and interaction design standards for the
courses and interactive labs.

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

Course-specific implementation and audit evidence stays in the respective
repositories. The [CUDA Python Lab guide](https://github.com/snowch-labs/cuda-python-lab/blob/main/docs/course-design-guide.md)
and [audit register](https://github.com/snowch-labs/cuda-python-lab/blob/main/docs/course-audit/review-index.md)
provide the original domain-specific reference and examples.

## Release verification

[Verify the private v64 candidate](platform/distribution/RELEASE.md) before considering a release. Binary publication remains on hold.

## Licence

The [MIT licence](LICENSE) covers the project's own work. Third-party
material retains its original terms. See the [shell notices](platform/shell/licenses/NOTICES.md),
[v64 patch terms](platform/spikes/v64/LICENSE.v64) and
[offline distribution notice](platform/distribution/NOTICE.md).
