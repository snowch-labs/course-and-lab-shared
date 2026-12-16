"""Reproduce the six release files from a verified private rc.3 result2."""
import html
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.cwd()/'platform/distribution/rc3'))
from assemble import digest, pack, require, sums

INPUT = '6c8255b28262e4a28185d858228c436333e92273642d0e60b6aeb0cb695f9c89'
COMPLETE = 'complete-corresponding-source.tar'
OFFLINE = 'complete-offline-release.tar'


def unpack(path, expected, omit=None):
    require(path.is_file() and not path.is_symlink() and digest(path) == expected, path.name)
    with tarfile.open(path, 'r:') as tar:
        # Resolve original hard links before editing any top-level text. In
        # particular the original recipe must retain its private build record.
        return {m.name: tar.extractfile(m).read() for m in tar
                if m.name not in ('SHA256SUMS', omit)}


def notice(data):
    start = (b'Browser Linux v64 0.1.0-rc.3 \xe2\x80\xa2 private candidate\n'
             b'Only base Linux and optional C development are included. No distribution\n'
             b'is approved. ')
    require(data.startswith(start), 'Unexpected initial notice')
    return (b'Browser Linux v64 0.1.0-rc.3, base Linux and optional C development\n'
            b'obligations.json records the private assembly review before release.\n'
            b'See the versioned release record for the separate distribution decision.\n'
            + data[len(start):])


def instructions(data):
    text = data.decode().removeprefix('Private build')
    require(text.startswith(' and replacement instructions'), 'Unexpected build instructions')
    begin = text.index('Verify the external release')
    end = text.index('  cd recipe', begin)
    return ('Build'+text[:begin]+"""Verify the downloaded outer SHA256SUMS
against output.sha256 and the independently reviewed release record.
This list identifies the four distribution archives. Check the downloaded
archive before extraction. The PIN below instead identifies the original
private input inventory required by the unchanged recipe.

  export PIN="""+INPUT+'\n'+text[end:]+"""
Recreate the final packaging from complete or base source
After preparing the recipe checkout above, from its root run

  mkdir -m 700 "$RUNNER_TEMP/packaged"
  docker run --rm --shm-size=1g -v "$PWD:/source:ro" \\
    -v "$PWD/platform/distribution/ci:/ci:ro" -v "$PWD/../delivery:/delivery:ro" \\
    -v "$RUNNER_TEMP/packaged:/out" \\
    debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 \\
    bash -euc 'bash /ci/build.sh
      cd /source
      python3 -B /delivery/package_rc3.py /work/production/result2 /out/files'

Compare files/SHA256SUMS in the output with the verified release inventory.
The original assembly record remains intact. Packaging changes delivery
instructions and checksums only and adds this packaging script to base and
complete source. It never grants distribution rights.
""").encode()


def source(path, expected, dest):
    items = unpack(path, expected)
    items['NOTICE.txt'] = notice(items['NOTICE.txt'])
    items['BUILD.txt'] = instructions(items['BUILD.txt'])
    if 'REQUIRES-BASE.txt' not in items:
        items['delivery/package_rc3.py'] = HERE/'package_rc3.py'
    pack(dest/path.name, items)


def build(root, dest):
    require(digest(root/'SHA256SUMS') == INPUT and
            (root/'output.sha256').read_text() == INPUT+'\n', 'Unreviewed input')
    index = {line[66:]:line[:64] for line in (root/'SHA256SUMS').read_text().splitlines()}
    dest.mkdir()
    for profile in ('base', 'c-dev', 'complete'):
        name = profile+'-corresponding-source.tar'
        source(root/'sources'/name, index['sources/'+name], dest)

    key = 'sources/'+COMPLETE
    items = unpack(root/OFFLINE, index[OFFLINE], omit=key)
    old = items['site/NOTICE.txt']
    items['site/NOTICE.txt'] = notice(old)
    items['site/BUILD.txt'] = instructions(items['site/BUILD.txt'])
    page = items['site/index.html'].decode()
    for a, b in [(' • private review', ''), (html.escape(old.decode()), html.escape(notice(old).decode())),
                 (str((root/key).stat().st_size)+' bytes', str((dest/COMPLETE).stat().st_size)+' bytes'),
                 (index[key], digest(dest/COMPLETE))]:
        require(page.count(a) == 1, 'Unexpected offline source page')
        page = page.replace(a, b)
    items['site/index.html'] = page.encode()
    items.pop('site/SHA256SUMS')
    require(all(k.startswith('site/') for k in items), 'Unexpected offline member')
    items['site/SHA256SUMS'] = sums({k[5:]:v for k,v in items.items()})
    items[key] = dest/COMPLETE
    pack(dest/OFFLINE, items)
    (dest/'SHA256SUMS').write_bytes(sums({p.name:p for p in dest.iterdir()}))
    (dest/'output.sha256').write_text(digest(dest/'SHA256SUMS')+'\n')
    print('Packaged inventory', digest(dest/'SHA256SUMS'), flush=True)


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
