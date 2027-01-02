"""Tests for nvidia_text_shape.py. Every string here is made up."""
import io
import json
import re
import unittest
from contextlib import redirect_stdout
from unittest import mock

import nvidia_text_shape as shape
from nvidia_text_shape import LIST, OTHER, UNBROKEN, classify


class Lists(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(classify("10 20 30 40 50 60"), LIST)

    def test_short_words(self):
        self.assertEqual(classify("a b c d e f"), LIST)
        self.assertEqual(classify("x0, y1, z2, w3, q4, r5"), LIST)

    def test_two_different_words(self):
        self.assertEqual(classify("zork zork plim zork plim zork"), LIST)

    def test_case_is_ignored(self):
        self.assertEqual(classify("Zork ZORK plim zork PLIM zork"), LIST)

    def test_three_different_long_words_is_not_a_list(self):
        self.assertEqual(classify("zork plim quux zork plim quux"), OTHER)

    def test_one_long_word_spoils_a_number_list(self):
        self.assertEqual(classify("1 2 3 4 5 frobnicate"), OTHER)

    def test_list_wins_over_unbroken(self):
        self.assertEqual(classify("1.2.3.4.5.6"), LIST)


class Unbroken(unittest.TestCase):
    def test_dotted_name(self):
        self.assertEqual(classify("zq.frob.wibble.x4.plonk.b32"), UNBROKEN)

    def test_underscores_and_colons(self):
        self.assertEqual(classify("zq_frob::wibble_x4::plonk_b32"), UNBROKEN)

    def test_punctuation_other_than_separators(self):
        self.assertEqual(classify("frob(i32,i64)->wibble[plonk]"),
                         UNBROKEN)

    def test_space_breaks(self):
        self.assertEqual(classify("zq.frob wibble.x4.plonk.b32"), OTHER)

    def test_tab_breaks(self):
        self.assertEqual(classify("zq.frob\twibble.x4.plonk.b32"), OTHER)

    def test_line_breaks(self):
        for sep in ("\n", "\r", "\r\n", "\v", "\f", "\x85", "\u2028",
                    "\u2029"):
            with self.subTest(sep=repr(sep)):
                self.assertEqual(
                    classify(f"zq.frob{sep}wibble.x4.plonk.b32"), OTHER)

    def test_slash_breaks(self):
        self.assertEqual(classify("zq.frob/wibble.x4.plonk.b32"), OTHER)

    def test_look_alike_slashes_break(self):
        for sep in ("\u2044", "\u2215", "\uff0f", "\u29f8", "\u2571",
                    "\u27cb", "\u0338"):
            with self.subTest(sep=repr(sep)):
                self.assertEqual(
                    classify(f"zq.frob{sep}wibble.x4.plonk.b32"), OTHER)

    def test_backslash_does_not_break(self):
        self.assertEqual(classify("zq.frob\\wibble.x4.plonk.b32"),
                         UNBROKEN)


class Hyphens(unittest.TestCase):
    def test_hyphen_between_long_words_breaks(self):
        self.assertEqual(classify("zq.frob-wibble.x4.plonk.b32"), OTHER)

    def test_hyphen_next_to_a_short_word_does_not_break(self):
        self.assertEqual(classify("zq-frob.wibble.x4.plonk.b32"), UNBROKEN)

    def test_hyphen_next_to_a_digit_does_not_break(self):
        self.assertEqual(classify("frob4-wibble.zq.x4.plonk.b32"), UNBROKEN)
        self.assertEqual(classify("frob-4wibble.zq.x4.plonk.b32"), UNBROKEN)

    def test_exactly_three_letters_breaks(self):
        self.assertEqual(classify("zq.abc-def.x4.plonk.b32"), OTHER)

    def test_hyphen_inside_a_longer_gap_still_joins(self):
        self.assertEqual(classify("zq.frob--wibble.x4.plonk.b32"), OTHER)
        self.assertEqual(classify("zq.frob.-wibble.x4.plonk.b32"), OTHER)

    def test_all_words_joined_by_hyphens(self):
        self.assertEqual(classify("frob-wibble-plonk-quux-zork-blat"), OTHER)

    def test_dash_look_alikes_join(self):
        for dash in ("\u2010", "\u2011", "\u2013", "\u2014", "\u2212",
                     "\ufe63", "\uff0d", "\u2043", "\u02d7", "\u2796"):
            with self.subTest(dash=repr(dash)):
                self.assertEqual(
                    classify(f"zq.frob{dash}wibble.x4.plonk.b32"), OTHER)

    def test_non_ascii_letters_count_as_letters(self):
        self.assertEqual(classify("zq.fr\u00f6b-w\u00efbble.x4.plonk.b32"),
                         OTHER)


class UnicodeAndInvisible(unittest.TestCase):
    def test_no_break_and_wide_spaces_break(self):
        for sep in ("\u00a0", "\u2003", "\u202f", "\u3000"):
            with self.subTest(sep=repr(sep)):
                self.assertEqual(
                    classify(f"zq.frob{sep}wibble.x4.plonk.b32"), OTHER)

    def test_invisible_characters_break(self):
        for sep in ("\u200b", "\u200d", "\u2060", "\u00ad", "\ufeff",
                    "\x00", "\x1b", "\u034f", "\u115f", "\u1160",
                    "\u17b4", "\u17b5", "\u2800", "\u3164", "\uffa0"):
            with self.subTest(sep=repr(sep)):
                self.assertEqual(
                    classify(f"zq.frob{sep}wibble.x4.plonk.b32"), OTHER)

    def test_visible_non_ascii_separators_do_not_break(self):
        self.assertEqual(classify("zq\u00b7frob\u00b7wibble\u00b7x4"),
                         UNBROKEN)

    def test_non_ascii_letters_separate_words(self):
        self.assertEqual(shape.words("fr\u00f6b.W\u00efbble"),
                         ["fr", "b", "w", "bble"])

    def test_words_of_a_script_without_ascii_letters(self):
        self.assertEqual(classify("\u03b1\u03b2\u03b3 \u03b4\u03b5"), OTHER)
        self.assertEqual(classify("\u03b1\u03b2\u03b3.\u03b4\u03b5"), OTHER)


class Empty(unittest.TestCase):
    def test_empty_span_is_other(self):
        self.assertEqual(classify(""), OTHER)

    def test_span_without_words_is_other(self):
        for span in (" ", "...", "-/-", "\u00e9\u00e8"):
            with self.subTest(span=repr(span)):
                self.assertEqual(classify(span), OTHER)

    def test_bytes_are_refused(self):
        with self.assertRaises(TypeError):
            classify(b"zq.frob.wibble")


class MixedRuns(unittest.TestCase):
    def test_prose_is_other(self):
        self.assertEqual(
            classify("the frobnicator wibbles every plonk twice"), OTHER)

    def test_name_then_prose_is_other(self):
        self.assertEqual(classify("zq.frob.wibble: plonk the quux"), OTHER)

    def test_prose_without_spaces_but_with_hyphens_is_other(self):
        self.assertEqual(classify("plonk-the-quux-over-every-frob"), OTHER)

    def test_leading_or_trailing_space_is_part_of_the_span(self):
        self.assertEqual(classify(" zq.frob.wibble.x4.plonk.b32"), OTHER)
        self.assertEqual(classify("zq.frob.wibble.x4.plonk.b32\n"), OTHER)


class SpanOf(unittest.TestCase):
    TEXT = "say zq.frob.wibble.x4.plonk.b32 now"

    def test_cuts_from_first_to_last_word(self):
        self.assertEqual(shape.span_of(self.TEXT, 1, 6),
                         "zq.frob.wibble.x4.plonk.b32")

    def test_keeps_what_lies_between(self):
        self.assertEqual(shape.span_of(self.TEXT, 0, 2), "say zq")

    def test_too_few_words(self):
        self.assertIsNone(shape.span_of(self.TEXT, 3, 9))
        self.assertIsNone(shape.span_of(self.TEXT, -1, 2))
        self.assertIsNone(shape.span_of(self.TEXT, 0, 0))
        self.assertIsNone(shape.span_of("", 0, 1))


class Determinism(unittest.TestCase):
    def test_same_answer_every_time(self):
        spans = ["zq.frob.wibble.x4.plonk.b32", "1 2 3 4 5 6",
                 "plonk the quux"]
        first = [classify(s) for s in spans]
        for _ in range(3):
            self.assertEqual([classify(s) for s in spans], first)

    def test_answers_are_one_of_three(self):
        for span in ("", "a", "zq.frob", "plonk the quux", "1-2"):
            self.assertIn(classify(span), shape.CLASSES)


class Version(unittest.TestCase):
    def test_version_is_dotted_numbers(self):
        self.assertRegex(shape.VERSION, r"^[0-9]+\.[0-9]+\.[0-9]+$")

    def test_cli_prints_version(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(shape.main(["--version"]), 0)
        self.assertEqual(out.getvalue().strip(), shape.VERSION)

    def test_cli_sorts_a_list_of_spans(self):
        spans = ["zq.frob.wibble.x4.plonk.b32", "1 2 3 4 5 6",
                 "plonk the quux"]
        out = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(json.dumps(spans))), \
                redirect_stdout(out):
            self.assertEqual(shape.main([]), 0)
        self.assertEqual(json.loads(out.getvalue()),
                         [UNBROKEN, LIST, OTHER])

    def test_cli_refuses_other_input(self):
        with mock.patch("sys.stdin", io.StringIO('{"a": 1}')), \
                mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(shape.main([]), 2)

    def test_cli_never_prints_a_span(self):
        spans = ["plonk the quux wibble frob zork"]
        out = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(json.dumps(spans))), \
                redirect_stdout(out):
            shape.main([])
        self.assertNotRegex(out.getvalue(), re.compile("plonk|quux"))


if __name__ == "__main__":
    unittest.main()
