import unittest

from working_set import partition


class WorkingSet(unittest.TestCase):
    def setUp(self):
        self.trace = dict(pin="a" * 64, order=[3, 0, 7, 4, 5])
        self.record = dict(trial="split", readAhead=False, output="Hello, C!",
                           diskPin=self.trace["pin"], source=dict(chunks=1),
                           first=dict(chunks=4), steps=[
                               dict(label="first-cc", chunks=2),
                               dict(label="first-ld", chunks=1),
                               dict(label="first", chunks=0)])

    def test_excludes_boot_and_later_commands(self):
        self.assertEqual(partition(self.record, self.trace),
                         dict(object=[0, 7], link=[4], build=[0, 7, 4]))

    def test_rejects_mismatches(self):
        for change in [dict(diskPin="b" * 64), dict(readAhead=True),
                       dict(error="timeout"), dict(trial="init"),
                       dict(first=dict(chunks=5)), dict(steps=[])]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                partition({**self.record, **change}, self.trace)

    def test_rejects_invalid_indices(self):
        for order in [[3, 0, 0, 4], [3, -1, 7, 4], [3, 0, 7], [3, False, 7, 4]]:
            with self.subTest(order=order), self.assertRaises(ValueError):
                partition(self.record, dict(pin=self.trace["pin"], order=order))
