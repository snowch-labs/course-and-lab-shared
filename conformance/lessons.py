"""Read what each lesson of a built course says and runs, as short digests.

    python3 lessons.py --skip .work/site/shell .work/site > .work/lessons.json

Run it after the course's build. validate.py compares its output with the
digests in the course's answers, so that a changed lesson makes its part of an
answer old. Styles, page headers and footers, pins and program code outside
the text strings of a script are not read.

It reads every page and script. A page with <article data-lesson> is a lesson
or a task, and only that element is read. Of any other page it reads the
sentences and links in the main element. Of a script it reads the text strings
that look like sentences.

PARTS names what is kept apart. Each rule about lessons in rules.json says in
"reads" which of these parts can change its answer. The question is the element
with the class lesson-predict. The fix is the element with data-fix, or the
"fix" of a JSON data block. The place for the output is the pre element with
data-output. A course that marks them otherwise gets no digest for them, and
the summary on stderr names each lesson without one.

The script uses wording.py and the Python standard library only.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import wording

PARTS = {
    "shape": "The order of the paragraphs, lists, headings, programs, choices, buttons and pictures",
    "programs": "Every program and block of code outside the fix",
    "question": "The question, its choices, the right answer and the feedback",
    "fix-programs": "The program to fix and its wanted output",
    "hints": "The goal and hints of the fix, and when each hint shows",
    "words": "Every sentence, in order",
    "headings": "Headings, labels and buttons",
    "links": "The words of each link",
    "instructions": "Sentences that tell the learner to do something",
    "comparisons": "Sentences with a word such as than, same or both",
    "code-words": "Sentences with inline code",
    "pointing": "Sentences with it or this, each with the sentence before",
    "them": "Sentences with them, they, these or those, each with the sentence before",
    "reasons": "Sentences with a word such as matters, helps or better",
}
SHAPE = set("p ol ul li dl table h1 h2 h3 h4 h5 h6 pre textarea fieldset button input select details img svg figure".split())
HEADING = set("h1 h2 h3 h4 h5 h6 label button summary legend caption figcaption th dt".split())
CODE_KEYS = {"program", "source", "target", "output"}
VERBS = ("add build change check choose click close compare copy count decide delete enter find fix go keep look make move "
         "open pick predict press put read remove replace reset run save scroll select set start step stop swap tap try "
         "turn type use wait write").replace(" ", "|")
# "this line" names the line. "this is" points at something before it.
ALONE = "|".join(sorted(wording.ALONE | {"helps", "matters"}))
SOME = {
    "instructions": re.compile(rf"(?:^|[,;:.] |\b(?:then|and|first|now) )(?:{VERBS})\b", re.I),
    "comparisons": re.compile(r"\b(?:than|same|differs?|different(?:ly)?|difference|compared?|both|fewer|more|less|most|least|"
                              r"equal|instead|unlike|like)\b", re.I),
    "code-words": re.compile("`"),
    "pointing": re.compile(rf"\b(?:it|its|the result|(?:this|that)(?= (?:{ALONE})\b|\W?$|[^\w\s]))\b", re.I),
    "them": re.compile(rf"\b(?:them|they|their|theirs|(?:these|those)(?= (?:{ALONE})\b|\W?$|[^\w\s]))\b", re.I),
    "reasons": re.compile(r"\b(?:matters?|helps?|helpful|better|best|useful|good|important|easier|easy)\b", re.I),
}
WITH_BEFORE = {"pointing", "them"}
# A string of a script is a sentence when it starts like one and holds no mark of code.
SENTENCE = re.compile(r"[\"“‘'(…]*[A-Z…\d`][^{}\[\]=<>;$\\|]*\s[^{}\[\]=<>;$\\|]*")


class Lesson(wording.Page):
    """Collect the parts of one lesson, or of a page's main element."""

    def __init__(self, lesson):
        super().__init__()
        self.lesson, self.open, self.root = lesson, [], None
        self.parts = {name: [] for name in ("shape", "programs", "question", "fix-programs", "hints", "headings")}
        self.text = None

    def inside(self, mark):
        return any(mark in marks for _, marks in self.open)

    def flush(self):
        before = len(self.found)
        super().flush()
        for _, text in self.found[before:]:
            self.place(text)

    def place(self, text):
        if self.inside("fix"):
            self.parts["hints"].append(text)
        if self.inside("question"):
            self.parts["question"].append(text)
        elif self.inside("heading"):
            self.parts["headings"].append(text)

    def handle_starttag(self, tag, attrs):
        names = dict(attrs)
        marks = set()
        if self.root is None and (tag == "article" and "data-lesson" in names if self.lesson else tag == "main"):
            marks.add("root")
        if "lesson-predict" in (names.get("class") or "").split():
            marks.add("question")
        if "data-fix" in names:
            marks.add("fix")
        if tag in HEADING:
            marks.add("heading")
        data = tag == "script" and "json" in (names.get("type") or "")
        if self.root is None and "root" not in marks and not data:
            return
        if tag in wording.BLOCK:
            self.flush()
        if tag not in wording.VOID:
            self.open.append((tag, marks))
            if "root" in marks:
                self.root = len(self.open)
        if self.root is not None:
            if tag in SHAPE:
                self.parts["shape"].append(tag)
            said = [names[name] for name in wording.ATTRIBUTES if names.get(name)]
            self.parts["headings"] += said
            for part, mark in (("question", "question"), ("hints", "fix")):
                if self.inside(mark):
                    self.parts[part] += [f"{key}={value}" for key, value in attrs
                                         if value and (key.startswith("data-") or key == "value")]
            if tag in ("pre", "textarea") and "aria-hidden" not in names:
                self.text = []
                if "data-output" in names:
                    marks.add("output")
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if not any(tag == name for name, _ in self.open):
            return
        if tag in wording.BLOCK:
            self.flush()
        if tag in ("pre", "textarea") and self.text is not None:
            code = "".join(self.text).strip("\n")
            if code and self.inside("output"):
                self.found.append(("text", wording.squeeze(code)))
            elif code:
                self.parts["fix-programs" if self.inside("fix") else "programs"].append(code)
            self.text = None
        if tag == "script" and self.data is not None:
            self.read_data("".join(self.data))
        super().handle_endtag(tag)
        while self.open:
            name, marks = self.open.pop()
            if "root" in marks:
                self.root = None
            if name == tag:
                break

    def handle_data(self, data):
        if self.text is not None:
            self.text.append(data)
        if self.open:
            super().handle_data(data)

    def read_data(self, text):
        """The fix of a lesson whose page keeps it in a JSON data block."""
        try:
            fix = json.loads(text)
            fix = fix.get("fix") if isinstance(fix, dict) else None
        except ValueError:
            return

        def walk(value, key=""):
            if isinstance(value, dict):
                for name, item in value.items():
                    walk(item, name)
            elif isinstance(value, list):
                for item in value:
                    walk(item, key)
            elif value is not None:
                self.parts["fix-programs" if key in CODE_KEYS else "hints"].append(f"{key}={value}")
        walk(fix)


def digest(items):
    return hashlib.sha256(json.dumps(items, ensure_ascii=False).encode()).hexdigest()[:12]


def from_blocks(blocks, parts):
    """Add the parts that are kinds of sentences, and the links."""
    parts["words"], parts["links"] = [], []
    parts.update((name, []) for name in SOME)
    for kind, text in blocks:
        if kind == "link":
            parts["links"].append(text)
            continue
        before = ""
        for sentence in wording.sentences(text):
            parts["words"].append(sentence)
            for name, pattern in SOME.items():
                if pattern.search(sentence):
                    parts[name].append([before, sentence] if name in WITH_BEFORE else sentence)
            before = sentence
    return parts


def read(path):
    """Return (whether it is a lesson, {part: its contents}) for a page or a script."""
    text = path.read_text(encoding="utf-8")
    if path.suffix != ".html":
        blocks = [(kind, found) for kind, found in wording.from_script(text) if kind == "link" or SENTENCE.fullmatch(found)]
        return False, from_blocks(blocks, {})
    lesson = bool(re.search(r"<article\b[^>]*\sdata-lesson[\s=>]", text))
    page = Lesson(lesson)
    page.feed(text)
    page.close()
    return lesson, from_blocks(page.found, page.parts if lesson else {"headings": page.parts["headings"]})


def collect(paths, skip=()):
    """Return ({name: {part: digest}}, {name: whether it is a lesson}). An empty part has no digest."""
    result, lessons = {}, {}
    for root in map(Path, paths):
        for path in wording.files([root], skip):
            if path.suffix == ".json":
                continue
            lesson, parts = read(path)
            if not lesson and not parts["words"]:
                continue
            name = path.relative_to(root).as_posix()
            name = name.removesuffix("index.html").rstrip("/") or name
            if name in result:
                raise SystemExit(f"error: two files have the name {name}")
            result[name] = {part: digest(parts[part]) for part in PARTS if parts.get(part)}
            lessons[name] = lesson
    return result, lessons


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("site", nargs="+", help="the folder of the built course")
    parser.add_argument("--skip", action="append", default=[], help="a file or folder to leave out, such as the shared shell")
    args = parser.parse_args(argv)
    result, lessons = collect(args.site, args.skip)
    names = [name for name in result if lessons[name]]
    if not names:
        raise SystemExit("error: no page has an <article data-lesson>. Give the built site")
    print(json.dumps(result, indent=1, sort_keys=True))
    print(f"{len(names)} lessons and tasks, {len(result) - len(names)} other pages and scripts", file=sys.stderr)
    for part in ("programs", "question", "fix-programs", "hints"):
        without = [name for name in names if part not in result[name]]
        if without:
            print(f"no {part}: {', '.join(without)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
