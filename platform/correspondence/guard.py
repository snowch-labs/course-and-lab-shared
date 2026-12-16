"""Read-only review checks. Publication is not an operation of this module."""
import json
from pathlib import Path
import sys

from assets import HERE, ACK, digest, PIN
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
    if stage.digest(root/'SHA256SUMS')!='28644e08c1440ba357e93573a297415a6f610ef2be35d1ca9214e903488923cd':
        raise ValueError('Unreviewed site inventory')
    if (original['archive']!=PIN or stage.inventory(root)!=(root/'SHA256SUMS').read_text()
            or stage.digest(root/'profiles.mjs')!=original['loader']):
        raise ValueError('Runtime inventory changed')
    index = (root/'index.html').read_text()
    info = (root/'licences.html').read_text()
    import rights
    rights.validate({p.relative_to(root).as_posix():stage.digest(p)
                     for p in (root/'licences/incorporated').glob('*.txt')})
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


def release_gate(record):
    check(record)
    rows = json.loads((HERE/'obligations.json').read_text())
    if not record['approved'] or any(row[4].startswith('open:') for row in rows):
        raise ValueError('Publication on hold pending independent review')


if __name__=='__main__':
    check_site(Path(sys.argv[1]))
    print('Local profile, licence and source-link checks passed')
