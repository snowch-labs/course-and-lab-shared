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

    REASON = "A judgement on the text. The reviewer decides it in the pull request."

    def licensing(self, mutate=None, root_change=None):
        def change(d):
            d["retired"][0]["reason"] = "Replaced by G-2."
            if mutate:
                mutate(d)
        with mock.patch.object(check, "LICENSING", ("docs/guide.md",)), mock.patch.object(check, "COVERED", {}):
            return self.errors(change, root_change)

    def test_licensing_rule_needs_check_or_reason(self):
        # LC-12: in a licensing document, a rule a person checks (in a browser too) needs a reason
        def reasoned(d):
            d["rules"][0]["reason"] = self.REASON
            d["rules"][1].update(script="tools/check.py", test="tools/test_check.py::T.test_g2")

        def tools(r):
            (r / "tools").mkdir()
            (r / "tools/check.py").write_text("# enforces G-2\n")
            (r / "tools/test_check.py").write_text("class T:\n    def test_g2(self):\n        pass\n")
        self.assertEqual(self.licensing(reasoned, tools), [])
        for check_kind in ("browser", "human"):
            errors = self.licensing(lambda d: (reasoned(d), d["rules"][0].pop("reason"),
                                               d["rules"][0].update(check=check_kind)), tools)
            self.assertTrue(any("G-1: fields must be" in e and "reason" in e for e in errors), errors)
        # a reason of a few real words, not one letter or invisible characters
        for bad in ("x", "\u200b" * 30, "a b c d e f", "Judgement.\u200b\u200b"):
            errors = self.licensing(lambda d: (reasoned(d), d["rules"][0].update(reason=bad)), tools)
            self.assertTrue(any("G-1: reason needs at least" in e for e in errors), (bad, errors))
        # an automated rule names a script that names it, and a test that exists
        errors = self.licensing(lambda d: (reasoned(d), d["rules"][1].update(script="course")), tools)
        self.assertTrue(any("G-2: a licensing rule cannot leave its check to the course" in e for e in errors), errors)
        errors = self.licensing(reasoned, lambda r: (tools(r), (r / "tools/check.py").write_text("# nothing\n")))
        self.assertTrue(any("G-2: tools/check.py does not name G-2" in e for e in errors), errors)
        errors = self.licensing(lambda d: (reasoned(d), d["rules"][1].pop("test")), tools)
        self.assertTrue(any("G-2: fields must be" in e and "test" in e for e in errors), errors)
        for test, what in (("tools/test_check.py::T.test_other", "has no test T.test_other"),
                           ("tools/test_check.py::U.test_g2", "has no test U.test_g2"),
                           ("tools/missing.py::T.test_g2", "does not exist"), ("tools/test_check.py", "must look like")):
            errors = self.licensing(lambda d: (reasoned(d), d["rules"][1].update(test=test)), tools)
            self.assertTrue(any(f"G-2: " in e and what in e for e in errors), (test, errors))

    def test_reason_and_test_only_where_they_belong(self):
        errors = self.errors(lambda d: d["rules"][1].update(reason=self.REASON))
        self.assertTrue(any("G-2: fields must be" in e for e in errors), errors)
        errors = self.errors(lambda d: d["rules"][0].update(test="docs/x.py::A.b"))
        self.assertTrue(any("G-1: fields must be" in e for e in errors), errors)
        self.assertEqual(self.errors(lambda d: d["rules"][0].update(check="human", reason=self.REASON)), [])

    def test_licensing_documents_are_pinned(self):
        # LC-12 holds only while these lists name every licensing document
        self.assertEqual(check.LICENSING, ("docs/licensing-checklist.md", "docs/licence-compliance-and-remediation.md",
                                           "docs/licensing/source-distribution.md"))
        self.assertEqual(check.COVERED, {
            "docs/licensing-checklist.md": (),
            "docs/licence-compliance-and-remediation.md": (),
            "docs/licensing/source-distribution.md": ("Distribution examples checked on 2026-12-16", "Browser examples"),
        })
        self.assertEqual(check.EXEMPT, ("**Example record.**", "| Nothing beyond the rules above |",
                                        "**For private reports**"))
        data = json.loads((check.ROOT / check.RULES).read_text(encoding="utf-8"))
        for doc in data["documents"]:
            if doc["prefix"] in ("LC", "LCR", "SD") or "licen" in doc["path"]:
                self.assertIn(doc["path"], check.LICENSING)

    def test_checklist_item_without_rule_fails(self):
        # LC-12: a rule written in the checklist without an entry in rules.json fails
        def add(text):
            return lambda r: (r / "docs/guide.md").write_text(GUIDE + text)
        with mock.patch.object(check, "COVERED", {"docs/guide.md": ("Other",)}):
            # an item in a section that only records evidence needs no rule
            self.assertEqual(self.errors(root_change=add("\n- A record of what was seen.\n")), [])
        with mock.patch.object(check, "COVERED", {"docs/guide.md": ()}):
            base = self.errors(mutate=lambda d: d["rules"].append(
                {"id": "G-3", "document": "docs/guide.md", "section": "Other", "quote": "Not a heading at all here",
                 "text": "x.", "applies_when": [], "check": "browser"}), root_change=add("\nNot a heading at all here.\n"))
            self.assertEqual(base, [])
            for text in ("\n- **Never ship a page whose author objects to it.**\n",
                         "\n| Kind | Licence |\n| --- | --- |\n| Vendor | Link only, never shipped |\n",
                         "\n**A rule in bold.** With more words.\n", "\n* A rule in a starred list.\n",
                         "\n1. A rule in a numbered list,\n   over two lines.\n"):
                errors = self.errors(root_change=add(text))
                self.assertTrue(any("has no rule in rules.json" in e for e in errors), (text, errors))
            # a table's header row and an exempt item need no rule
            self.assertEqual(self.errors(root_change=add("\n| Kind | Licence |\n| --- | --- |\n\n**Example record.** Text.\n")), [])

    def test_retired_licensing_rule_names_successor_or_decision(self):
        # LC-12: a licensing rule cannot leave quietly
        reasoned = lambda d: d["rules"][0].update(check="human", reason=self.REASON)
        with mock.patch.object(check, "LICENSING", ("docs/guide.md",)), mock.patch.object(check, "COVERED", {}):
            errors = self.errors(reasoned)  # the sample's G-9 says only "Dropped."
            self.assertTrue(any("retired G-9: a licensing rule's retirement must name" in e for e in errors), errors)
            for reason in ("Replaced by G-2.", "Dropped by the owner: https://github.com/o/r/issues/7",
                           "See https://github.com/o/r/pull/12.", "docs/licensing/decisions.md#retiring-superseded-versions"):
                errors = self.errors(lambda d: (reasoned(d), d["retired"][0].update(reason=reason)))
                self.assertFalse(any("retired G-9" in e for e in errors), (reason, errors))
            for reason in ("No longer needed here.", "Replaced by G-9.", "Replaced by X-4, which does not exist."):
                errors = self.errors(lambda d: (reasoned(d), d["retired"][0].update(reason=reason)))
                self.assertTrue(any("retired G-9" in e for e in errors), (reason, errors))
        self.assertEqual(self.errors(), [])  # outside the licensing documents, any reason will do

    def test_moved_licensing_rule_keeps_its_reason(self):
        # LC-12: retiring a licensing rule and adding it to another document keeps the requirement
        base = sample()
        base["rules"][0]["reason"] = self.REASON
        base["rules"][0]["check"] = "human"
        data = sample()
        data["documents"].append({"path": "docs/notes.md", "prefix": "N", "follow": "Every course"})
        data["retired"].append({"id": "G-1", "reason": "Moved to N-1."})
        moved = dict(base["rules"][0], id="N-1", document="docs/notes.md")
        moved.pop("reason")
        data["rules"][0] = moved
        with mock.patch.object(check, "LICENSING", ("docs/guide.md",)):
            errors = check.check_base(data, base)
            self.assertTrue(any("N-1: it was licensing rule G-1" in e for e in errors), errors)
            data["retired"][-1]["reason"] = "Dropped."
            errors = check.check_base(data, base)  # found by its quote, without the id
            self.assertTrue(any("N-1: it was licensing rule G-1" in e for e in errors), errors)
            moved["reason"] = self.REASON
            self.assertEqual(check.check_base(data, base), [])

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
