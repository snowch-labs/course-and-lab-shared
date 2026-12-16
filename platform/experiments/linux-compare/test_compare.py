"""No network, guest inputs or external packages required."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import report
import run
import stage


class PrivateImageTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.root = self.work/'trial'
        (self.root/'base').mkdir(parents=True)
        self.chunk = self.root/'base/0.bin'
        self.chunk.write_bytes(b'test block')
        digest = stage.sha(self.chunk.read_bytes())
        self.loader = self.root/'profiles.mjs'
        self.loader.write_bytes(b'test loader')
        kernel = self.root/'linux.bin'
        kernel.write_bytes(b'test kernel')
        (self.root/'index.html').write_bytes(b'<!doctype html><title>Private trial</title>')
        self.manifest = self.root/'c-dev.json'
        self.manifest.write_text(json.dumps({
            'files': {'linux.bin': stage.sha(kernel.read_bytes())},
            'base': {'parts': [digest], 'size': 10},
        }))
        pins = {p.name: stage.sha(p.read_bytes()) for p in (self.loader, self.manifest)}
        (self.work/'profiles.json').write_text(json.dumps({'musl-768': pins}))
        self.enterContext(patch.object(stage, 'HERE', self.work))
        self.enterContext(patch.object(stage, 'disk_hash', return_value=digest))
        run.validate(self.root, 'musl', '768')

    def test_wrong_label_or_memory(self):
        for kind, ram in [('musl', '256'), ('alpine', '768'), ('other', '768')]:
            with self.assertRaises(ValueError):
                run.validate(self.root, kind, ram)

    def test_replaced_input(self):
        for path in (self.chunk, self.loader, self.manifest, self.root/'linux.bin'):
            before = path.read_bytes()
            path.write_bytes(before+b'!')
            with self.assertRaises(ValueError):
                run.validate(self.root, 'musl', '768')
            path.write_bytes(before)

    def test_missing_block(self):
        self.chunk.unlink()
        with self.assertRaises(ValueError):
            run.validate(self.root, 'musl', '768')

    def test_unexpected_file_or_link(self):
        other = self.root/'extra'
        other.write_bytes(b'')
        with self.assertRaises(ValueError):
            run.validate(self.root, 'musl', '768')
        other.unlink()
        other.symlink_to(self.chunk)
        with self.assertRaises(ValueError):
            run.validate(self.root, 'musl', '768')

    def test_whole_disk_mismatch(self):
        with patch.object(stage, 'disk_hash', return_value='0'*64):
            with self.assertRaisesRegex(ValueError, 'Disk drift'):
                run.validate(self.root, 'musl', '768')

    def test_ambiguous_loader_change(self):
        for text in ('', 'old old'):
            with self.assertRaises(ValueError):
                stage.once(text, 'old', 'new')

    def test_exclude_incomplete_or_changed_reference(self):
        sample = self.work/'record.json'
        for data in ({}, {'ok': True, 'shell': {}, 'first': {}, 'kind': 'jslinux',
                          'release': 'other'}):
            sample.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                report.row(sample)
