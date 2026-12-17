# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import tempfile
from unittest import TestCase

import evidence
import diagnostic_stats as report


class TestDiagnostics(TestCase):
    def test_source_and_binary(self):
        probe = evidence.run
        self.assertTrue(probe.checked(probe.HERE/'probe.c', probe.SOURCE))
        with self.assertRaises(ValueError):
            probe.checked(probe.HERE/'probe.c',probe.BINARY)
        with self.assertRaises(ValueError):
            list(evidence.parts('a.dsc','No source inventory'))
        with self.assertRaises(ValueError):
            list(evidence.parts('a.dsc','Checksums-Sha256:\n '+'0'*64+' 9 ../bad\n'))

    def test_bad_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key, value in [('ok',False),('after',1),('marks',{'misses':['base/1']})]:
                item={'ok':True,'after':0,'marks':{'misses':[],'loaded':244629504}}
                item[key]=value
                (Path(tmp)/'check.json').write_text(json.dumps(item))
                with self.assertRaises(ValueError):
                    report.load(Path(tmp),'check')

    def test_categories(self):
        self.assertEqual(report.category('wasm|42|foo10decode10candidates'),'lookup')
        self.assertEqual(report.category('wasm|42|x64_page_ffffffff00000000'),'high_pages')
        self.assertEqual(report.category('other|0|(idle)'),'idle')
        self.assertEqual(report.category('other|0|candidate'),'browser_js')

    def test_phase_validation(self):
        with self.assertRaises(ValueError):
            list(report.stages([]))
        with self.assertRaises(ValueError):
            report.kernel([['test','begin',0,0,0,0,0]])

    def test_render(self):
        for case in ['cpu','kernel','split','linker','symbols']:
            self.assertIn('const diagnosis=',evidence.run.trial(case))
