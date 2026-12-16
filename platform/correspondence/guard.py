"""Read-only review checks. Publication is not an operation of this module."""
import json
import rust_terms
from pathlib import Path
import sys

from assets import STATIC_TERMS, HERE, ACK, digest, PIN
from delivery import anonymous, check, LABEL, names, stage


def check_profile(profile, sources, record):
    check(record)
    permitted = {'base':{'base','complete'},'c-dev':{'complete'}}
    if sources not in permitted.get(profile,set()):
        raise ValueError('Profile source coverage mismatch')


def check_site(root):
    original = json.loads((HERE.parent/'profiles/rc2.lock.json').read_text())
    record = json.loads((root/'sources.json').read_text())
    check(record)
    if stage.digest(root/'SHA256SUMS')!='857355082c832e2d439b747fa1026d58fb47c43eef212961447a75409f3385eb':
        raise ValueError('Unreviewed site inventory')
    if (original['archive']!=PIN or stage.inventory(root)!=(root/'SHA256SUMS').read_text()
            or stage.digest(root/'profiles.mjs')!=original['loader']):
        raise ValueError('Runtime inventory changed')
    index = (root/'index.html').read_text()
    info = (root/'licences.html').read_text()
    import rights
    rights.validate({p.relative_to(root).as_posix():stage.digest(p)
                     for p in (root/'licences/incorporated').glob('*.txt')})
    for path,pin in STATIC_TERMS.items():
        if f'href="{path}"' not in info or stage.digest(root/path)!=pin:
            raise ValueError('Missing static terms '+path)
    for path,pin in rust_terms.pins().items():
        if f'href="{path}"' not in info or stage.digest(root/path)!=pin:
            raise ValueError('Missing Rust terms '+path)
    for path,(_,_,pin) in rights.notices().items():
        if f'href="{path}"' not in info or stage.digest(root/path)!=pin:
            raise ValueError('Missing upstream notice '+path)
    for _,_,path in rights.sources():
        if f'href="{path}"' not in info:
            raise ValueError('Unlinked copyright '+path)
    if 'href="BUILD.txt"' not in info or (root/'BUILD.txt').read_bytes()!=(HERE/'BUILD.txt').read_bytes():
        raise ValueError('Missing correction instructions')
    if any(credit not in index or credit not in info for credit in ACK):
        raise ValueError('Required public acknowledgement missing')
    for profile,scope in [('base','base'),('c-dev','complete')]:
        check_profile(profile,scope,record)
        block = index.split(f'data-profile="{profile}"')[-1].split('</section>')[0]
        if LABEL not in block or record['assets'][scope]['url'] not in block:
            raise ValueError('Missing launch-adjacent source access')
        manifest = root/(profile+'.json')
        if stage.digest(manifest)!=original['manifests'][profile]:
            raise ValueError('Profile manifest mismatch')
        value = json.loads(manifest.read_bytes())
        files = dict(value['files'])
        for layer in stage.LAYERS[profile]:
            files.update({f'{layer}/{i}.bin':h for i,h in enumerate(value[layer]['parts'])})
        for name,pin in files.items():
            if stage.digest(root/name)!=pin:
                raise ValueError('Corrupt profile input '+name)
    for entry in record['assets'].values():
        for text in (entry['url'],entry['sha256'],format(entry['bytes'],',')):
            if text not in info:
                raise ValueError('Incomplete source index')
    # Anchor the preserved local notices to the reviewed tar inventory.
    if digest((root/'archive-SHA256SUMS').read_bytes()) != (HERE/'archive-inventory.sha256').read_text().strip():
        raise ValueError('Original inventory changed')
    for line in (root/'archive-SHA256SUMS').read_text().splitlines():
        pin,name = line.split('  ',1)
        if name.startswith(('runtime/',*stage.EXTERNAL)) or name=='index.html':
            continue
        if stage.digest(root/name)!=pin:
            raise ValueError('Original notice or build file differs '+name)


def retained(records, verifier=anonymous):
    if not records:
        raise ValueError('No retained release records')
    for record in records:
        verifier(record)


COMPONENTS = {
    'Berkeley DB',
    'Build tooling',
    'Cyrus SASL',
    'Documentation',
    'GCC and binutils',
    'Kerberos',
    'LLVM and Clang',
    'Linux and BusyBox',
    'Rust library',
    'SASL optional files',
    'SeaBIOS',
    'Shared libraries',
    'TCP wrappers',
    'glibc',
    'libbsd',
    'libtirpc',
    'pkgconf',
    'runc',
    'tini',
    'v64',
}


def validate_register(rows):
    if not isinstance(rows,list) or len(rows)!=len(COMPONENTS):
        raise ValueError('Incomplete obligations register')
    for row in rows:
        if (not isinstance(row,list) or len(row)!=5
                or not all(isinstance(cell,str) and cell.strip() for cell in row)
                or not row[4].startswith(('open: ', 'assessed: '))
                or not row[4].partition(':')[2].strip()):
            raise ValueError('Invalid obligations register row')
    if {row[0] for row in rows}!=COMPONENTS:
        raise ValueError('Changed obligations register scope')


def release_gate(record):
    check(record)
    rows = json.loads((HERE/'obligations.json').read_text())
    validate_register(rows)
    from reconcile import inventory
    pins = inventory((HERE/'inventories/complete-corresponding-source.tar.inventory').read_text())
    if digest((HERE/'obligations.json').read_bytes())!=pins['review/obligations.json']:
        raise ValueError('Unreviewed obligations register')
    if record['approved'] is not True or any(row[4].startswith('open:') for row in rows):
        raise ValueError('Publication on hold pending independent review')


def publication():
    """Separate review of the corrective drafts cannot authorize the original tar."""
    from reconcile import preflight
    preflight()
    record = json.loads((HERE/'review-lock.json').read_text())
    release_gate(record)
    pin,name = (HERE.parent/'distribution/rc2/SHA256SUMS').read_text().split()
    if name!=names()['offline'] or pin!=record['assets']['offline']['sha256']:
        raise ValueError('Publication candidate is outside the reviewed distribution')


if __name__=='__main__':
    if sys.argv[1:]==['--publication']:
        publication()
    elif len(sys.argv)==2:
        check_site(Path(sys.argv[1]))
        print('Local profile, licence and source-link checks passed')
    else:
        raise SystemExit('guard.py SITE | --publication')
