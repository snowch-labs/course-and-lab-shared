# Browser Linux v0.1.0-rc.6 · C Foundry first program

This prerelease pairs the shared v64 C development runtime with C Foundry’s first lesson. GCC remains the default. Select the clean snapshot option before starting Linux to try faster startup and TinyCC for simple message edits. Other edits load GCC for the rest of that session. Stop Linux to change modes.

## Downloads

- [Offline bundle](https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.6/c-foundry-offline.tar) includes the lesson, guest, matching source, notices, rebuild instructions and local preview utility.
- [Complete paired source](https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.6/c-foundry-source.tar) is identical to source.tar inside the offline bundle. Use this archive for corresponding source. The automatic GitHub repository archives omit required inputs.

Check these SHA-256 digests before extraction.

~~~text
8f81afd21f98acd9362fb1757c295f6ba5ca00f5aa047a59e8f8d2976f559eb6  c-foundry-offline.tar
136db836e44d3725e116380ac67da343e31785755ff3428015a96a10e7d8d54f  c-foundry-source.tar
~~~

Read OFFLINE.md in the bundle before use. It describes the Linux setup, extraction, verification and local preview. Set PIN to the web inventory SHA-256 below.

~~~text
276e843dd874c572adc05724fdd22516ab1a744f5ab3a894520e3e51017df8a9
~~~

The standalone source contains the RC.4 base source under course-and-lab-shared/linux/ and the RC.6 supplement under c-foundry/review/. Extract the supplement separately. See rc6/course/experiments/rc6/static/README.md for rebuilding and replacing components. Preserve notices, rights to modify and relink covered components and the licences in each archive. BUILD-LICENSE.txt applies to the listed build scripts. Course content rights remain unchanged.

## Results and limits

We tested an earlier local capture in 20 alternating pairs of fresh Linux Chromium sessions on one host. The median time from Build to first result fell from 15.00 s on RC.4 to 5.53 s with the RC.6 option. Editing, rebuilding and running took 2.50 s versus 0.91 s. This measured a simple message edit on a controlled local connection. The first GCC handoff may take longer. No general GCC speedup is claimed.

Use trusted code only. The guest contains cloned machine state. Keep secrets and sensitive work out of it. Physical tablet and live delivery results remain pending. RC.4 remains available separately.

[Shared revision](https://github.com/snowch-labs/course-and-lab-shared/tree/eddf6355cf85fdab4117fc96e790a96669b52a41) · [Course revision](https://github.com/snowch-labs/c-foundry/tree/886723c2250fbc7890c72f9750dee31d0ef023b4) · [Report a concern or request source](https://github.com/snowch-labs/course-and-lab-shared/blob/eddf6355cf85fdab4117fc96e790a96669b52a41/docs/licence-compliance-and-remediation.md)
