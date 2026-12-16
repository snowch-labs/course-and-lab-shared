"""Cross-check path evidence in immutable Wasm against the supplied Rust notices."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent


def evidence(site):
    wasm = (site/'v86.wasm').read_bytes()
    manifest = json.loads((site/'licences/emulator/manifest.json').read_text())
    digest = sha256(wasm).hexdigest()
    if digest != manifest['outputs']['v86.wasm']['sha256']:
        raise ValueError('Wrong emulator')
    copyright = (site/'licences/emulator/rust/COPYRIGHT-library.html').read_bytes()
    def tokens(pattern):
        return sorted(set(x.decode() for x in re.findall(pattern,wasm)))
    commits = tokens(rb'/rustc/([a-f0-9]{40})')
    components = tokens(rb'/library/([a-zA-Z0-9_.-]+)')
    crates = tokens(rb'/([a-zA-Z0-9_.-]+-[0-9]+\.[0-9]+\.[0-9]+)/')
    labels = {}
    for crate in crates:
        key = crate.encode()+b'</h3>'
        if copyright.count(key)!=1:
            raise ValueError('Missing or ambiguous notice for '+crate)
        entry = copyright.split(key)[1].split(b'<h3>')[0]
        labels[crate] = re.search(rb'<b>License:</b> (.*?)</p>',entry).group(1).decode()
    return dict(wasm=digest,rustc=commits,library=components,crates=labels,
                notice=sha256(copyright).hexdigest(),
                additional_path_markers=[x for x in ['libm/src/','stdarch/crates/core_arch/']
                                         if x.encode() in wasm])


if __name__=='__main__':
    print(json.dumps(evidence(Path(sys.argv[1])),indent=2,sort_keys=True))
