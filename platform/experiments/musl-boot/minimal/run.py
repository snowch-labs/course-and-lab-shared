"""Private browser exercise. Derive expected disk count from verified manifest."""
from pathlib import Path
import sys

from image import repack
from audit import check
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import probe


def prepare(site, binary, tmp, edit=None):
    check(binary.resolve().parent)
    root = probe.prepare(site,binary,tmp,pack=repack,edit=edit)
    (root/"INIT-NOTICES.txt").write_bytes((binary.resolve().parent/"INIT-NOTICES.txt").read_bytes())
    path = root/'profiles.mjs'
    text = path.read_text()
    token = "loglevel=5'"
    if text.count(token) != 1:
        raise ValueError('Unexpected boot arguments')
    path.write_text(text.replace(token, "loglevel=5 v64_profile=' + (manifest['c-dev'] ? 'c-dev' : 'base')"))
    index = root/'index.html'
    index.write_text(index.read_text() + '<a href="INIT-NOTICES.txt">Init licences and notices</a>')
    return root


if __name__ == '__main__':
    probe.run(*map(Path,sys.argv[1:]),prepare_site=prepare)
