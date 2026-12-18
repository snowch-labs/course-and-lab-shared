# SPDX-License-Identifier: MIT
"""Local measured probes with one pinned hardened kernel and fresh VMs."""
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import experiment as study

stage = study.hard.stage
bench = study.bench
TLB_PIN = '41ff0fa97707a127bcd92315c12944d6073c53ceb935e6bb105324e2933cd53e'
PRESETS = {
    'stock': 'stock', 't10': 't10', 'large': 't10', 'train': 't10',
    'ahead': 't10', 'intent': 't10', 'start': 't10', 'reuse': 't10', 'plain': 't10',
    'simple': 't10', 'small': 't10', 'eager': 't10',
}
study.CASES.update({
    'simple': dict(study.CASES['t10'], x64_outline=0),
    'small': dict(study.CASES['t10'], x64_bucket_dispatch=0),
    'eager': dict(study.CASES['t10'], x64_hot_count=65536),
})


def loader(site, name, replacements):
    case = PRESETS[name]
    if name in ('simple','small','eager'):
        case = name
    text = study.loader(site, case, replacements).decode()
    if name == 'large':
        root = Path(os.environ['TLBS'])
        for file in ('a.wasm','b.wasm'):
            stage.check(root/file, TLB_PIN)
        text = study.hard.measure.bind(text, replacements,
            {'v86.wasm': ((root/'a.wasm').read_bytes(), TLB_PIN)})
    # Expanded counters include translated instructions retired and bytes generated.
    text = stage.once(text, '33, 34, 35]', '33, 34, 35, 1, 4, 24, 26, 27, 28]')
    text = stage.once(text, 'vm.measureTier = sample;',
                      'vm.measureTier = () => [...sample(), vm.get_instruction_counter()];')
    text = stage.once(text, 'async function boot(', 'let prepared;\nasync function boot(')
    text = stage.once(text,
        'async imports => core = (await WebAssembly.instantiate(wasm, imports)).instance.exports,',
        '''async imports => {
          const start = performance.now();
          const hit = !!prepared;
          const module = prepared || await WebAssembly.compile(wasm);
          if (KEEP) prepared = module;
          const compiled = performance.now();
          core = (await WebAssembly.instantiate(module, imports)).exports;
          vm.moduleStats = [hit, compiled-start, performance.now()-compiled];
          return core;
        },'''.replace('KEEP', json.dumps(name == 'reuse')))
    if name in ('ahead','start','intent'):
        text = read_ahead(text, name, replacements)
    return text.encode()


PLAN_PIN = '6c669ae5027a8a078dd346fd361b2fb42ca67d89d3c2570bf6f998f59f772ad3'


def read_ahead(text, name, replacements):
    plan = json.loads(study.hard.course.checked(HERE/'plan.json', PLAN_PIN))
    if stage.sha(replacements['/c-dev.json']) != plan['manifest']:
        raise ValueError('Unexpected disk or runtime')
    keys = plan['startup'] + (plan['compiler'] if name != 'start' else [])
    immediate = len(plan['startup']) if name == 'intent' else len(keys)
    once = stage.once
    text = once(text, 'async function read(url, expected, size)',
                (HERE/'schedule.js').read_text()+'\nasync function read(url, expected, size, signal)')
    text = once(text, 'fetch(url, {redirect:', 'fetch(url, {signal, redirect:')
    text = once(text, 'parts}, chunk, fail)', 'parts}, chunk, fail, queue)')
    text = once(text, '      cache.set(i, read(url, parts[i], length).then(bytes => new Uint8Array(bytes)));',
                '''      const load = () => read(url, parts[i], length);
      const bytes = queue ? queue.demand(name+'/'+i, load) : load();
      cache.set(i, bytes.then(data => new Uint8Array(data)));''')
    text = once(text, '    let core;', '''
    let queue;
    if (manifest['c-dev']) {
      queue = scheduler('''+json.dumps(keys)+''', read, fail, 4, '''+str(immediate)+''');
      for (const diskName of ['base','c-dev'])
        queue.register(diskName, url, manifest[diskName], manifest.chunk);
    }
    let core;''')
    if text.count('manifest.chunk, fail)') != 2:
        raise ValueError('Disk call drift')
    text = text.replace('manifest.chunk, fail)', 'manifest.chunk, fail, queue)')
    return once(text, '    return vm;', '''    if (queue) {
      const destroy = vm.destroy.bind(vm);
      vm.destroy = (...args) => { queue.stop(); return destroy(...args); };
      vm.aheadStats = queue.stats;
      vm.prepareCompiler = queue.activate;
      queue.start();
    }
    return vm;''')


class Delay(bench.Handler):
    def end_headers(self):
        if self.cacheable and self.path.endswith(('.bin', '.wasm', '.mjs', '.cpio')):
            self.send_header("Cache-Control", "private, max-age=3600, immutable")
        super().end_headers()

    def send_head(self):
        if self.path.startswith(('/base/', '/c-dev/')) and self.path.endswith('.bin'):
            time.sleep(self.wait)
        return super().send_head()


if __name__ == '__main__':
    os.umask(0o077)
    name, mode, delay = sys.argv[1:]
    if delay not in ('0','290') or mode not in ('screen','full','double','accept'):
        raise ValueError('Unknown test')
    Delay.wait = int(delay)/1000
    Delay.cacheable = mode == "double" and name != "plain"
    bench.Handler = Delay
    bench.loader = loader
    bench.HERE = study.HERE if mode == 'accept' else HERE
    bench.bench(Path(os.environ['SITE']).resolve(), name, mode)
