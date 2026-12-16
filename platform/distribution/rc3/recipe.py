"""Stage exactly the tracked build tree supplied in base and complete source."""
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from source_check import screen

INPUTS = ('LICENSE', 'platform/distribution', 'platform/c-dev', 'platform/profiles',
          'platform/correspondence', 'platform/experiments/musl-boot', 'templates/browser-linux')
PIN = 'platform/distribution/rc3/output.sha256'
EXTERNAL = {PIN, 'platform/distribution/rc3/RESULTS.md'}
REQUIRED = {'platform/distribution/release.py', 'platform/distribution/ci/build.sh',
            'platform/distribution/ci/run.sh', 'platform/correspondence/historic.json',
            'platform/correspondence/extra.json', 'platform/correspondence/assets.py',
            'platform/distribution/rc3/relink-kmod.sh', 'platform/distribution/rc3/recipe.py'}


def inputs():
    names = subprocess.check_output(['git', 'ls-files', '-z', '--', *INPUTS],
                                    cwd=ROOT).decode().split('\0')[:-1]
    screen(ROOT, names)
    if not REQUIRED.union({PIN}).issubset(names):
        raise ValueError('Incomplete build recipe')
    return {name: ROOT/name for name in names if name not in EXTERNAL}


def stage(dest):
    dest.mkdir(mode=0o700)
    for name, path in {**inputs(), PIN: ROOT/PIN}.items():
        (dest/name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest/name)
    # The historical builder verifies two git tree IDs and a clean worktree.
    for args in (['init', '-q', '--object-format=sha1'], ['add', '-f', '.'],
                 ['-c', 'user.name=Local build', '-c', 'user.email=build@localhost',
                  'commit', '-qm', 'Reconstruct verified build inputs']):
        subprocess.run(['git', *args], cwd=dest, check=True)


if __name__ == '__main__':
    stage(Path(sys.argv[1]))
