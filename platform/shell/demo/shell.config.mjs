// The demo course's configuration. A real course writes one of these.
import {defineShell} from './config.mjs';
export const shell = defineShell({
  appId: 'shell-demo',
  appName: 'Shell demo',
  // The Settings control owns the theme and keeps it under this key.
  header: {themeKey: 'shell-demo-theme'},
  runner: {
    runLabel: 'Run',
    text: {
      memoryLabel: 'Demo runtime memory',
      timeLabel: 'Last successful run',
      measureNote: 'Memory is the demo runtime’s own allocation. Time is wall time in this browser.',
    },
  },
  // References per lesson for the Manuals control (keys are hash routes).
  manuals: {
    references: {
      one: [
        {tool: 'ls', command: 'ls --help', docs: 'https://www.gnu.org/software/coreutils/manual/html_node/ls-invocation.html', version: 'GNU coreutils 9.4'},
        {tool: 'demo-run', command: 'demo-run --help', version: 'demo 0.1.0', lab: {unimplemented: ['--trace', '--profile']}},
      ],
      two: [
        {tool: 'sleep', command: 'man sleep', docs: 'https://www.gnu.org/software/coreutils/manual/html_node/sleep-invocation.html', version: 'GNU coreutils 9.4'},
      ],
    },
  },
  restart: {snapshot: {lock: ['main', '.site-header', '.course-navigation']}},
  offline: {
    entryModule: 'status.mjs',
    insertBefore: '<!-- settings -->',
    recoveryPage: {subtitle: 'App shell component'},
    text: {details: ['Downloads include both demo lessons, the demo runtime and its worker. External links need internet access.']},
  },
});
