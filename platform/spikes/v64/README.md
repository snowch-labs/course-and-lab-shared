# v64 spike material

Patches, scripts and configurations from the hands-on v64 experiment.
The findings are in [`../../docs/spike-v64.md`](../../docs/spike-v64.md).

This is spike material kept so the experiment can be repeated. It is not
part of the platform build.

- `patches/` stacks on v64 commit `0937c5b` and applies in order.
- `patches/experiments/` holds an attempt that did not work, kept for the record.
- `scripts/` builds the guest, boots it in Node and Chromium, and renders the report.
- `configs/` holds the machine configurations used in the runs.

## Patch notices

The patches include source excerpts from [v64 at `0937c5b`](https://github.com/speedyHKjournalist/v64/tree/0937c5bde65f49e890de740040a76f2d5d80faea).
Keep the [upstream BSD-2-Clause notice and disclaimer](LICENSE.v64)
with these patches when redistributing them.
