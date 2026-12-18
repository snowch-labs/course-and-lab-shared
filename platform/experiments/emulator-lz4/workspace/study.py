# SPDX-License-Identifier: MIT
"""Measure verified course setup in a disposable browser guest on loopback."""
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
prior = runpy.run_path(str(HERE.parent/'followup/run.py'))
hard = prior['study'].hard
once = prior['stage'].once
SOURCE = hard.build.HERE
CACHE_PIN = '231b3031fa9ee21ff74bb6932157b00aa1b3f87aeb29309523c9718f2397760c'
COURSE = hard.course


def loader(site, name, replacements):
    return prior['loader'](site, 't10', replacements)


def setup(src, name):
    transfers, commands = [], []
    if name == 'cached':
        transfers.append("""await vm.create_file('/modules.tar',
          files.find(([k])=>k==='modules.tar')[1]);""")
        commands.append('mkdir /tmp/cache && tar xf /mnt/host/modules.tar -C /tmp/cache && export PYTHONPYCACHEPREFIX=/tmp/cache')
    if name == 'inflate':
        src = once(src, "mark('inputs');", (HERE/'inflate.js').read_text() + """
      mark('inputs');
      const raw = await expandCourse(files.find(([k])=>k==='course.tgz')[1]);
      mark('expanded');""")
        transfers.append("""await vm.create_file('/verified.tar',raw);
        await vm.create_file('/tar-helper',new TextEncoder().encode(""" +
                         json.dumps((HERE/'tar.sh').read_text()) + """));""")
        commands.append('mkdir /tmp/inflate && cp /mnt/host/tar-helper /tmp/inflate/tar && chmod 755 /tmp/inflate/tar && export PATH=/tmp/inflate:$PATH')
        src = once(src, "mark('workspace');", """
        if (!consoleText.includes('INFLATE_USED')) throw Error('Missing expanded input');
        mark('workspace');""")
    if not commands:
        raise ValueError('Unexpected test')
    src = once(src, "mark('uploaded');", '\n'.join(transfers) + "\n        mark('uploaded');")
    launch = '. /mnt/host/start.sh'
    commands.append(launch)
    if name == 'inflate':
        commands.append('rm /tmp/inflate/tar')
    return once(src, launch, ' && '.join(commands))


def driver(name):
    src = (SOURCE/'trial.cjs').read_text()
    src = once(src, 'const events = {}, bytes = {};', """
      const events = {}, bytes = {}, counters = {};
      let running;
      const point = () => {
        const c = running.measureTier();
        return [c.at(-1), c[0], c[13], traffic()];
      };""")
    src = once(src, "mark('vm');", "mark('vm'); running = vm;")
    src = once(src, "console.debug('stage ", "if (running) counters[k] = point(); console.debug('stage ")
    src = once(src, 'return {events,bytes};', r"""return {events,bytes,counters,
        blocks:performance.getEntriesByType('resource')
          .filter(r=>/\/(base|c-dev)\/\d+\.bin$/.test(r.name))
          .map(r=>[new URL(r.name).pathname.slice(1,-4), Math.round(r.startTime),Math.round(r.duration)])};""")
    if name == 'trace':
        src = once(src, "const text = consoleText.", r"const text = consoleText.replace(/^PHASE_python_end\r?\n/gm, '').")
        src = once(src, "if (n===10 && !events.prompt)", r"""
        if (n===10) {
          const match = consoleText.match(/PHASE_(support|archive|copy|worker|resize|upload|python|gcc)_(start|end)\r?\n$/);
          if (match) mark(match[1]+'_'+match[2]);
        }
        if (n===10 && !events.prompt)""")
        src = once(src, "mark('uploaded');", """
        await vm.create_file('/probe', new TextEncoder().encode(""" +
                   json.dumps((HERE/'probe.sh').read_text()) + """));
        mark('uploaded');""")
        src = once(src, '. /mnt/host/start.sh', 'mkdir /tmp/watch && cp /mnt/host/probe /tmp/watch/tar && chmod 755 /tmp/watch/tar && for f in cp gcc python3; do ln -s tar /tmp/watch/$f; done && export PATH=/tmp/watch:$PATH && . /mnt/host/start.sh')
    elif name != 'baseline':
        src = setup(src, name)
    return src


def run(name, mode):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        src = driver(name)
        if mode == 'extended' and name == 'cached':
            key = "if (mode === 'extended') {"
            src = once(src, key, key+'\n'+(HERE/'validate.js').read_text())
        (root/'trial.cjs').write_text(src)
        pins = json.loads((SOURCE/'course.json').read_text())
        if name == 'cached':
            data = COURSE.checked(Path(os.environ['MODULES']), CACHE_PIN)
            hard.course = SimpleNamespace(checked=COURSE.checked, exchange=lambda path: {
                **COURSE.exchange(path), 'modules.tar': data})
            pins['exchange']['modules.tar'] = CACHE_PIN
        else:
            hard.course = COURSE
        (root/'course.json').write_text(json.dumps(pins))
        (root/'pins.json').write_bytes((SOURCE/'pins.json').read_bytes())
        hard.build = SimpleNamespace(HERE=root, verify=hard.build.verify)
        hard.loader = loader
        hard.run(Path(os.environ['SITE']).resolve(), name, mode)


if __name__ == '__main__':
    os.umask(0o077)
    run(*sys.argv[1:])
