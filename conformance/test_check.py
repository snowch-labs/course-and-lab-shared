import copy
import hashlib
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

    SKIPPED = {  # SHA-256 of each skipped section's text, whitespace normalised
        "Distribution examples checked on 2026-12-16": "ba8ad0222ca216eccc649a3bfb075f9518304c3e43e00f6f3309a175a97ccb1a",
        "Browser examples": "0cd8b434230dadfad1a25c170ab9adafc18937c734fda52174c4c32cf90f009d",
    }

    def test_skipped_sections_are_pinned(self):
        # LC-12: a skipped section records evidence only. Any edit to it changes this hash, so the
        # change must come with a deliberate update here, after checking that it adds no rule
        path = "docs/licensing/source-distribution.md"
        self.assertEqual(set(check.COVERED[path]), set(self.SKIPPED))
        text = (check.ROOT / path).read_text(encoding="utf-8")
        found = {title: hashlib.sha256(check.norm(body).encode()).hexdigest()
                 for level, title, body in check.sections(text) if title in self.SKIPPED and level == 2}
        self.assertEqual(found, self.SKIPPED)

    def test_skipped_section_ends_at_next_level_two_heading(self):
        text = "# T\n## Skip\n- a\n### Sub\n- b\n## Next\n- c\n### Skip\n- d\n"
        kept = check.without_sections(text, ("Skip",))
        self.assertNotIn("- a", kept)
        self.assertNotIn("- b", kept)
        self.assertIn("- c", kept)
        self.assertIn("- d", kept)  # only a level-2 heading starts a skip

    def test_skipped_title_must_be_one_level_two_heading(self):
        self.assertEqual(check.skipped_section_problems("d.md", "## Skip\n- a\n", ("Skip",)), [])
        for text in ("## Skip\n## Other\n### Skip\n", "## Skip\n## Skip\n", "### Skip\n", "## Other\n"):
            with self.subTest(text=text):
                self.assertTrue(check.skipped_section_problems("d.md", text, ("Skip",)))

    def test_check_refuses_a_repeated_skipped_title(self):
        # check() itself must apply the rule: a second section of a skipped title hides its items
        def repeat(r):
            (r / "docs/guide.md").write_text(GUIDE + "\n## Other\n\n- A new obligation without a rule.\n")
        with mock.patch.object(check, "COVERED", {"docs/guide.md": ("Other",)}):
            errors = self.errors(root_change=repeat)
        self.assertTrue(any('skipped section "Other" must be exactly one' in e for e in errors), errors)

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
        def change(reason):
            def mutate(d):
                d["rules"][0].update(check="human", reason=self.REASON)
                d["rules"].append({"id": "N-1", "document": "docs/notes.md", "section": "Notes", "quote": "x" * 20,
                                   "text": "x.", "applies_when": [], "check": "human"})
                if reason is not None:
                    d["retired"][0]["reason"] = reason
            return mutate

        def decisions(r):
            (r / "docs/licensing").mkdir()
            (r / "docs/licensing/decisions.md").write_text("# Decisions\n\n## Retiring superseded versions\n")

        def retired_errors(reason):
            with mock.patch.object(check, "LICENSING", ("docs/guide.md",)), mock.patch.object(check, "COVERED", {}):
                return [e for e in self.errors(change(reason), decisions) if e.startswith("retired G-9")]
        self.assertTrue(retired_errors(None))  # the sample's G-9 says only "Dropped."
        for reason in ("Replaced by G-2.", "Dropped by the owner: https://github.com/snowch-labs/network-lab/issues/7",
                       "See https://github.com/snowch-labs/course-and-lab-shared/pull/12.",
                       "See docs/licensing/decisions.md#retiring-superseded-versions"):
            self.assertEqual(retired_errors(reason), [], reason)
        for reason, what in (("No longer needed here.", "must name"), ("Replaced by G-9.", "must name"),
                             ("Replaced by X-4, which does not exist.", "must name"),
                             ("Replaced by N-1, outside the licensing documents.", "must name"),
                             ("See https://github.com/someone/else/issues/1.", "must name"),
                             ("See licensing/decisions.md#nothing-here.", "has no heading #nothing-here")):
            errors = retired_errors(reason)
            self.assertTrue(any(what in e for e in errors), (reason, errors))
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


class WhatFailsTest(unittest.TestCase):
    """The guard on the list of failures that LC-27 points to."""

    TEST_FILE = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_one(self):\n        pass\n"
    REF = "Test: `platform/licence-check/test_x.py::T.test_one`."
    OLD = "LC-27 was added on 2026-12-30,\n  with the owner's approval."

    def readme(self, items):
        return "# Check\n\n## What fails\n\nIntro.\n\n" + "".join(f"- {item}\n" for item in items) + "\n## Next\n"

    def changes(self, *entries, other=()):
        """A conformance README whose list of changes holds entries, and another list that holds other."""
        return ("# Conformance\n\nThe list was seeded from the audit. Changes from the audit:\n\n"
                + "".join(f"- {entry}\n" for entry in ("G-1 was added.", *entries))
                + "\n## What the check does\n\n" + "".join(f"- {entry}\n" for entry in ("It fails.", *other)))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "platform/licence-check").mkdir(parents=True)
        (self.root / "conformance").mkdir()
        (self.root / "platform/licence-check/test_x.py").write_text(self.TEST_FILE)
        self.rule('The check fails on everything platform/licence-check/README.md lists under "What fails".')
        self.write([f"A failure.\n  {self.REF}"], self.changes(self.OLD))
        today = mock.patch.object(check, "today", return_value=check.datetime.date(2026, 12, 31))
        today.start()
        self.addCleanup(today.stop)

        def git(*args):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                           cwd=self.root, check=True, capture_output=True)
        self.git = git
        git("init", "-q")
        git("add", ".")
        git("commit", "-q", "-m", "base")

    def tearDown(self):
        self.tmp.cleanup()

    def rule(self, text):
        rules = [{"id": "LC-1", "text": "Reviewed."}] + ([{"id": "LC-27", "text": text}] if text else [])
        (self.root / check.RULES).write_text(json.dumps({"rules": rules}))

    def section(self, body):
        """Write the README with body as the "What fails" section."""
        (self.root / check.WHAT_FAILS[0]).write_text(f"# Check\n\n## What fails\n\n{body}\n## Next\n")

    def write(self, items=None, readme=None):
        if items is not None:
            (self.root / check.WHAT_FAILS[0]).write_text(self.readme(items))
        if readme is not None:
            (self.root / check.README).write_text(readme)

    def change(self):
        """Change the list, so that it needs an entry."""
        self.write([f"A failure.\n  {self.REF}", f"Another. {self.REF}"])

    def problems(self):
        return "\n".join(check.what_fails_change_problems(self.root, "HEAD"))

    def test_every_item_names_a_test_that_exists(self):
        self.assertEqual(check.what_fails_problems(self.root), [])
        for items, message in (
                (["A failure with no test."], "an item names no test"),
                (["A failure. Test: `platform/licence-check/test_x.py::T.test_two`."], "has no test T.test_two"),
                (["A failure. Test: `platform/licence-check/test_y.py::T.test_one`."], "does not exist"),
                ([], "lists no failures")):
            with self.subTest(message=message):
                self.write(items)
                self.assertIn(message, "\n".join(check.what_fails_problems(self.root)))

    def test_every_list_marker_starts_an_item(self):
        for marker in ("* ", "+ ", "1. ", "12) ", "  - ", "    * "):
            with self.subTest(marker=marker):
                (self.root / check.WHAT_FAILS[0]).write_text(
                    f"# Check\n\n## What fails\n\n- A failure. {self.REF}\n{marker}A failure with no test.\n\n## Next\n")
                self.assertIn("an item names no test: A failure with no test.",
                              "\n".join(check.what_fails_problems(self.root)))

    def test_section_must_exist(self):
        (self.root / check.WHAT_FAILS[0]).write_text("# Check\n\n## Other\n")
        self.assertIn('no "## What fails" section', "\n".join(check.what_fails_problems(self.root)))

    def test_heading_appears_once(self):
        for second in ("## What fails", "### What fails", "## What Fails (more)"):
            with self.subTest(second=second):
                (self.root / check.WHAT_FAILS[0]).write_text(
                    f"# Check\n\n## What fails\n\n- A failure. {self.REF}\n\n## Next\n\n{second}\n\n- Other. {self.REF}\n")
                self.assertIn('"What fails" is a heading 2 times', "\n".join(check.what_fails_problems(self.root)))

    def test_unchanged_section_needs_no_entry(self):
        self.write(readme=self.changes(self.OLD, "G-2 was added on 2026-12-31."))
        self.assertEqual(self.problems(), "")
        self.write([f"A failure.\n    {self.REF}"])
        self.assertEqual(self.problems(), "", "spaces alone are no change")

    def test_change_needs_a_dated_entry_naming_lc27(self):
        self.change()
        for entries in ((), ("LC-27 was reworded.",), ("LC-1 was reworded on 2026-12-31.",),
                        ("LC-270 was reworded on 2026-12-31.",), ("LC-27 was reworded on 2026-13-45.",)):
            with self.subTest(entries=entries):
                self.write(readme=self.changes(self.OLD, *entries))
                self.assertIn("needs the owner's approval", self.problems())
        self.write(readme=self.changes(self.OLD, "LC-27 was reworded on 2026-12-31,\n  with the owner's approval."))
        self.assertEqual(self.problems(), "")

    def test_an_edited_old_entry_does_not_count(self):
        self.change()
        self.write(readme=self.changes("LC-27 was added on 2026-12-30, again,\n  with the owner's approval."))
        problems = self.problems()
        self.assertIn("a dated LC-27 entry at HEAD was changed or removed", problems)
        self.assertIn("needs the owner's approval", problems)
        self.write(readme=self.changes("LC-27 was added on 2026-12-31, with the owner's approval."))
        self.assertIn("changed or removed", self.problems())

    def test_old_entries_stay_and_the_new_one_is_not_older(self):
        self.change()
        self.write(readme=self.changes("LC-27 was reworded on 2026-12-31."))
        self.assertIn("changed or removed", self.problems(), "the new entry replaced the old one")
        self.write(readme=self.changes(self.OLD, "LC-27 was reworded on 2026-12-29."))
        self.assertIn("is dated 2026-12-29, before the latest LC-27 entry at HEAD (2026-12-30)", self.problems())
        self.write(readme=self.changes(self.OLD, "LC-27 was reworded again on 2026-12-30."))
        self.assertEqual(self.problems(), "", "the same day is not earlier")
        self.write(readme=self.changes("LC-27 was added on 2026-12-30, with the owner's\n  approval.",
                                       "LC-27 was reworded on 2027-01-01."))
        self.assertEqual(self.problems(), "", "an old entry may be rewrapped")

    def test_only_the_list_of_changes_counts(self):
        self.change()
        self.write(readme=self.changes(self.OLD, other=["LC-27 was reworded on 2026-12-31."]))
        self.assertIn("needs the owner's approval", self.problems())
        self.write(readme="# Conformance\n\n- LC-27 was reworded on 2026-12-31.\n")
        self.assertIn("no list of changes", self.problems())

    def test_entry_dated_after_tomorrow_fails(self):
        self.change()
        self.write(readme=self.changes(self.OLD, "LC-27 was reworded on 2027-01-02."))
        self.assertIn("is dated 2027-01-02, after tomorrow (2027-01-01, UTC)", self.problems())
        self.write(readme=self.changes(self.OLD, "LC-27 was reworded on 2099-01-01."))
        self.assertIn("after tomorrow", self.problems())
        self.write(readme=self.changes(self.OLD, "LC-27 was reworded on 2027-01-01."))
        self.assertEqual(self.problems(), "", "tomorrow is allowed, for time zones ahead of UTC")

    def test_hidden_or_nested_entries_do_not_count(self):
        """Entries a reader cannot see, in comments or code, do not count; nor do nested items or lines
        indented 4 spaces: an entry is a top-level item whose lines are indented 2 spaces."""
        self.change()
        for hidden in ("```\n- LC-27 was reworded on 2026-12-31.\n```",
                       "~~~~ text\n- LC-27 was reworded on 2026-12-31.\n~~~~",
                       "<!--\n- LC-27 was reworded on 2026-12-31.\n-->",
                       "<!-- LC-27 2026-12-31 --> A note on GPU courses.",
                       "A note <!-- LC-27 --> on GPU courses, 2026-12-31.",
                       "A note on GPU courses.\n    LC-27 2026-12-31",
                       "\n    - LC-27 was reworded on 2026-12-31.",
                       "    - LC-27 was reworded on 2026-12-31.",
                       "\t- LC-27 was reworded on 2026-12-31."):
            with self.subTest(hidden=hidden):
                readme = self.changes(self.OLD).replace("\n## What the check does",
                                                        ("- " if hidden.startswith(("<!-- LC", "A note")) else "")
                                                        + hidden + "\n\n## What the check does")
                self.write(readme=readme)
                self.assertIn("needs the owner's approval", self.problems())
        self.write(readme=self.changes(self.OLD, "LC-27 was reworded on 2026-12-31. <!-- seen by -->"))
        self.assertEqual(self.problems(), "", "a comment beside a visible entry does no harm")

    def test_heading_in_every_form_counts(self):
        first = f"- A failure. {self.REF}\n\n## Next\n\n"
        for second in ("What fails\n==========", "What fails\n----------", "## What fails ##",
                       "<h2>What fails</h2>", '<h3 class="x">What&nbsp;fails</h3>', "## What&nbsp;fails",
                       "## What&#32;fails", "#### *What* fails"):
            with self.subTest(second=second):
                self.section(first + second + f"\n\n- Other with no test.\n")
                self.assertIn('"What fails" is a heading 2 times', "\n".join(check.what_fails_problems(self.root)))
        self.section(first + "```\n## What fails\n```\n<!-- <h2>What fails</h2> -->\nWhat failed\n---\n")
        self.assertEqual(check.what_fails_problems(self.root), [], "code, comments and other words do not count")

    def test_section_holds_only_items_and_paragraphs_that_name_tests(self):
        intro = "An introduction.\n\nAnd more of it.\n\n### A group\n\n"
        self.section(intro + f"- A failure. {self.REF}\n\nA paragraph that names {self.REF}\n")
        self.assertEqual(check.what_fails_problems(self.root), [])
        for body, message in (
                ("Also, a file fails on Tuesdays.\n", "a paragraph names no test"),
                ("> - A quoted failure with no test.\n", "holds only ### subheadings, list items and paragraphs"),
                (f"> - A quoted failure. {self.REF}\n", "holds only ### subheadings, list items and paragraphs"),
                ("<ul><li>An HTML failure with no test</li></ul>\n", "HTML in the list"),
                (f"- A failure <span hidden>no</span>. {self.REF}\n", "HTML in the list"),
                ("```\nA failure in code.\n```\n", "holds only ### subheadings, list items and paragraphs"),
                ("    A failure in indented code.\n", "holds only ### subheadings, list items and paragraphs")):
            with self.subTest(body=body[:30]):
                self.section(intro + f"- A failure. {self.REF}\n\n" + body)
                self.assertIn(message, "\n".join(check.what_fails_problems(self.root)))
        self.section(intro + f"- `Copyright <holder>` is code. {self.REF}\n")
        self.assertEqual(check.what_fails_problems(self.root), [], "a tag in a code span is text")

    def test_lc27_must_name_the_list(self):
        for text, message in (('The check fails on everything in "What fails".', "no longer names"),
                              ("The check fails on platform/licence-check/README.md.", "no longer names"),
                              ("", "no rule LC-27")):
            with self.subTest(text=text):
                self.rule(text)
                self.assertIn(message, "\n".join(check.what_fails_problems(self.root)))

    def test_section_added_where_there_was_none(self):
        (self.root / check.WHAT_FAILS[0]).write_text("# Check\n")
        self.git("commit", "-qam", "none")
        self.write([f"New. {self.REF}"])
        self.assertTrue(self.problems())
        self.write(readme=self.changes(self.OLD, "LC-27 got its list on 2026-12-31."))
        self.assertEqual(self.problems(), "")

    def test_shared_readme_passes(self):
        self.assertEqual(check.what_fails_problems(check.ROOT), [])
        self.assertTrue(check.changes_list((check.ROOT / check.README).read_text(encoding="utf-8")))
        self.assertTrue(check.dated_entries((check.ROOT / check.README).read_text(encoding="utf-8"), "LC-27"))


if __name__ == "__main__":
    unittest.main()
