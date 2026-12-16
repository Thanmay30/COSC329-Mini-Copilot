# Contract tests for the shared prediction interface.
# Expected values below were checked by hand against Python's tokenizer.

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.examples import parse_source, prefix_window, tokenize_prefix
from src.local_names import editor_choices, local_name_choices
from src.metrics import levenshtein
from src.predictor import Prediction, strip_partial, suggest
from src.token_complete import complete_token
from src.word_ngram import SKIP_TYPES, tokenize_python

SAMPLE = "def add(a, b):\n    return a + b\n"


class Oracle:
    def __init__(self, upcoming):
        self.upcoming = upcoming
        self.calls = 0

    def __call__(self, _context):
        if self.calls >= len(self.upcoming):
            return " "
        char = self.upcoming[self.calls]
        self.calls += 1
        return char


class SharedContractTests(unittest.TestCase):
    def test_levenshtein_known_values(self):
        self.assertEqual(levenshtein("", ""), 0)
        self.assertEqual(levenshtein("kitten", "sitting"), 3)
        self.assertEqual(levenshtein("return", "return"), 0)
        self.assertEqual(levenshtein("", "abc"), 3)
        self.assertEqual(levenshtein("abc", ""), 3)
        self.assertEqual(levenshtein("add", "a"), 2)

    def test_levenshtein_matches_rapidfuzz(self):
        from rapidfuzz.distance import Levenshtein

        pairs = [("kitten", "sitting"), ("return", "ret"), ("+", "+="), ("", "pass")]
        for left, right in pairs:
            self.assertEqual(levenshtein(left, right), Levenshtein.distance(left, right))

    def test_parse_matches_existing_word_tokenizer(self):
        parsed = parse_source(SAMPLE)
        self.assertIsNotNone(parsed)
        self.assertEqual(list(parsed.tokens), tokenize_python(SAMPLE))
        for token, start in zip(parsed.tokens, parsed.starts):
            self.assertEqual(SAMPLE[start:start + len(token)], token)

    def test_skip_types_are_shared(self):
        from src.examples import SKIP_TYPES as example_skips

        self.assertEqual(example_skips, SKIP_TYPES)

    def test_incomplete_prefix_keeps_tokens_already_seen(self):
        self.assertEqual(tokenize_prefix("def add("), ["def", "add", "("])
        self.assertEqual(tokenize_prefix("def add(a, b"), ["def", "add", "(", "a", ",", "b"])
        self.assertEqual(tokenize_prefix("for item in "), ["for", "item", "in"])
        self.assertEqual(tokenize_prefix(""), [])

    def test_complete_token_does_not_know_the_answer_length(self):
        self.assertEqual(complete_token(Oracle("add("), ""), "add")
        self.assertEqual(complete_token(Oracle("== "), ""), "==")
        self.assertEqual(complete_token(Oracle("... "), ""), "...")
        self.assertEqual(complete_token(Oracle("()"), ""), "(")
        self.assertEqual(complete_token(Oracle("-> "), ""), "->")
        self.assertEqual(complete_token(Oracle("1e+2 "), ""), "1e+2")
        self.assertEqual(complete_token(Oracle("0x1f "), ""), "0x1f")
        # f-strings are several tokens in Python 3.12. The first one is the opener.
        self.assertEqual(complete_token(Oracle('f"hi" '), ""), 'f"')
        self.assertEqual(complete_token(Oracle('f"""hi""" '), ""), 'f"""')
        self.assertEqual(complete_token(Oracle('"hi there" '), ""), '"hi there"')
        self.assertEqual(complete_token(Oracle('r"hi" '), ""), 'r"hi"')
        self.assertEqual(complete_token(Oracle('"""hi""" '), ""), '"""hi"""')
        self.assertEqual(complete_token(Oracle("range("), "for item in "), "range")
        self.assertEqual(complete_token(Oracle(" "), ""), "")

    def test_completer_matches_the_word_tokenizer_on_short_snippets(self):
        samples = [
            "add(x)",
            "foo.bar",
            "return a",
            "1e+2 + 3",
            '"hi there"',
            'r"hi"',
            'f"hi"',
            'f"""hi"""',
            "() ",
            "+=1",
            "...",
        ]
        for sample in samples:
            expected = tokenize_python(sample)[0]
            produced = complete_token(Oracle(sample), "")
            self.assertEqual(produced, expected, sample)

    def test_partial_names_are_separated_from_context(self):
        self.assertEqual(strip_partial("for item in "), ("for item in ", ""))
        self.assertEqual(strip_partial("for item in ra"), ("for item in ", "ra"))
        self.assertEqual(strip_partial("obj.na"), ("obj.", "na"))
        self.assertEqual(strip_partial("x = 12"), ("x = ", "12"))
        self.assertEqual(strip_partial(""), ("", ""))

    def test_suggest_inserts_only_the_untyped_suffix(self):
        class Fake:
            model_id = "fake"

            def predict(self, source_prefix):
                self.seen = source_prefix
                return Prediction(text="range", model_id=self.model_id, probability=0.5)

        fake = Fake()
        suggestion = suggest(fake, "for item in ra")
        self.assertEqual(fake.seen, "for item in ")
        self.assertEqual(suggestion.insert_text, "nge")
        self.assertEqual(suggestion.full_token, "range")
        self.assertTrue(suggestion.matches_partial)
        self.assertGreaterEqual(suggestion.prediction.latency_ms, 0.0)

    def test_suggest_hides_a_prediction_that_disagrees_with_the_partial(self):
        class Fake:
            model_id = "fake"

            def predict(self, source_prefix):
                return Prediction(text="enumerate", model_id=self.model_id)

        suggestion = suggest(Fake(), "for item in ra")
        self.assertEqual(suggestion.insert_text, "")
        self.assertFalse(suggestion.matches_partial)
        self.assertEqual(suggestion.full_token, "enumerate")

    def test_local_names_offer_identifiers_already_used(self):
        source = "def calculate_total(items):\n    total = 0\n    return "
        choices = local_name_choices(source, "")
        names = [item["full_token"] for item in choices]
        self.assertIn("total", names)
        self.assertNotIn("return", names)
        continued = local_name_choices(source + "to", "to")
        self.assertEqual(continued[0]["full_token"], "total")
        self.assertEqual(continued[0]["insert_text"], "tal")

    def test_editor_choices_keep_the_model_suggestion_first(self):
        class Fake:
            model_id = "fake"

            def predict(self, source_prefix):
                return Prediction(text="self", model_id=self.model_id)

        source = "def calculate_total(items):\n    total = 0\n    return "
        suggestion = suggest(Fake(), source)
        choices = editor_choices(source, suggestion)
        self.assertEqual(choices[0]["full_token"], "self")
        self.assertEqual(choices[0]["source"], "model")
        self.assertIn("total", [item["full_token"] for item in choices])

    def test_suggest_is_quiet_inside_a_string(self):
        class Fake:
            model_id = "fake"

            def predict(self, source_prefix):
                raise AssertionError("the model must not be called inside a string")

        suggestion = suggest(Fake(), 'name = "hel')
        self.assertEqual(suggestion.insert_text, "")
        self.assertFalse(suggestion.prediction.covered)

    def test_editor_choices_are_empty_inside_strings_and_comments(self):
        class Fake:
            model_id = "fake"

            def predict(self, source_prefix):
                return Prediction(text="note", model_id=self.model_id)

        string_suggestion = suggest(Fake(), 'msg = "hel')
        self.assertEqual(editor_choices('msg = "hel', string_suggestion), [])
        comment_suggestion = suggest(Fake(), "x = 1  # note")
        self.assertEqual(editor_choices("x = 1  # note", comment_suggestion), [])

    def test_prefix_window_keeps_the_last_lines_only(self):
        text = "one\ntwo\nthree\nfour"
        window = prefix_window(text, len(text), max_lines=2)
        self.assertEqual(window, "three\nfour")
        self.assertEqual(prefix_window("abc", 2, max_lines=5), "ab")


if __name__ == "__main__":
    unittest.main()
