# SPDX-License-Identifier: MIT
"""Stage only the reviewed source overlay on the verified production recipe."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'platform/fast-release'))
import candidate

PIN = '176133b9d293b7cfca8d88ad785c5cb78a9995acbade276919942358f8ad2506'
REPO = 'snowch-labs/course-and-lab-shared'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check(env, head, pin, current=None):
    require(env['GITHUB_REPOSITORY']==REPO and env['GITHUB_REPOSITORY_ID']=='1497718558', 'Wrong repository')
    require(head==env['GITHUB_SHA'] and len(head)==40 and all(ch in '0123456789abcdef' for ch in head), 'Wrong checkout')
    require(pin==PIN+'\n', 'Unexpected candidate inventory')
    if env['GITHUB_EVENT_NAME']=='pull_request':
        require(env['GITHUB_REF'].startswith('refs/pull/') and env['GITHUB_REF'].endswith('/merge'), 'Expected PR merge')
    else:
        require(env['GITHUB_EVENT_NAME']=='workflow_dispatch' and env['GITHUB_REF']=='refs/heads/main'
                and env['GITHUB_REF_PROTECTED']=='true' and env['GITHUB_RUN_ATTEMPT']=='1'
                and env['GITHUB_ACTOR_ID']=='147713', 'Protected owner dispatch required')
        require(env['REVIEWED_REVISION']==head==current and env['REVIEWED_INVENTORY']==PIN, 'Stale review')


def guard():
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
    tip = None
    if os.environ['GITHUB_EVENT_NAME']=='workflow_dispatch':
        tip = git('ls-remote','--exit-code','https://github.com/'+REPO+'.git','refs/heads/main').split()[0]
    require(not git('status','--porcelain'), 'Dirty checkout')
    check(os.environ,git('rev-parse','HEAD'),(candidate.HERE/'output.sha256').read_text(),tip)


def stage(work):
    original = work/'recipient'
    overlay = work/'fast'
    if original.exists() or overlay.exists():
        raise FileExistsError("Use a fresh staging directory")
    subprocess.run([sys.executable,'-B',ROOT/'platform/distribution/rc3/recipe.py',original],check=True)
    shutil.copytree(original,overlay,ignore=shutil.ignore_patterns('.git'))
    paths = candidate.inputs()
    for key, path in paths.items():
        dest = overlay/key.removeprefix('fast/')
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():
            require(candidate.sha(dest)==candidate.sha(path),'Unexpected parent override '+key)
        else:
            shutil.copyfile(path,dest)
    for name in ("output.sha256", "test_candidate.py", "recovery.py"):
        shutil.copyfile(candidate.HERE/name,overlay/"platform/fast-release"/name)


if __name__=='__main__':
    guard()
    if len(sys.argv)==2:
        stage(Path(sys.argv[1]))
