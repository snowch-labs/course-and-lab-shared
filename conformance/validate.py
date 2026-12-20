"""Validate a course's CONFORMANCE.json against shared's rule list.

    python3 validate.py CONFORMANCE.json --rules rules.json

Use the rules.json and validate.py of the shared revision that the course
pins. The script uses the Python standard library only. It exits 1 and lists
every problem when an applicable rule has no answer, an answer names an
unknown or retired id, or a rule that is not met has no linked issue.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

VERDICTS = ("meets", "partly", "does-not-meet", "not-applicable", "needs-person")
UNMET = ("partly", "does-not-meet")
ANSWER_KEYS = {"verdict", "evidence", "issue", "waiver"}
WAIVER_KEYS = {"decision", "date"}
TOP_KEYS = {"schema", "shared_revision", "profile", "answers"}
ISSUE = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/[1-9][0-9]*$")
DECISION = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(issues|pull)/[1-9][0-9]*(#[A-Za-z0-9_-]+)?$")
REVISION = re.compile(r"^[0-9a-f]{40}$")


def applicable(rule, profile):
    return all(profile.get(name) is True for name in rule["applies_when"])


def validate(answers_file, rules_file):
    """Return (errors, counts). An empty error list means the file passes."""
    errors = []
    rules = {rule["id"]: rule for rule in rules_file["rules"]}
    retired = {entry["id"] for entry in rules_file.get("retired", [])}
    conditions = set(rules_file["conditions"])

    if not isinstance(answers_file, dict) or answers_file.get("schema") != 1:
        return ["CONFORMANCE.json must be an object with schema 1"], {}
    extra = set(answers_file) - TOP_KEYS
    if extra:
        errors.append(f"unknown top-level fields: {', '.join(sorted(extra))}")
    if not REVISION.match(str(answers_file.get("shared_revision", ""))):
        errors.append("shared_revision must be the 40-character shared commit the course pins")

    profile = answers_file.get("profile")
    if not isinstance(profile, dict):
        errors.append("profile must map every condition to true or false")
        profile = {}
    for name in sorted(conditions - set(profile)):
        errors.append(f"profile has no value for condition {name}")
    for name in sorted(set(profile) - conditions):
        errors.append(f"profile names unknown condition {name}")
    for name, value in profile.items():
        if not isinstance(value, bool):
            errors.append(f"profile value for {name} must be true or false")

    answers = answers_file.get("answers")
    if not isinstance(answers, dict):
        errors.append("answers must map rule ids to answers")
        answers = {}
    counts = dict.fromkeys(VERDICTS, 0)
    for rid, answer in answers.items():
        if rid in retired:
            errors.append(f"{rid} is retired. Remove its answer")
            continue
        if rid not in rules:
            errors.append(f"{rid} is not a rule at this shared revision")
            continue
        if not isinstance(answer, dict):
            errors.append(f"{rid}: the answer must be an object")
            continue
        extra = set(answer) - ANSWER_KEYS
        if extra:
            errors.append(f"{rid}: unknown fields {', '.join(sorted(extra))}")
        verdict = answer.get("verdict")
        if verdict not in VERDICTS:
            errors.append(f"{rid}: verdict must be one of {', '.join(VERDICTS)}")
            continue
        counts[verdict] += 1
        if not isinstance(answer.get("evidence"), str) or not answer["evidence"].strip():
            errors.append(f"{rid}: evidence is required")
        if verdict in UNMET:
            if not ISSUE.match(str(answer.get("issue", ""))):
                errors.append(f"{rid}: {verdict} needs a linked issue (https://github.com/<owner>/<repo>/issues/<n>)")
        elif "issue" in answer and not ISSUE.match(str(answer["issue"])):
            errors.append(f"{rid}: issue must be a GitHub issue URL")
        if "waiver" in answer:
            waiver = answer["waiver"]
            if verdict not in UNMET:
                errors.append(f"{rid}: only partly or does-not-meet can carry a waiver")
            elif not isinstance(waiver, dict) or set(waiver) != WAIVER_KEYS:
                errors.append(f"{rid}: a waiver needs exactly decision and date")
            else:
                if not DECISION.match(str(waiver["decision"])):
                    errors.append(f"{rid}: waiver decision must link the owner's decision on GitHub")
                try:
                    datetime.date.fromisoformat(str(waiver["date"]))
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(waiver["date"])):
                        raise ValueError
                except ValueError:
                    errors.append(f"{rid}: waiver date must be YYYY-MM-DD")

    for rid, rule in rules.items():
        if applicable(rule, profile) and rid not in answers:
            errors.append(f"{rid} applies to this course and has no answer ({rule['document']}, \"{rule['section']}\")")
    return errors, counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("answers", help="the course's CONFORMANCE.json")
    parser.add_argument("--rules", default=str(Path(__file__).with_name("rules.json")),
                        help="rules.json from the shared revision the course pins")
    args = parser.parse_args(argv)
    rules_file = json.loads(Path(args.rules).read_text(encoding="utf-8"))
    answers_file = json.loads(Path(args.answers).read_text(encoding="utf-8"))
    errors, counts = validate(answers_file, rules_file)
    for error in errors:
        print("error:", error, file=sys.stderr)
    summary = ", ".join(f"{n} {v}" for v, n in counts.items() if n)
    print(f"{sum(counts.values())} answers: {summary or 'none'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
