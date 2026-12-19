# SPDX-License-Identifier: MIT
import hashlib
import io
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import draft


class ReviewDraft(unittest.TestCase):
    def test_source_and_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'source.tar').write_bytes(b'source')
            (root/'SHA256SUMS').write_bytes(b'inventory')
            with tarfile.open(root/'offline.tar', 'w') as archive:
                for name in ('source.tar', 'SHA256SUMS'):
                    data = (root/name).read_bytes()
                    item = tarfile.TarInfo(name)
                    item.size = len(data)
                    archive.addfile(item, io.BytesIO(data))
            with patch.object(draft, 'SOURCE', hashlib.sha256(b'source').hexdigest()):
                self.assertEqual(draft.inspect(root), hashlib.sha256(b'inventory').hexdigest())
                for name in ('source.tar', 'SHA256SUMS'):
                    old = (root/name).read_bytes()
                    (root/name).write_bytes(b'changed')
                    with self.assertRaises(SystemExit):
                        draft.inspect(root)
                    (root/name).write_bytes(old)

    def test_wrong_dispatch(self):
        env = dict(GITHUB_RUN_ID='1', GITHUB_ACTOR_ID='147713', GITHUB_REPOSITORY_ID='1497718558',
                   GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_RUN_ATTEMPT='1')
        with patch.object(draft.delivery, 'write') as write:
            for key in env:
                with patch.dict(os.environ, env | {key: 'wrong'}), self.assertRaises(SystemExit):
                    draft.main()
            write.assert_not_called()

    def test_capture_needs_protected_main_and_owner_approval(self):
        checks = Path(__file__).resolve().parents[2]/'.github/workflows/release-checks.yml'
        job = checks.read_text().split('\n  rc6-capture:\n', 1)[1]
        rule, rest = job.split('\n    runs-on:', 1)
        self.assertIn("github.ref == 'refs/heads/main' && github.ref_protected", rule)
        self.assertNotIn('feature/', rule)
        self.assertNotIn('||', rule)
        self.assertIn('\n    environment: release\n', rest.split('\n    steps:', 1)[0])

