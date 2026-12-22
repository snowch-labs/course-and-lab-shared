# Migrate one lesson at a time

**Example.** Move a text exercise from `/old/text/` to `/lab/` on the same
origin. Save é with a prediction of 2 at the old path. The starter keys
storage by path, so test an explicit import in a preview. A returning
reader should see é and 2. A new reader should see A and a blank prediction.
If the saved answer disappears, restore the old route and keep the
original data intact while you fix the import.

1. **Baseline.** Record the previous commit, deployed URL, lesson links, saved
   work format, runtime hashes and supported browsers. Capture cold and warm
   timings and a correct result plus a common error from a real exercise.
   Identify the minimum concepts and remove avoidable friction with the
   [learning review](learning-review.md).
2. **Select what crosses over.** Review filenames and provenance before copying
   files or history. Check private metadata, old refs, patches, assets and
   fixtures. Quarantine unclear material. Use an approved clean import where
   needed. Never copy a whole checkout over the starter. Bring over its CI,
   agent guidance and review record deliberately, adapting site checks to
   the final served output. Preserve existing licences.
3. **Prove one slice.** Use a branch and isolated preview storage. Map old lesson
   URLs, preserve edits through an export or versioned copy, and leave the
   original data intact. Give each lesson its own page under the
   [one lesson per page](course-design-guide.md#keep-the-learner-tax-of-each-lesson-low) rule,
   and map links into an old chapter page to the new lesson addresses.
   Pin the [profile](runtime-profiles.md), replace legacy emulators with
   v64, except where the
   [exception for another processor](course-design-guide.md#exception-a-course-that-teaches-another-processor)
   applies, and rebuild incompatible snapshots. Test the hardest
   prerequisite early. For C, verify compiler diagnostics, Make and pkg-config
   library discovery from a clean boot. Record cold install timeouts separately
   from warmed results. Never hide a failed cold run behind a retry.
4. **Compare.** Run both paths with identical fixtures. Check outputs, diagnostics,
   keyboard access, interrupted sessions and restored work. Record regressions
   and missing platform capabilities with a minimal reproducer. Stop expansion
   until the slice passes [acceptance](lab-acceptance.md).
5. **Roll out in batches.** Repeat for each lesson, then check cross-lesson
   state and deep links. Rehearse restoring the previous site and storage copy
   if work is lost, links break, results diverge or sources become unavailable.
   Keep required notices and source downloads available across rollback.
   Seek owner approval before switching traffic or retiring prior resources.

See the [planned order](../platform/README.md#lab-migration). This guide authorises no migration.
