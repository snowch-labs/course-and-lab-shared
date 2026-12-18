# SPDX-License-Identifier: MIT
from bisect import bisect_left, bisect_right
from pathlib import Path
import tempfile
from unittest import TestCase

import index
import records
import storage
import trial


class Checks(TestCase):
    def test_span(self):
        keys=[0,0,1,64,255,256,256,511,0xf20fff,0xffffffff]
        banks=[0,1,0xf20f,0xffffff]
        rows=index.offsets(keys,banks)
        for bank,row in zip(banks,rows,strict=True):
            for low in range(256):
                k=(bank<<8)|low
                self.assertEqual((row[low],row[low+1]),(bisect_left(keys,k),bisect_right(keys,k)))
        for invalid in [[],[7,2],[1]*65536]:
            with self.assertRaises(ValueError):
                index.offsets(invalid,banks)

    def test_bad_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'row'
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                index.checked(path,index.TABLE)
            with self.assertRaises(ValueError):
                storage.validated(path,storage.MANIFEST)
            root=Path(tmp)/'index'
            root.mkdir()
            (root/'a.wasm').write_bytes(b'bad')
            with self.assertRaises(ValueError):
                trial.core(Path(tmp),'index')

    def test_scope(self):
        self.assertEqual(set(trial.CASES),set(range(21)))
        for n in [0,17,21]:
            with self.assertRaises(ValueError):
                storage.flags(n)
        self.assertEqual(storage.flags(18),['-b','65536'])
        self.assertEqual(storage.flags(19).count('-true-action'),1)
        self.assertEqual(storage.flags(20).count('-true-action'),5)

    def test_incomplete_results(self):
        with self.assertRaises(ValueError):
            records.parse({'ok':False},1,'ram')
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                records.export(Path(tmp),Path(tmp),['confirm'])

    def test_attribution(self):
        dx={'cpu':{key:{'wasm|4|decode10candidates':3,'other|0|(idle)':1,
                        'wasm|5|pages13execute_inner':2}
                   for key in ['init','handoff','shell','first','repeat']}}
        rows={row['phase']:row for row in records.profile(dx)}
        self.assertEqual(rows['shell']['samples'],18)
        self.assertEqual(rows['shell']['lookup'],9)
        self.assertEqual(rows['first']['dispatch'],2)
        self.assertEqual(rows['init']['samples'],6)

    def test_demand_record_guards(self):
        row=dict(ok=True,name='1',profile='full',chromium='160.0.8195.19',
                 stats={'first':[1]*2+[0],'repeat':[1]*2+[0]},
                 marks={'loaded':0,'misses':['base/0']},blocks=['base/0'],after=1,
                 module=[False,1,1],cacheHits=0)
        for override in [dict(cacheHits=1),dict(module=[True,0,1]),dict(blocks=[]),
                         dict(chromium='changed'),dict(after=0),dict(name='0')]:
            with self.assertRaises(ValueError):
                records.parse({**row,**override},1,'demand')

    def test_private_targets(self):
        from io import BytesIO
        name=storage.TARGETS[0]
        data=(name+' R 0 755 0 0 4 0 0\n#\n# START OF DATA - DO NOT MODIFY\n#\n').encode()+b'abcd'
        with tempfile.TemporaryDirectory() as space:
            root=Path(space)
            for bad in [data[:-1],data.replace(b' R ',b' S '),data.replace(b'cc1',b'cc2')]:
                with self.assertRaises(ValueError):
                    storage.materialize(BytesIO(bad),root,19)
            self.assertEqual(storage.materialize(BytesIO(data),root,19),[name])
            self.assertEqual((root/name).read_bytes(),b'abcd')
