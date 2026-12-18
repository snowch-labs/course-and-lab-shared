# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import assemble
import practice
import restart
import results
import session
import tablet


class Candidate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_pinned_index(self):
        data=(assemble.HERE/'inventory.json').read_bytes()
        self.assertEqual(assemble.digest(data),'90cc70d111e41c9172bd5bd71609e0b3fc81036126f0bec02d0536ad2d99caf4')
        files=json.loads(data)
        core=json.loads((assemble.HERE.parent/'opcode/cores.json').read_text())
        self.assertEqual(files['/v86.wasm']['sha256'],core['index'])
        self.assertEqual(sum(n.endswith('.gz') for n in files),5)

    def test_session_template_and_rejected_input(self):
        with self.assertRaisesRegex(ValueError, 'Unknown upstream'):
            session.loader(b'unapproved')
        with self.assertRaises(ValueError):
            session.section('aabb', 'a', 'b')
        self.assertEqual(assemble.digest((assemble.HERE/'session.mjs').read_bytes()),
                         'a5bcc988fafd831158a4d4108de863f9b47317d6287a8a28cbd787c091ab5fb4')
        for name in ['session.mjs', 'sessions.cjs']:
            subprocess.run(['node','--check',assemble.HERE/name],check=True)

    def test_all_disk_parts_including_tail(self):
        spec={'size':5,'parts':[assemble.digest(b'1234'),assemble.digest(b'5')]}
        manifest={'files':{},'chunk':4,'base':spec,'c-dev':spec}
        out={'/c-dev.json':json.dumps(manifest).encode()}
        for disk in ('base','c-dev'):
            (self.root/disk).mkdir()
            (self.root/disk/'0.bin').write_bytes(b'1234')
            (self.root/disk/'1.bin').write_bytes(b'5')
        assemble.inventory(self.root,out)
        for name in ('/base/0.bin','/c-dev/1.bin'):
            with self.assertRaises(ValueError):
                assemble.inventory(self.root,{**out,name:b'6'})

    def test_drift_stops_server(self):
        with patch.object(assemble,'assemble',return_value={}), \
                patch.object(assemble,'inventory',return_value={'/unknown':{}}):
            with self.assertRaisesRegex(ValueError,'inventory'):
                restart.make_routes(self.root,'')

    def test_driver_syntax(self):
        for script in (practice.driver(),restart.lesson_script()):
            subprocess.run(['node','--check','-'],input=script,text=True,check=True)

    def test_failed_or_partial_trials_do_not_export(self):
        (self.root/'direct.json').write_text('{"ok":false}')
        with self.assertRaises(ValueError):
            results.row(self.root,'direct')
        with self.assertRaises(FileNotFoundError):
            results.row(self.root,'practice')

    def test_tablet_selection(self):
        run=dict.fromkeys(tablet.FIELDS,'1')
        run.update(runtime='LZ4 Fast',ram_mib='256',method='v64',
                   first_program_ms='2',failed_requests='0')
        rows=[dict(run,utc=str(i)) for i in range(5)]
        other=[dict(run,runtime='Debian LZ4'),dict(run,ram_mib='768'),
               dict(run,method='external_manual_estimate')]
        self.assertEqual(list(tablet.summary(other+rows))[0],('prompt_ms',5,1,1,1))
        with self.assertRaises(ValueError):
            list(tablet.summary(rows+rows))
        with self.assertRaises(ValueError):
            list(tablet.summary(other+rows[1:]))

    def test_false_warm_trial(self):
        folder=self.root/'short'
        folder.mkdir()
        result=dict(name='warm',ok=True,chromium='160.0.8195.19',
                    events=dict(prompt=1,interactive=2,first=3,repeat=4),
                    bytes=50,bundles=5,reuse=dict(errors=0,rejected=0,hits=0))
        (folder/'warm.json').write_text(json.dumps(result))
        with self.assertRaises(ValueError):
            results.row(self.root,'short/warm')


if __name__=='__main__':
    unittest.main()
