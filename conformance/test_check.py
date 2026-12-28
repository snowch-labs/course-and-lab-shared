import copy
import json
import subprocess
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import check

GUIDE = """# Guide

## Header

The header holds a home link with the course mark and name.

### Badge

Do not add a second status line,
a legend or a pill.

## Other

```
## Not a heading
```
"""


def sample():
    return {
        "schema": 1,
        "conditions": {"runner": "The course has a runner."},
        "documents": [{"path": "docs/guide.md", "prefix": "G", "follow": "Every course"}],
        "informative": {"docs/notes.md": "A record."},
        "retired": [{"id": "G-9", "reason": "Dropped."}],
        "rules": [
            {"id": "G-1", "document": "docs/guide.md", "section": "Header",
             "quote": "holds a home link with the course mark", "text": "Home link.",
             "applies_when": [], "check": "browser"},
            {"id": "G-2", "document": "docs/guide.md", "section": "Badge",
             "quote": "Do not add a second status line, a legend", "text": "One status.",
             "applies_when": ["runner"], "check": "automated", "script": "course"},
        ],
    }


class Repo:
    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "docs").mkdir()
        (root / "docs/guide.md").write_text(GUIDE)
        (root / "docs/notes.md").write_text("# Notes\n")
        return root

    def __exit__(self, *exc):
        self.tmp.cleanup()


class CheckTest(unittest.TestCase):
    def errors(self, mutate=None, root_change=None):
        data = sample()
        if mutate:
            mutate(data)
        with Repo() as root:
            if root_change:
                root_change(root)
            return check.check(root, data)

    def test_sample_passes(self):
        self.assertEqual(self.errors(), [])

    def test_quote_spanning_lines_matches(self):
        self.assertEqual(self.errors(lambda d: d["rules"][1].update(quote="second status line, a legend or a pill")), [])

    def test_subsection_text_counts_for_parent(self):
        self.assertEqual(self.errors(lambda d: d["rules"][1].update(section="Header")), [])

    def test_changed_guidance_fails(self):
        errors = self.errors(root_change=lambda r: (r / "docs/guide.md").write_text(GUIDE.replace("home link", "logo")))
        self.assertTrue(any("G-1" in e and "no longer" in e for e in errors), errors)

    def test_quote_in_another_section_fails(self):
        errors = self.errors(lambda d: d["rules"][0].update(section="Other"))
        self.assertTrue(any("no longer" in e for e in errors), errors)

    def test_renamed_heading_fails(self):
        errors = self.errors(lambda d: d["rules"][0].update(section="Heading"))
        self.assertTrue(any("no heading" in e for e in errors), errors)

    def test_heading_in_code_fence_is_ignored(self):
        errors = self.errors(lambda d: d["rules"][0].update(section="Not a heading"))
        self.assertTrue(any("no heading" in e for e in errors), errors)

    def test_short_quote_fails(self):
        errors = self.errors(lambda d: d["rules"][0].update(quote="home link"))
        self.assertTrue(any("at least" in e for e in errors), errors)

    def test_duplicate_id_fails(self):
        errors = self.errors(lambda d: d["rules"][1].update(id="G-1"))
        self.assertTrue(any("used twice" in e for e in errors), errors)

    def test_retired_id_cannot_return(self):
        errors = self.errors(lambda d: d["rules"][1].update(id="G-9"))
        self.assertTrue(any("retired" in e for e in errors), errors)

    def test_bad_id_and_prefix_fail(self):
        self.assertTrue(any("ABC-12" in e for e in self.errors(lambda d: d["rules"][0].update(id="G-01"))))
        self.assertTrue(any("prefix" in e for e in self.errors(lambda d: d["rules"][0].update(id="H-1"))))

    def test_unknown_condition_and_check_fail(self):
        self.assertTrue(any("unknown condition" in e for e in self.errors(
            lambda d: d["rules"][0].update(applies_when=["offline"]))))
        self.assertTrue(any("check must be" in e for e in self.errors(
            lambda d: d["rules"][0].update(check="robot"))))

    def test_automated_rule_needs_real_script(self):
        errors = self.errors(lambda d: d["rules"][1].update(script="tools/missing.py"))
        self.assertTrue(any("script" in e for e in errors), errors)
        errors = self.errors(lambda d: d["rules"][1].pop("script"))
        self.assertTrue(any("fields" in e for e in errors), errors)

    def test_human_rule_in_automated_document_needs_reason(self):
        with mock.patch.object(check, "AUTOMATED", ("docs/guide.md",)):
            self.assertEqual(self.errors(), [])
            human = lambda d: d["rules"][0].update(check="human")
            errors = self.errors(human)
            self.assertTrue(any("G-1: docs/guide.md is enforced by automation" in e for e in errors), errors)
            errors = self.errors(lambda d: (human(d), d["rules"][0].update(reason=" ")))
            self.assertTrue(any("G-1: reason is empty" in e for e in errors), errors)
            self.assertEqual(self.errors(lambda d: (human(d), d["rules"][0].update(
                reason="A judgement. The reviewer decides it in the pull request."))), [])

    def test_reason_only_on_human_rules(self):
        errors = self.errors(lambda d: d["rules"][1].update(reason="Not for an automated rule."))
        self.assertTrue(any("G-2: fields must be" in e for e in errors), errors)
        self.assertEqual(self.errors(lambda d: d["rules"][0].update(check="human", reason="A judgement.")), [])

    def test_unclassified_guidance_fails(self):
        errors = self.errors(root_change=lambda r: (r / "docs/new.md").write_text("# New\n"))
        self.assertTrue(any("docs/new.md is not classified" in e for e in errors), errors)

    def test_normative_document_without_rules_fails(self):
        def mutate(d):
            d["documents"].append({"path": "docs/notes.md", "prefix": "N", "follow": "Always"})
            del d["informative"]["docs/notes.md"]
        errors = self.errors(mutate)
        self.assertTrue(any("has no rules" in e for e in errors), errors)

    def test_base_requires_stable_ids(self):
        base = sample()
        data = sample()
        self.assertEqual(check.check_base(data, base), [])
        removed = copy.deepcopy(data)
        removed["rules"].pop()
        self.assertTrue(any("G-2 was removed" in e for e in check.check_base(removed, base)))
        removed["retired"].append({"id": "G-2", "reason": "Gone."})
        self.assertEqual(check.check_base(removed, base), [])
        moved = copy.deepcopy(data)
        moved["rules"][0]["document"] = "docs/other.md"
        self.assertTrue(any("moved" in e for e in check.check_base(moved, base)))
        unretired = copy.deepcopy(data)
        unretired["retired"] = []
        self.assertTrue(any("G-9" in e for e in check.check_base(unretired, base)))

    def test_ranges(self):
        self.assertEqual(check.ranges(["A-3", "A-1", "A-2", "A-5"]), "A-1 to A-3, A-5")


class RepositoryTest(unittest.TestCase):
    """The real rule list matches the guidance in this checkout."""

    def setUp(self):
        self.data = json.loads((check.ROOT / check.RULES).read_text(encoding="utf-8"))

    def test_rules_match_guidance(self):
        self.assertEqual(check.check(check.ROOT, self.data), [])

    def test_brief_is_current(self):
        self.assertEqual(check.check_brief(check.ROOT, self.data), [])

    def test_brief_links_every_document(self):
        brief = (check.ROOT / check.BRIEF).read_text(encoding="utf-8")
        for doc in self.data["documents"]:
            name = doc["path"].split("/")[-1]
            self.assertIn(name + ")", brief, doc["path"])

    def test_command_line(self):
        result = subprocess.run(["python3", "-B", str(check.ROOT / "conformance/check.py")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
