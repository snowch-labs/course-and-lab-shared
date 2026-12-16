"""Synthetic negatives and optional private readback. Run from this directory."""
from pathlib import Path
import os
import unittest

import evidence


class KernelEvidence(unittest.TestCase):
    def test_duplicate_symbols(self):
        source = b'const short examples[] = { 0x1042, 0x1050,\n};'
        rows = [(9, b'other'), (42, b'B\x10P\x10')]
        result = evidence.match(source, 'examples', 2, rows)
        self.assertEqual(result['offset'], 42)
        self.assertEqual(rows, [(9, b'other')])
        with self.assertRaises(ValueError):
            evidence.match(source, 'examples', 2, rows)

    def test_unhandled_source_or_ambiguous_match(self):
        rows = [(2, b'B'), (3, b'B')]
        for data in (b'UNKNOWN', b'0x42', b'0x41'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                evidence.match(b'x[] = { ' + data + b'\n};', 'x', 1, rows)

    def test_checkout_refused(self):
        with self.assertRaisesRegex(ValueError, 'outside'):
            evidence.main(None, None, evidence.ROOT / 'private')

    def test_review_readback(self):
        root = os.environ.get('PRIVATE_KERNEL_REVIEW')
        if not root:
            self.skipTest('Pass PRIVATE_KERNEL_REVIEW to check the private review')
        data = (Path(root) / 'review.json').read_bytes()
        text = (Path(root) / 'candidate-comments.txt').read_bytes()
        evidence.check_review(data, text)
        for altered in [(data[:-1], text), (data, text[:-1]), (data, b'')]:
            with self.assertRaises(ValueError):
                evidence.check_review(*altered)
