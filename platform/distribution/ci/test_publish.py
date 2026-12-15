"""Exercise the protected publisher with tiny assets and offline command doubles."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent

GH = r'''#!/bin/bash
set -eu
case "$*" in
  *'/git/matching-refs/tags/v0.1.0-rc.2')
    if [[ $CASE == tag ]]; then echo '[{"ref":"refs/tags/v0.1.0-rc.2"}]'; else echo '[]'; fi ;;
  *'/releases?per_page=100')
    echo '[{"tag_name":"v0.1.0-rc.1"}]'
    if [[ $CASE == draft ]]; then echo '[{"tag_name":"v0.1.0-rc.2"}]'; fi ;;
  'api --method POST '*'/releases '*)
    [[ "$*" == *'tag_name=v0.1.0-rc.2'*'target_commitish=reviewed'*'draft=true'*'prerelease=true'* ]]
    echo create >> events
    echo 123 ;;
  *'/releases/123 --jq .assets|length') echo 0 ;;
  *'/releases/123')
    sha=$(cut -d' ' -f1 SHA256SUMS)
    if [[ $CASE == mismatch ]]; then sha=wrong; fi
    jq -n --rawfile body release-notes.md --arg sha "$sha" --arg sum "$(sha256sum SHA256SUMS | cut -d' ' -f1)" \
      '{draft:true, prerelease:true, target_commitish:"reviewed", tag_name:"v0.1.0-rc.2", body:$body,
        assets:[{name:"v64-c-dev-0.1.0-rc.2.tar",state:"uploaded",digest:("sha256:"+$sha)},
                {name:"SHA256SUMS",state:"uploaded",digest:("sha256:"+$sum)}]}' ;;
  'api --method PATCH '*'/releases/123 '*)
    [[ "$*" == *'draft=false'*'prerelease=true'*'make_latest=false'* ]]
    echo publish >> events ;;
  *'/commits/v0.1.0-rc.2 --jq .sha') echo reviewed ;;
  *) exit 1 ;;
esac
'''

CURL = r'''#!/bin/bash
set -eu
url=${!#}
case "$url" in
  "https://uploads.github.com/repos/$GITHUB_REPOSITORY/releases/123/assets?name="*)
    echo "upload ${url##*=}" >> events ;;
  "https://github.com/$GITHUB_REPOSITORY/releases/download/v0.1.0-rc.2/"*)
    echo "read ${url##*/}" >> events
    cat "${url##*/}" ;;
  *) exit 1 ;;
esac
'''


class Publisher(unittest.TestCase):
    def simulate(self, case):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pin, name = (HERE.parent / 'rc2/SHA256SUMS').read_text().strip().split('  ')
            data = b'local test only'
            sha = hashlib.sha256(data).hexdigest()
            (root / name).write_bytes(data)
            (root / 'SHA256SUMS').write_text(f'{sha}  {name}\n')
            for file in ('publish.sh', 'release-notes.md'):
                source = (HERE / file).read_text()
                self.assertIn(pin, source)
                (root / file).write_text(source.replace(pin, sha))
            # Approval policy is tested separately in test_gate.py.
            (root / 'gate.py').write_text('import os, sys\nsys.exit(os.environ["CASE"] == "denied")')
            for tool, body in [('gh', GH), ('curl', CURL)]:
                (root / tool).write_text(body)
                (root / tool).chmod(0o700)
            events = root / 'events'
            events.touch()
            env = dict(PATH=tmp + os.pathsep + os.environ['PATH'], CASE=case,
                       GITHUB_ACTIONS='true', GITHUB_EVENT_NAME='workflow_dispatch',
                       GITHUB_REPOSITORY='snowch-labs/course-and-lab-shared',
                       GITHUB_REF='refs/heads/main', GITHUB_SHA='reviewed', GH_TOKEN='dummy', OUT=tmp)
            result = subprocess.run(['bash', 'publish.sh'], cwd=root, env=env,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode == 0, case == 'success', result.stderr)
            return events.read_text().splitlines()

    def test_release(self):
        self.assertEqual(self.simulate('success'), [
            'create', 'upload v64-c-dev-0.1.0-rc.2.tar', 'upload SHA256SUMS', 'publish',
            'read SHA256SUMS', 'read v64-c-dev-0.1.0-rc.2.tar'])

    def test_rejections(self):
        for case in ('denied', 'tag', 'draft'):
            with self.subTest(case=case):
                self.assertEqual(self.simulate(case), [])
        self.assertEqual(self.simulate('mismatch'), [
            'create', 'upload v64-c-dev-0.1.0-rc.2.tar', 'upload SHA256SUMS'])
