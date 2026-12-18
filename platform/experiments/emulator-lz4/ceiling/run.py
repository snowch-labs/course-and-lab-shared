# SPDX-License-Identifier: MIT
"""Private local benchmark. All runtime bytes pass the parent verification."""
from pathlib import Path
import os
import runpy
import sys
import time
import tempfile

HERE = Path(__file__).resolve().parent
prev = runpy.run_path(str(HERE.parent/'followup/run.py'))
stage, bench = prev['stage'], prev['bench']
once = stage.once
FLAGS = {'ram':'', 'demand':'', 'fast':'fastboot: true, ',
         'no32':'ir_tier0: false, ', 'sync':'ir_sync_publication: true, ',
         'interp':'disable_jit: true, ', 'profile':'', 'stock':'', 'diagnostic':'','firmware':'fastboot: true, '}


def delivery(site, replacements, name):
    import bundles
    import json
    path = bundles.PLAN
    stage.check(path, 'c5a8d39ccb34c95067994919d07f2e79177221cb76674a881cae2a8ac97d995d')
    plan = json.loads(path.read_text())
    spec = bundles.assemble(site,replacements,plan)
    bundles.verify_pack_pins(spec)
    if name == 'boot':
        spec['gcc'] = []
    if name == 'fallback':
        for group in spec.values():
            for item in group:
                del replacements['/'+item['path']]
    if name == 'damaged':
        path = '/'+spec['boot'][0]['path']
        replacements[path] = bytes([replacements[path][0]^1])+replacements[path][1:]
    js = (HERE/'pack.js').read_text()
    js += '\nconst packs = '+json.dumps(spec,separators=(',', ':'))+';\n'
    js += (HERE/'memory.js').read_text().replace('ALL_RAM','false')
    return once(js, 'if (!all) return;', """
  if (!m['c-dev']) return;
  marks.unavailable=0;
  const load=items=>Promise.all(items.map(spec=>install(root,spec,m,held,marks)));
  await load(packs.boot);
  marks.bootCount=held.size;
  marks.compiler=async()=>{
    const start=performance.now();
    await load(packs.gcc);
    marks.compilerMs=Math.round(performance.now()-start);
    marks.compilerCount=held.size-marks.bootCount;
  };
  return;""")


def loader(site, name, replacements):
    key = 'stock' if name == 'stock' else 't10'
    text = prev['loader'](site, key, replacements).decode()
    packed = name in ('boot','pack','fallback','damaged')
    flag = '' if packed else FLAGS[name]
    if name in ('diagnostic','firmware'):
        text = once(text, 'loglevel=5', 'loglevel=7 earlycon=uart8250,io,0x3f8,115200n8')
    text = once(text, 'memory_size: 768 *', flag+'memory_size: 256 *')
    text = once(text, 'read(url, parts[i], length)', 'loadPart(name, i, url, parts[i], length)')
    text = once(text, '  const file = name =>', '  await prepare(url,manifest);\n  const file = name =>')
    text = once(text, '  const script = URL.createObjectURL', '  marks.ready = performance.now();\n  const script = URL.createObjectURL')
    if packed:
        import bundles
        result = (delivery(site,replacements,name)+'\n'+text).encode()
        if name == 'pack' and bundles.digest(result) != bundles.reviewed()['loader']:
            raise ValueError('Unexpected packed loader')
        return result
    js = (HERE/'memory.js').read_text()
    if name == 'profile':
        js += (HERE/'profile.js').read_text()
    return (js.replace('ALL_RAM',str(name!='demand').lower())+'\n'+text).encode()


def trial(name, mode):
    text = (HERE.parent/'followup/trial.cjs').read_text()
    text = once(text, 'const {bootProfile}', 'const {bootProfile,marks}')
    text = once(text, "mark('vm');", "events.ready=Math.round(marks.ready); mark('vm');")
    start = text.index("if (profile==='full')")
    end = text.index('const blocks =',start)
    text = text[:start]+(HERE/'commands.js').read_text()+text[end:]
    text = once(text, 'return {events,bytes,blocks,stats,', """
        const after=net().filter(x=>x.startTime>=marks.ready);
        if (marks.loaded && (after.length || marks.misses.length)) throw Error('RAM trial used network');
        return {marks:{...marks,compiler:undefined},after:after.length,events,bytes,blocks,stats,""")
    text = once(text, "if (line.includes('v64-init: loading'))",
                "if (line.includes('Linux version ')) mark('linux'); if (line.includes('v64-init: loading'))")
    text = once(text, "result.stats.shell[0] > 0",
                "(name==='interp' ? result.stats.shell[0]===0 : result.stats.shell[0]>0)")
    if name == 'profile':
        text = once(text, 'stats[label] = vm.measureTier();',
                    'stats[label] = vm.measureTier(); stats[label+"Jit"] = marks.jit();')
        text = once(text, '...marks,compiler:undefined', '...marks,jit:undefined,compiler:undefined')
    if mode == 'reload':
        text = once(text, "if (profile==='full')", "if (profile==='reload')")
        text = once(text, 'Object.assign(result,await measure(0));', '''
    Object.assign(result,await measure(0));
    await page.reload({waitUntil:'domcontentloaded'});
    result.warm=await measure(0);''')
    return text


class Slow(bench.Handler):
    unexpected_errors = []

    def send_error(self, code, *args, **kwargs):
        if self.audit:
            if code == 404 and self.path == '/favicon.ico':
                print('Browser requested missing favicon', file=sys.stderr)
            else:
                self.unexpected_errors.append(code)
        return super().send_error(code, *args, **kwargs)

    def end_headers(self):
        if self.cache and self.path.endswith(('.bin','.wasm','.gz','.mjs','.cpio','.json')):
            self.send_header('Cache-Control', 'private, max-age=3600, immutable')
        super().end_headers()

    def send_head(self):
        if self.path.endswith(('.bin','.gz')) and self.path.startswith(('/base/','/c-dev/','/packs/')):
            time.sleep(self.wait)
        return super().send_head()


if __name__ == '__main__':
    os.umask(0o077)
    name, mode, delay = sys.argv[1:]
    if mode not in ('screen','full','reload','accept') or delay not in ('0','290'):
        raise ValueError('Unknown workload')
    Slow.audit = mode == 'accept'
    Slow.cache = mode == 'reload'
    Slow.wait = int(delay)/1000
    bench.Handler = Slow
    bench.HERE = HERE.parent if mode == 'accept' else HERE
    bench.loader = loader
    with tempfile.TemporaryDirectory() as tmp:
        if mode != 'accept':
            bench.HERE = Path(tmp)
            (bench.HERE/'trial.cjs').write_text(trial(name,mode))
        bench.bench(Path(os.environ['SITE']).resolve(), name, mode)
        if Slow.unexpected_errors:
            raise ValueError('Unexpected acceptance HTTP errors', Slow.unexpected_errors)
