"""Exercise source review fixtures during the existing read-only preflight."""
from pathlib import Path
import subprocess
import sys
import unittest


class Correspondence(unittest.TestCase):
    def test_offline_review(self):
        review = Path(__file__).resolve().parents[2] / 'correspondence'
        subprocess.run([sys.executable, '-B', '-m', 'unittest', '-v', 'test_review'],
                       cwd=review, check=True)
