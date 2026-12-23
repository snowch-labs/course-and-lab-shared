import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import lessons

HERE = Path(__file__).resolve().parent
PAGE = """<!doctype html><title>1.1 Print</title><link rel="stylesheet" href="a.css">
<header><a href="/">Course</a></header>
<main class="wide"><p><a href="../">Chapter 1</a> Lesson 1 of 2</p>
<article data-lesson="one"><h1>1.1 Print</h1>
<p>Each call prints a line. The name <code>puts</code> is short for put string.</p>
<textarea data-code>puts("a");</textarea>
<div class="lesson-predict" data-answer="A"><p>What does Output show?</p>
<fieldset><label><input type="radio" value="A"><span>One line</span></label></fieldset></div>
<p>Choose Run. Then read Output.</p>
<pre data-output>Output appears here.</pre>
<p>The same line comes twice. It ends with a new line. Copy them. That helps.</p>
<section data-fix><p>Print b.</p><pre>puts("c");</pre><template data-when="^c$">Change the letter.</template></section>
<p><a href="../two/">Lesson 1.2 prints two lines</a>.</p>
</article><nav><a href="../two/">Next</a></nav></main>
<footer>Runtime rc.2</footer><script type="module" src="a.mjs"></script>
"""


class LessonsTest(unittest.TestCase):
    def collect(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in files.items():
                path = Path(tmp) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            return lessons.collect([tmp], [Path(tmp) / "shell"])

    def changed(self, old, new, page=PAGE):
        """The parts of the lesson that change when one piece of the page does."""
        self.assertEqual(page.count(old), 1, old)
        before, after = (self.collect({"one/index.html": text})[0]["one"] for text in (page, page.replace(old, new)))
        return {part for part in lessons.PARTS if before.get(part) != after.get(part)}

    def test_every_part_is_found(self):
        found, is_lesson = self.collect({"one/index.html": PAGE})
        self.assertEqual(set(found["one"]), set(lessons.PARTS))
        self.assertEqual(is_lesson, {"one": True})

    def test_a_change_touches_only_its_parts(self):
        for old, new, parts in (
                ("Each call prints a line.", "Each call writes a line.", "words"),
                ("<p>Each", "<p>First.</p><p>Each", "words shape"),
                ("short for put string", "short for put a string", "words code-words"),
                ("Then read Output.", "Then read the last line.", "words instructions"),
                ("The same line comes twice.", "The same line comes again.", "words comparisons pointing"),
                ("It ends with", "It stops with", "words pointing them"),
                ("That helps.", "That often helps.", "words pointing reasons"),
                ("<h1>1.1 Print</h1>", "<h1>1.1 Write</h1>", "words headings"),
                ("prints two lines</a>", "writes two lines</a>", "words links"),
                ("Output appears here.", "Output comes here.", "words"),
                ('puts("a");', 'puts("d");', "programs"),
                ('data-answer="A"', 'data-answer="B"', "question"),
                ("One line<", "Only one line<", "words question"),
                ('puts("c");', 'puts("e");', "fix-programs"),
                ("^c$", "^d$", "hints"),
                ("Change the letter.", "Change the last letter.", "words hints instructions")):
            self.assertEqual(self.changed(old, new), set(parts.split()), new)

    def test_the_build_and_the_page_around_the_lesson_change_nothing(self):
        for old, new in (("rc.2", "rc.3"), ("a.css", "b.css"), ("a.mjs", "b.mjs"), ('class="wide"', 'class="slim"'),
                         ("Lesson 1 of 2", "Lesson 1 of 3"), (">Next<", ">Next lesson<"), ("<h1>", '<h1 class="big">'),
                         ("<textarea data-code>", '<div><textarea rows="9" data-code>'), ("<p>Choose", "\n  <p>Choose")):
            self.assertEqual(self.changed(old, new), set(), new)

    def test_a_fix_in_a_data_block(self):
        def data(goal, program):
            return PAGE + f'<script type="application/json">{json.dumps({"key": "one", "fix": {"goal": [goal], "program": program}})}</script>'
        page = data("Print a letter.", "x = 1")
        self.assertEqual(self.changed("Print a letter.", "Print a number.", page), {"hints", "words"})
        self.assertEqual(self.changed("x = 1", "x = 2", page) - {"words"}, {"fix-programs"})

    def test_other_pages_and_scripts(self):
        files = {"one/index.html": PAGE, "index.html": "<main><h1>Course</h1><p>Start with it.</p></main>",
                 "app.mjs": "const at = '[data-step=read] button', text = 'Your work is saved.';", "shell/x.mjs": "f('Shell text here.')",
                 "pin.json": '{"note": "Runtime two is here."}'}
        found, is_lesson = self.collect(files)
        self.assertEqual(is_lesson, {"app.mjs": False, "index.html": False, "one": True})
        self.assertEqual(set(found["index.html"]), {"words", "headings", "pointing", "instructions"})
        files["app.mjs"] = "const at = '[data-step=run] button', more = 1, text = 'Your work is saved.';"
        self.assertEqual(self.collect(files)[0], found)
        files["app.mjs"] = files["app.mjs"].replace("is saved", "stays here")
        self.assertNotEqual(self.collect(files)[0]["app.mjs"], found["app.mjs"])

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            command = ["python3", "-B", str(HERE / "lessons.py"), tmp]
            (Path(tmp) / "index.html").write_text("<main><p>No lesson here.</p></main>")
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            (Path(tmp) / "task.html").write_text('<main><article data-lesson="t"><p>Write a program.</p></article></main>')
            done = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(set(json.loads(done.stdout)), {"index.html", "task.html"})
            self.assertIn("1 lessons and tasks, 1 other", done.stderr)
            self.assertIn("no question: task.html", done.stderr)


if __name__ == "__main__":
    unittest.main()
