"""Exercise real emulated disks with altered attachment order on loopback."""
from pathlib import Path
import sys

from run import prepare, probe


def variants(site,binary,tmp):
    root = prepare(site,binary,tmp)
    loader = (root/'profiles.mjs').read_text()
    base = "disk(url, 'base', manifest.base,"
    dev = "disk(url, 'c-dev', manifest['c-dev'],"
    if loader.count(base) != 1 or loader.count(dev) != 1:
        raise ValueError('Disk attachment changed')
    (root/'duplicate.mjs').write_text(loader.replace(dev,base))
    (root/'reverse.mjs').write_text(loader.replace(base,'@@').replace(dev,base).replace('@@',dev))
    return root


if __name__ == '__main__':
    probe.run(*map(Path,sys.argv[1:]),prepare_site=variants,tests=[Path(__file__).with_suffix('.cjs')])
