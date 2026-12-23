import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import validate

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))
ISSUE = "https://github.com/snowch-labs/example-course/issues/3"

LESSONS = ["first/lesson-1", "first/lesson-2", "first/task"]


def answers(profile=None):
    """A passing answer file for a course with the given conditions."""
    profile = profile or {name: False for name in RULES["conditions"]}
    return {
        "schema": 1,
        "shared_revision": "0" * 40,
        "profile": profile,
        "answers": {
            rule["id"]: {"verdict": "meets", "evidence": "Checked in review.",
                         **({"lessons": list(LESSONS)} if rule.get("scope") == "lessons" else {})}
            for rule in RULES["rules"] if validate.applicable(rule, profile)
        },
    }


class ValidateTest(unittest.TestCase):
    def errors(self, data):
        return validate.validate(data, RULES, LESSONS)[0]

    def lesson_answer(self, **fields):
        data = answers()
        data["answers"]["CDG-9"].update(fields)
        return self.errors(data)

    def test_a_new_or_removed_lesson_makes_the_answer_old(self):
        data = answers()
        errors = validate.validate(data, RULES, LESSONS + ["second/lesson-1"])[0]
        self.assertIn("CDG-9: not read for this answer: second/lesson-1", errors)
        self.assertFalse([e for e in errors if e.startswith("HC-")], "other rules keep their answers")
        errors = validate.validate(data, RULES, LESSONS[:2])[0]
        self.assertIn("CDG-9: not a lesson of this course: first/task", errors)
        for lessons in (None, "all", ["first/lesson-1"] * 2, [1]):
            self.assertTrue(any(e.startswith("CDG-9: lessons must list") for e in self.lesson_answer(lessons=lessons)), lessons)

    def test_exceptions(self):
        gap = {"first/lesson-2": "Uses \"header\" before it is explained"}
        self.assertEqual(self.lesson_answer(verdict="partly", exceptions=gap, issue=ISSUE), [])
        self.assertTrue(any("cannot have exceptions" in e for e in self.lesson_answer(exceptions=gap)))
        self.assertTrue(any("needs exceptions" in e for e in self.lesson_answer(verdict="partly", issue=ISSUE)))
        self.assertTrue(any("not in lessons" in e for e in self.lesson_answer(
            verdict="partly", issue=ISSUE, exceptions={"other/lesson-9": "x"})))
        data = answers()
        data["answers"]["HC-1"]["lessons"] = LESSONS
        self.assertTrue(any("only a rule about lessons" in e for e in self.errors(data)))

    def test_meets_does_not_admit_a_gap(self):
        for text in ("The one word that comes early is variable.", "One weak place: after a crash the hint is general.",
                     "Whether each question is hard enough is for a person.", "Holds except for lesson 2."):
            self.assertTrue(any("but the evidence says" in e for e in self.lesson_answer(evidence=text)), text)
        for text in ("The 8 px gap is measured.", "Lists every exception that the program can raise.", "A missing file is reported."):
            self.assertEqual(self.lesson_answer(evidence=text), [], text)

    def test_complete_file_passes(self):
        self.assertEqual(self.errors(answers()), [])
        everything = {name: True for name in RULES["conditions"]}
        self.assertEqual(self.errors(answers(everything)), [])

    def test_conditions_select_rules(self):
        plain = answers()
        self.assertNotIn("SE-3", plain["answers"])
        self.assertIn("CDG-1", plain["answers"])
        runner = answers({**plain["profile"], "managed-environment": True})
        self.assertIn("SE-3", runner["answers"])

    def test_missing_applicable_answer_fails(self):
        data = answers()
        del data["answers"]["HC-1"]
        self.assertTrue(any(e.startswith("HC-1 applies") for e in self.errors(data)))

    def test_unknown_and_retired_ids_fail(self):
        data = answers()
        data["answers"]["HC-99"] = {"verdict": "meets", "evidence": "x"}
        data["answers"]["SE-19"] = {"verdict": "meets", "evidence": "x"}
        errors = self.errors(data)
        self.assertTrue(any("HC-99 is not a rule" in e for e in errors), errors)
        self.assertTrue(any("SE-19 is retired" in e for e in errors), errors)

    def test_unmet_rule_needs_issue(self):
        for verdict in validate.UNMET:
            data = answers()
            data["answers"]["HC-1"] = {"verdict": verdict, "evidence": "No home link."}
            self.assertTrue(any("needs a linked issue" in e for e in self.errors(data)), verdict)
            data["answers"]["HC-1"]["issue"] = ISSUE
            self.assertEqual(self.errors(data), [])

    def test_issue_must_be_an_issue_url(self):
        data = answers()
        data["answers"]["HC-1"] = {"verdict": "partly", "evidence": "x",
                                   "issue": "https://github.com/snowch-labs/example-course/pull/3"}
        self.assertTrue(any("needs a linked issue" in e for e in self.errors(data)))

    def test_waiver(self):
        data = answers()
        data["answers"]["HC-1"] = {
            "verdict": "does-not-meet", "evidence": "x", "issue": ISSUE,
            "waiver": {"decision": ISSUE + "#issuecomment-1", "date": "2026-12-20"}}
        self.assertEqual(self.errors(data), [])
        bad = copy.deepcopy(data)
        bad["answers"]["HC-1"]["waiver"]["date"] = "20 December"
        self.assertTrue(any("YYYY-MM-DD" in e for e in self.errors(bad)))
        bad = copy.deepcopy(data)
        del bad["answers"]["HC-1"]["waiver"]["decision"]
        self.assertTrue(any("exactly decision and date" in e for e in self.errors(bad)))
        bad = copy.deepcopy(data)
        bad["answers"]["HC-1"]["verdict"] = "meets"
        self.assertTrue(any("only partly" in e for e in self.errors(bad)))

    def test_answer_shape(self):
        data = answers()
        data["answers"]["HC-1"] = {"verdict": "fine", "evidence": "x"}
        data["answers"]["HC-2"] = {"verdict": "meets", "evidence": " "}
        data["answers"]["HC-3"] = {"verdict": "meets", "evidence": "x", "owner": "someone"}
        errors = self.errors(data)
        self.assertTrue(any(e.startswith("HC-1: verdict") for e in errors), errors)
        self.assertTrue(any(e.startswith("HC-2: evidence") for e in errors), errors)
        self.assertTrue(any(e.startswith("HC-3: unknown fields") for e in errors), errors)

    def test_profile_and_revision(self):
        data = answers()
        del data["profile"]["offline-copy"]
        data["profile"]["router"] = True
        data["shared_revision"] = "main"
        errors = self.errors(data)
        self.assertTrue(any("no value for condition offline-copy" in e for e in errors), errors)
        self.assertTrue(any("unknown condition router" in e for e in errors), errors)
        self.assertTrue(any("shared_revision" in e for e in errors), errors)
        self.assertEqual(self.errors({"schema": 2}), ["CONFORMANCE.json must be an object with schema 1"])

    def test_schema_file_agrees_with_validator(self):
        schema = json.loads((HERE / "conformance.schema.json").read_text(encoding="utf-8"))
        answer = schema["$defs"]["answer"]
        self.assertEqual(tuple(answer["properties"]["verdict"]["enum"]), validate.VERDICTS)
        self.assertEqual(set(answer["properties"]), validate.ANSWER_KEYS)
        self.assertEqual(set(answer["properties"]["waiver"]["properties"]), validate.WAIVER_KEYS)
        self.assertEqual(set(schema["properties"]), validate.TOP_KEYS)
        self.assertEqual(answer["properties"]["issue"]["pattern"], validate.ISSUE.pattern)
        self.assertEqual(tuple(answer["allOf"][0]["if"]["properties"]["verdict"]["enum"]), validate.UNMET)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.json"
            good.write_text(json.dumps(answers()))
            bad = Path(tmp) / "bad.json"
            data = answers()
            data["answers"].pop("CDG-1")
            bad.write_text(json.dumps(data))
            script = str(HERE / "validate.py")
            lessons = Path(tmp) / "lessons.txt"
            lessons.write_text("\n".join(LESSONS) + "\n")
            both = ["--lessons", str(lessons)]
            ok = subprocess.run(["python3", "-B", script, str(good), *both], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            fail = subprocess.run(["python3", "-B", script, str(bad), "--rules", str(HERE / "rules.json"), *both],
                                  capture_output=True, text=True)
            self.assertEqual(fail.returncode, 1)
            self.assertIn("CDG-1 applies", fail.stderr)
            bare = subprocess.run(["python3", "-B", script, str(good)], capture_output=True, text=True)
            self.assertNotEqual(bare.returncode, 0, "the list of lessons cannot be left out")


if __name__ == "__main__":
    unittest.main()
