// Copyright © 2026 Christopher Snow.
// cuda-python-lab's values at 3ced65a. Passing this configuration reproduces
// that course's names, storage keys, cache scope and learner-facing text.
// The course supplies createBackend itself (its run-worker.mjs location).
import {defineShell} from '../src/config.mjs';

export const cudaPythonLab = defineShell({
  appId: 'cuda-python-lab',
  appName: 'CUDA Python Lab',
  runner: {
    globalName: 'cudaPythonCodeRunner',
    introVersion: 3,
    headerTargets: ['.site-nav', 'main>header'],
    editorSelector: '#source',
    runLabel: 'Run',
    stripParams: ['gpu-release', 'download'],
    embedded: () => Boolean(globalThis.frameElement?.hasAttribute('data-kernel-workbench')),
    messages: {
      prepared: mode => mode === 'python' ? 'Ready to run Python.' : 'Ready to compile and run your code.',
    },
    text: {
      measureNote: 'Memory is the last reported allocation, excluding other browser memory. Time is browser work on this computer’s CPU (startup, compilation and simulation), not GPU execution time.',
      introPurpose: 'The runner uses your device’s CPU and memory. CUDA experiments load the compiler and GPU simulator; CPU calculations load Python only. Keeping it ready avoids restarting between lessons.',
      introStatus: {
        preparing: mode => mode === 'python' ? 'Preparing Python. This does not run your program.' : 'Preparing the compiler and GPU simulator. This does not run your program.',
      },
    },
  },
  appStatus: {baseMeta: 'gpu-base', releaseMeta: 'gpu-release', downloadParam: 'download'},
  restart: {
    stripParams: ['download', 'gpu-release'],
    snapshot: {
      lock: ['main', '.site-header', '.course-navigation'],
      details: 'main details:not(#latest-version)',
      controls: 'main input:not(#complete),main select:not(#work-version),main textarea:not(#prediction):not([readonly])',
      restoreSkip: ['prediction', 'case', 'guided-task'],
    },
  },
  offline: {
    entryModule: 'offline.mjs',
    insertBefore: '<button type="button" class="button" id="theme">',
    baseMeta: 'gpu-base', releaseMeta: 'gpu-release', releaseParam: 'gpu-release', downloadParam: 'download',
    recoveryPage: {lang: 'en-GB', themeKey: 'cuda-python-lab-theme', subtitle: 'GPU architecture'},
    text: {
      details: [
        'Downloads include all lessons, recordings, diagrams, examples, browser simulators and the Python and CUDA compilers. Browser storage overhead is additional. External links need internet access.',
        'Running examples outside the browser needs separate Python, Numba-CUDA-MLIR and NVIDIA GPU tools.',
      ],
    },
  },
});
