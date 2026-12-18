"""Offline negative cases for the experiment harness."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import bench
import plan
import report


class Controls(TestCase):
    def test_wrong_site(self):
        with TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                bench.loader(Path(root),'stock',{})

    def test_disk_drift(self):
        with TemporaryDirectory() as root, patch.dict('os.environ',TRIAL_DISKS=root):
            p = Path(root)
            (p/'direct.sqfs').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Disk pin'):
                bench.replace_disk(p,'direct','',{})

    def test_variant_binding(self):
        with self.assertRaises(ValueError):
            plan.plan([dict(name='stock',ok=True,profile='c-dev')])

    def test_boot_only(self):
        r = dict(name='lean+direct', ok=True, profile='c-dev', events={'ping':100},
                 blocks=[['base/0',1,1],['base/7',2,1],['base/4',3,1],
                         ['base/4',5,1],['c-dev/5',120,1]])
        self.assertEqual(plan.plan([r]), {'base':[4,7],'c-dev':[]})

    def test_failed_results_remain_visible(self):
        with TemporaryDirectory() as root:
            path = Path(root)
            (path/'01.json').write_text(json.dumps(dict(name='trial')))
            (path/'02.json').touch()
            out = io.StringIO()
            report.extract(path,out)
            self.assertEqual(out.getvalue().count('failed'),2)
