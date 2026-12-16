"""Reconcile reviewed source projections independently of the draft tar writer."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def inventory(text):
    entries = {}
    for line in text.splitlines():
        value, name = line.split('  ', 1)
        if name in entries or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('Unsafe inventory '+name)
        if len(bytes.fromhex(value))!=32:
            raise ValueError('Invalid digest')
        entries[name] = value
    return entries


def compare(original, projections):
    base, dev, complete, offline, supplement = projections
    for name,pin in original.items():
        if offline.get(name)!=pin:
            raise ValueError('Original offline member missing or altered '+name)
        if not name.startswith('runtime/') and name!='index.html':
            if complete.get(name)!=pin:
                raise ValueError('Original source member missing or altered '+name)
    for files in (base, dev, complete, supplement):
        if any(name.startswith('runtime/') for name in files):
            raise ValueError('Binary in source delivery')
        if any(complete.get(k)!=v for k,v in files.items()):
            raise ValueError('Source variants disagree')
    if base | dev != complete or complete | original != offline:
        raise ValueError('Inconsistent layer coverage')
    if original | supplement != offline:
        raise ValueError('Correction cannot reconstruct offline tree')
    for path,pin in complete.items():
        if path.startswith('review/') and path!='review/v64-source.tar':
            label = path.removeprefix('review/')
            src = HERE.parent / label if '/' in label else HERE/label
            if sha256(src.read_bytes()).hexdigest()!=pin:
                raise ValueError('Review input drift '+path)
    return len(offline)


def run(site):
    raw = (site/'archive-SHA256SUMS').read_bytes()
    if sha256(raw).hexdigest()!=(HERE/'archive-inventory.sha256').read_text().strip():
        raise ValueError('Wrong original inventory')
    names = ['base-corresponding-source','c-dev-corresponding-source',
             'complete-corresponding-source','complete-offline-release',
             'supplement-corresponding-source']
    projections = [inventory((HERE/'inventories'/(name+'.tar.inventory')).read_text())
                   for name in names]
    count = compare(inventory(raw.decode()),projections)
    print('Reconciled original, profile, supplement and offline inventory entries',count)


if __name__=='__main__':
    run(Path(sys.argv[1]))


def preflight():
    """Reconstruct the pinned rc.2 inventory from the five tracked projections."""
    from delivery import names
    from assets import REVIEW
    layers = {key:inventory((HERE/'inventories'/(filename+'.inventory')).read_text())
              for key,filename in names().items()}
    extra = set()
    for record in ('historic.json','extra.json'):
        doc = json.loads((HERE/record).read_text())
        for parts in doc.get('files',doc).values():
            for part in parts:
                extra.add('licences/sources/'+Path(part['path']).name)
    # The original u15 package and both historical revisions use this same upstream tar.
    extra.remove('licences/sources/glibc_2.36.orig.tar.xz')
    original = {path:pin for path,pin in layers['offline'].items()
                if path not in extra and not path.startswith(('review/','licences/incorporated/'))}
    raw = ''.join(f'{pin}  {name}\n' for name,pin in sorted(original.items()))
    if sha256(raw.encode()).hexdigest()!=(HERE/'archive-inventory.sha256').read_text().strip():
        raise ValueError('Original inventory drift')
    for label in REVIEW:
        if 'review/'+label not in layers['complete']:
            raise ValueError('Missing review material '+label)
    return compare(original,[layers[k] for k in ('base','c-dev','complete','offline','supplement')])
