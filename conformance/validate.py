"""Validate a course's CONFORMANCE.json against shared's rule list.

    python3 validate.py CONFORMANCE.json --rules rules.json --lessons lessons.txt

Use the rules.json and validate.py of the shared revision that the course
pins. The script uses the Python standard library only. It exits 1 and lists
every problem when an applicable rule has no answer, an answer names an
unknown or retired id, or a rule that is not met has no linked issue.

lessons.txt has the name of each lesson and task of the course, one on each
line. The course's build writes it. An answer to a rule about lessons names
every one of them, so a new lesson makes the answer old.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

VERDICTS = ("meets", "partly", "does-not-meet", "not-applicable", "needs-person")
UNMET = ("partly", "does-not-meet")
ANSWER_KEYS = {"verdict", "evidence", "issue", "waiver", "lessons", "exceptions"}
WAIVER_KEYS = {"decision", "date"}
TOP_KEYS = {"schema", "shared_revision", "profile", "answers"}
ISSUE = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/[1-9][0-9]*$")
DECISION = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(issues|pull)/[1-9][0-9]*(#[A-Za-z0-9_-]+)?$")
# Words with which an answer admits a gap. They cannot find every gap.
GAP = re.compile(r"\b(?:one (?:weak|open) (?:place|point|part)|weak (?:place|point)s?|(?:the |with )?(?:one|only|an) exceptions?|"
                 r"except (?:for|in|that|when|where)|apart from|comes? (?:too )?early|(?:is|are) for a person|"
                 r"not in (?:every|all) lessons?|still (?:fails|missing))\b", re.I)
REVISION = re.compile(r"^[0-9a-f]{40}$")


def applicable(rule, profile):
    return all(profile.get(name) is True for name in rule["applies_when"])


def check_lessons(rid, answer, verdict, course):
    """The problems of an answer to a rule about lessons. course: the names of the course's lessons."""
    read, failing = answer.get("lessons"), answer.get("exceptions", {})
    if not isinstance(read, list) or not all(isinstance(name, str) and name for name in read) or len(set(read)) != len(read):
        return [f"{rid}: lessons must list each lesson and task that was read, once"]
    errors = []
    if course is not None:
        unread, gone = sorted(set(course) - set(read)), sorted(set(read) - set(course))
        if unread:
            errors.append(f"{rid}: not read for this answer: {', '.join(unread)}")
        if gone:
            errors.append(f"{rid}: not a lesson of this course: {', '.join(gone)}")
    if not isinstance(failing, dict) or not all(isinstance(text, str) and text.strip() for text in failing.values()):
        return errors + [f"{rid}: exceptions must map a lesson to what fails there"]
    if set(failing) - set(read):
        errors.append(f"{rid}: exceptions name a lesson that is not in lessons: {', '.join(sorted(set(failing) - set(read)))}")
    if verdict in UNMET and not failing:
        errors.append(f"{rid}: {verdict} needs exceptions, the lessons where the rule fails and what fails there")
    if verdict not in UNMET and failing:
        errors.append(f"{rid}: {verdict} cannot have exceptions. Answer partly")
    return errors


def validate(answers_file, rules_file, lessons=None):
    """Return (errors, counts). An empty error list means the file passes.

    lessons: the names of the course's lessons and tasks. Without it, only
    the form of the lists in the answers is checked.
    """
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
        elif verdict == "meets" and (gap := GAP.search(answer["evidence"])):
            errors.append(f"{rid}: meets, but the evidence says \"{gap.group(0)}\". Answer partly, or say what holds everywhere")
        if rules[rid].get("scope") == "lessons":
            errors += check_lessons(rid, answer, verdict, lessons)
        elif "lessons" in answer or "exceptions" in answer:
            errors.append(f"{rid}: only a rule about lessons has lessons and exceptions")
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
    parser.add_argument("--lessons", required=True,
                        help="a file from the course's build with the name of each lesson and task, one on each line")
    args = parser.parse_args(argv)
    rules_file = json.loads(Path(args.rules).read_text(encoding="utf-8"))
    answers_file = json.loads(Path(args.answers).read_text(encoding="utf-8"))
    lessons = [line.strip() for line in Path(args.lessons).read_text(encoding="utf-8").splitlines() if line.strip()]
    errors, counts = validate(answers_file, rules_file, lessons)
    if not lessons:
        errors.append(f"{args.lessons} names no lesson")
    for error in errors:
        print("error:", error, file=sys.stderr)
    summary = ", ".join(f"{n} {v}" for v, n in counts.items() if n)
    print(f"{sum(counts.values())} answers: {summary or 'none'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
