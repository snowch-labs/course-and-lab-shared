"""Private validation loader. Requires the original pinned rc.2 export."""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'working-set'))
from build import build, PIN


def change(body, old, new):
    if body.count(old) != 1:
        raise ValueError('Unexpected loader structure')
    return body.replace(old, new)


def candidate(root):
    source = build(root)
    if sha256(source.encode()).hexdigest() != '6486ba8cb42b2ddc51e09701dc195a020790fea8227784ebc98c59d242f7e34b':
        raise ValueError('Unreviewed plan')
    source = change(source, 'async function read(', 'class TransportError extends Error {}\nasync function read(')
    source = change(source, """  const response = await fetch(url, {redirect: 'error', credentials: 'same-origin'});
  if (response.status !== 200) throw Error('HTTP ' + response.status + ' for ' + url);
  const bytes = await response.arrayBuffer();""", """  let bytes;
  try {
    const response = await fetch(url, {redirect: 'error', credentials: 'same-origin'});
    if (response.status !== 200) throw Error('HTTP ' + response.status + ' for ' + url);
    bytes = await response.arrayBuffer();
  } catch (error) {
    throw new TransportError(error.message);
  }""")
    # Only a speculative transport failure allows a fresh demand read.
    # The first actual demand still awaits verification, even when racing ahead.
    source = change(source, '  function part(i) {', '''  function part(i, speculative = false) {''')
    source = change(source, '      cache.set(i, read(url, parts[i], length).then(bytes => new Uint8Array(bytes)));',
                    '''      const result = read(url, parts[i], length).then(bytes => new Uint8Array(bytes));
      cache.set(i, speculative ? result.catch(error => {
        if (!(error instanceof TransportError)) throw error;
        cache.delete(i);
        return null;
      }) : result);''')
    source = change(source, '    return cache.get(i);', '''    const pending = cache.get(i);
    return speculative ? pending : pending.then(bytes => bytes ?? part(i));''')
    source = change(source, '    function ahead(queue) {', f"""    let enabled = sha256 === '{PIN}';
    function ahead(queue) {{
      if (!enabled) return;""")
    source = change(source, 'while (!failed && queue.length)', 'while (enabled && !failed && queue.length)')
    source = change(source, '          await devices[name].part(index);',
                    '          if (!await devices[name].part(index, true)) enabled = false;')
    source = change(source, '    vm.prepareGcc = () => ahead(', '    const gcc = ')
    source = change(source, ']);\n    return vm;', '''];
    vm.prepareGcc = () => ahead(gcc);
    return vm;''')
    return source


if __name__ == '__main__':
    root = Path(sys.argv[1])
    folder = root/'course/linux'
    text = candidate(root)
    (folder/'candidate.mjs').write_text(text)
    print(sha256(text.encode()).hexdigest())
    if (folder/'machine.mjs').exists():
        adapter = (folder/'machine.mjs').read_text()
        if sha256(adapter.encode()).hexdigest() != '0c4a091849c69ae5a2866343a947f1cf3149982ee5bdac7e49fe07a4b44879f8':
            raise ValueError('Unexpected private adapter')
        (folder/'courseCandidate.mjs').write_text(change(adapter, "'./runtime.mjs'", "'./candidate.mjs'"))
