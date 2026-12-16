"""Read back complete private production output against reviewed pins."""
from pathlib import Path
import json
import sys

from assemble import HERE, GUEST, VERSION, digest, files, packages, require, sums


def policy():
    record = json.loads((HERE/'obligations.json').read_bytes())
    require(record['approved'] is False and record['version']==VERSION and record['open']
            and record['scope']==['base','c-dev'], 'Distribution hold changed')
    for root in (GUEST,GUEST.parent/'minimal',HERE):
        for line in (root/'recipe.sha256').read_text().splitlines():
            pin,name = line.split('  ',1)
            require(digest(root/name)==pin,'Unreviewed recipe '+name)
    names = {r['package'] for r in packages()}
    require({'bash','dash','toybox','tini','pkgconf','gcc'} <= names and
            not any('busybox' in name for name in names),'Wrong package selection')


def verify(root, pin):
    inventory = files(root)
    index = inventory.pop('SHA256SUMS').read_bytes()
    require(digest(index)==pin and sums(inventory)==index,'Unreviewed or damaged distribution')
    site = root/'site'
    require(json.loads((site/'packages.json').read_bytes())==packages(),'Unexpected coverage')
    loader = (site/'profiles.mjs').read_text()
    for name in ('base','c-dev'):
        path = site/(name+'.json')
        manifest = json.loads(path.read_bytes())
        require(manifest['version']==VERSION and loader.count(digest(path))==1 and
                ('c-dev' in manifest)==(name=='c-dev'),'Wrong loader or version')
        for filename,sha in manifest['files'].items():
            require(digest(site/filename)==sha,filename)
        for i,sha in enumerate(manifest[name]['parts']):
            require(digest(site/name/f'{i}.bin')==sha,'Bad chunk')
    require(b'busybox' not in (site/'boot.cpio').read_bytes().lower(),'Invalid initramfs')
    require(sum(p.stat().st_size for p in files(site).values())<1_000_000_000,'Site too large')
    print('Verified production inventory',pin)


if __name__=='__main__':
    policy()
    if sys.argv[1:]!=['--preflight']:
        verify(Path(sys.argv[1]),(HERE/'output.sha256').read_text().strip())
