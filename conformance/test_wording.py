import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import wording

LESSON = """<p>If a quotation mark is missing, the program no longer builds. Output then shows error messages from the
compiler instead of the greeting. <a href="../lesson-4/">Lesson 1.4 shows how to read them</a>.</p>"""
OWNER = ("Lesson 1.4 shows how to read them.",
         "Output then shows error messages from the compiler instead of the greeting.")


def listed(text, read=wording.from_html):
    return set(wording.finds(read(text)))


class Finds(unittest.TestCase):
    def test_sentence_the_reviews_missed(self):
        self.assertEqual(listed(LESSON), {OWNER, ("Lesson 1.4 shows how to read them", wording.LINK)})

    def test_named_thing_passes(self):
        self.assertFalse(listed(LESSON.replace("read them", "read the compiler's error messages")))

    def test_thing_named_earlier_in_the_sentence(self):
        for text in ("Choose two numbers and add them.", "Swap `a` and `b` so that they change places.",
                     "Look at these lines.", "2.1 Basic types and their formats"):
            self.assertFalse(listed(f"<p>{text}</p>"), text)

    def test_verb_is_not_taken_for_a_thing(self):
        for text in ("The next run downloads them again.", "The compiler reads them.", "These need a mask."):
            self.assertTrue(listed(f"<p>{text}</p>"), text)

    def test_link_words(self):
        for text in ("here", "Read more", "Run it", "this page"):
            self.assertTrue(listed(f'<p>See <a href="x">{text}</a> for the list of flags.</p>'), text)
        self.assertFalse(listed('<a href="x">Next: 1.2 Statements in main run in order</a>'))

    def test_it_is_not_listed_in_a_sentence(self):
        self.assertFalse(listed("<p>The program prints two lines. It has one fault.</p>"))

    def test_code_is_not_text(self):
        self.assertFalse(listed("<pre>print them</pre><script>// read them\n</script><p>`them.c`</p>"))
        self.assertEqual(wording.sentences("Run `a. B` now. Then stop."), ["Run `a. B` now.", "Then stop."])

    def test_templates_attributes_and_data(self):
        for html in ("<template data-hint>Keep them here.</template>", '<img alt="Keep them here.">',
                     '<script type="application/json">{"hints": [{"text": "Keep them here."}]}</script>'):
            self.assertEqual(listed(html), {("Keep them here.", "")}, html)

    def test_scripts(self):
        for source in ("const hint = 'Keep them here.';", 'x({text: "Keep " +\n  "them here."})',
                       "a = b ? `Keep them here.` : /'/;", "a = `<p>${b ? 'Keep them here.' : ''}</p>`",
                       "// don't\nreturn /[/'\"]/.test(a) ? '' : 'Keep them here.'"):
            self.assertIn(("Keep them here.", ""), listed(source, wording.from_script), source)
        self.assertEqual(listed("t = 'There are ' + n + '. Keep them.'", wording.from_script),
                         {("Keep them.", "There are ….")})


class Command(unittest.TestCase):
    def run_check(self, html, accepted=None, *options):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "site/shell").mkdir(parents=True)
            (root / "site/index.html").write_text(html, encoding="utf-8")
            (root / "site/shell/a.mjs").write_text("a = 'Leave them here'", encoding="utf-8")
            arguments = [str(root / "site"), "--skip", str(root / "site/shell"), *options]
            if accepted is not None:
                (root / "accepted.json").write_text(json.dumps({"schema": 1, "accepted": accepted}), encoding="utf-8")
                arguments += ["--accepted", str(root / "accepted.json")]
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                status = wording.main(arguments)
            return status, out.getvalue(), err.getvalue()

    HTML = "<p>There are two bits. Keep them.</p>"
    ENTRY = {"sentence": "Keep them.", "before": "There are two bits.", "means": "the two bits"}

    def test_new_find_fails_and_accepted_find_passes(self):
        self.assertEqual(self.run_check(self.HTML)[0], 1)
        self.assertEqual(self.run_check(self.HTML, [self.ENTRY])[0], 0)

    def test_changed_sentence_or_context_comes_back(self):
        for old, new in (("Keep them", "Keep them now"), ("two bits", "two signs")):
            status, out, err = self.run_check(self.HTML.replace(old, new), [self.ENTRY])
            self.assertEqual(status, 1)
            self.assertIn("Keep them", out)
            self.assertIn("Remove the entry", err)

    def test_entry_must_say_what_the_word_means(self):
        for means in ("", "them", "the"):
            status, _, err = self.run_check(self.HTML, [{**self.ENTRY, "means": means}])
            self.assertEqual(status, 1)
            self.assertIn("without saying", err)

    def test_entry_shape_and_repeats(self):
        self.assertIn("exactly", self.run_check(self.HTML, [{"sentence": "Keep them."}])[2])
        self.assertIn("twice", self.run_check(self.HTML, [self.ENTRY, self.ENTRY])[2])

    def test_new_prints_entries_that_do_not_pass_yet(self):
        entries = json.loads(self.run_check(self.HTML, None, "--new")[1])
        self.assertEqual(entries, [{**self.ENTRY, "means": ""}])
        self.assertEqual(self.run_check(self.HTML, entries)[0], 1)

    def test_no_text_is_an_error(self):
        self.assertIn("no learner text", self.run_check("<p></p>")[2])


if __name__ == "__main__":
    unittest.main()
