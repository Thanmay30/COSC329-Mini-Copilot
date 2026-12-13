# Deterministic checks for the AST next-token model.
# Every count below was calculated from the tiny sources in that test.
# Nothing here reads data/processed.

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.ast_model import (
    AstPredictor,
    load_model,
    save_model,
    train_on_sources,
    write_evaluation_csv,
)
from src.predictor import Prediction
from src.syntax_recovery import analyze_prefix, continuation_status


def _state(source):
    return analyze_prefix(source)


class RecoveryTests(unittest.TestCase):
    def test_continuation_status_does_not_mean_the_guess_is_correct(self):
        self.assertEqual(continuation_status("if x ==", ""), "no_prediction")
        self.assertEqual(continuation_status("a=", "="), "not_a_lexical_token")
        # A closing paren is the next token, and the def header still has no body.
        self.assertEqual(continuation_status("def add(", ")"), "recovery_parse_failed")
        # x = 1 is a complete statement. Recovery parses it. That is not a claim that 1 was the intended value.
        self.assertEqual(continuation_status("x = ", "1"), "recovery_parse_succeeded")
        # A proposed identifier must not be discarded as a partial editor token.
        self.assertEqual(continuation_status("x = foo ", "bar"), "recovery_parse_failed")
        # Nor can parsing succeed after dropping `else` and inserting `pass`.
        self.assertEqual(continuation_status("if x:", "else"), "recovery_parse_failed")
        # A keyword token by itself is not a complete import statement.
        self.assertEqual(continuation_status("", "import"), "recovery_parse_failed")

    def test_candidate_recovery_for_containers_and_malformed_delimiters(self):
        self.assertEqual(continuation_status("[1", "]"), "recovery_parse_succeeded")
        self.assertEqual(continuation_status("{'a': 1", "}"), "recovery_parse_succeeded")
        self.assertEqual(continuation_status("([)]", "x"), "recovery_parse_failed")
        self.assertEqual(continuation_status("obj.", "name"), "recovery_parse_succeeded")
    def test_function_definition_slot(self):
        # The trailing colon gets an indented pass, so the cursor stays inside the function.
        self.assertEqual(_state("def add(a, b):").slot, "FunctionDef")
        self.assertEqual(_state("def add(a, b):\n    ").slot, "FunctionDef")
        self.assertEqual(_state("def add(a, b):\n    return").keyword, "return")

    def test_call_and_unclosed_parenthesis(self):
        state = _state("foo(")
        self.assertEqual(state.slot, "Call")
        self.assertEqual(state.bracket, "(")
        self.assertEqual(state.previous, "(")
        # A trailing name is dropped, then the parenthesis is closed. Still a call.
        self.assertEqual(_state("foo(bar").slot, "Call")
        self.assertEqual(_state("values.append(").slot, "Call")

    def test_completed_keyword_is_not_dropped_as_a_partial_name(self):
        from src.syntax_recovery import _drop_trailing_partial_name

        self.assertEqual(_drop_trailing_partial_name("foo(ba"), "foo(")
        self.assertEqual(_drop_trailing_partial_name("def f():\n try"), "def f():\n try")
        self.assertEqual(_drop_trailing_partial_name("if x:\n pass\nelse"), "if x:\n pass\nelse")
        self.assertEqual(_drop_trailing_partial_name("x = None"), "x = None")
        # keeping try still leaves an incomplete header, so the slot stays unparsed
        self.assertEqual(_state("def f():\n try").slot, "unparsed")
        self.assertEqual(_state("if x:\n pass\nelse").previous, "else")

    def test_if_for_while_slots(self):
        self.assertEqual(_state("if cond:").slot, "If")
        self.assertEqual(_state("if cond:\n    ").slot, "If")
        self.assertEqual(_state("for item in xs:").slot, "For")
        self.assertEqual(_state("for item in ").slot, "unparsed")
        self.assertEqual(_state("while cond:").slot, "While")
        self.assertEqual(_state("while cond:\n    ").slot, "While")

    def test_assignment_and_attribute(self):
        self.assertEqual(_state("x = ").slot, "unparsed")
        self.assertEqual(_state("x = ").previous, "=")
        # The open parenthesis is closed, and the cursor sits inside the assignment.
        self.assertEqual(_state("x = (1").slot, "Assign")
        dot = _state("obj.")
        self.assertEqual(dot.slot, "unparsed")
        self.assertTrue(dot.after_dot)
        self.assertEqual(dot.previous, ".")
        # `obj.name` drops the trailing name and leaves `obj.`, which does not parse.
        self.assertEqual(_state("obj.name").slot, "unparsed")
        self.assertEqual(_state("obj.name").previous, "name")

    def test_missing_colon_and_invalid_source_are_unparsed(self):
        # Dropping the trailing name leaves `def add(` and `if `, and neither parses.
        self.assertEqual(_state("def add(a, b)").slot, "unparsed")
        self.assertEqual(_state("if cond").slot, "unparsed")
        self.assertEqual(_state("$$$").slot, "unparsed")
        self.assertEqual(_state("def add(").slot, "unparsed")

    def test_empty_source_is_a_module(self):
        state = _state("")
        self.assertEqual(state.slot, "Module")
        self.assertEqual(state.previous, "")
        self.assertEqual(state.keyword, "")
        self.assertEqual(state.bracket, "none")
        self.assertFalse(state.after_dot)

    def test_indented_cursor_stays_in_the_function(self):
        inside = "def add(a, b):\n    return 1\n    "
        outside = "def add(a, b):\n    return 1\n"
        self.assertEqual(_state(inside).slot, "FunctionDef")
        self.assertEqual(_state(outside).slot, "Module")

    def test_line_drop_keeps_a_later_valid_statement(self):
        # The first line cannot be repaired. Dropping it leaves a real assignment.
        self.assertEqual(_state("x =\ny = 2\n").slot, "Module")
        # The garbage line is dropped. The cursor is still inside the if/else.
        recovered = _state("GARBAGE\nif cond:\n    y = 1\nelse:\n    y = 2")
        self.assertEqual(recovered.slot, "If")


class CountTests(unittest.TestCase):
    def test_function_name_uses_the_majority_count(self):
        model = train_on_sources(
            [
                "def alpha():\n    return 1\n",
                "def alpha():\n    return 1\n",
                "def beta():\n    return 2\n",
            ]
        )
        # Prefixes before the name are identical, so the key is shared.
        # Next tokens: alpha, alpha, beta. alpha has 2 of 3.
        prediction = model.predict("def ")
        self.assertIsInstance(prediction, Prediction)
        self.assertEqual(prediction.text, "alpha")
        self.assertEqual(prediction.probability, 2 / 3)
        self.assertFalse(prediction.used_backoff)
        self.assertEqual(prediction.model_id, "ast-syntax")
        # A one-one tie on a separate corpus. The greater string wins.
        tied = train_on_sources(
            [
                "def alpha():\n    pass\n",
                "def beta():\n    pass\n",
            ]
        )
        tie = tied.predict("def ")
        self.assertEqual(tie.text, "beta")
        self.assertEqual(tie.probability, 1 / 2)

    def test_return_value_is_shared_across_functions(self):
        model = train_on_sources(
            [
                "def alpha():\n    return 1\n",
                "def alpha():\n    return 1\n",
                "def beta():\n    return 2\n",
            ]
        )
        # Both functions produce the same slot and the same previous token, `return`.
        # Next tokens: 1, 1, 2. The beta file's true token is 2, and the model still says 1.
        prediction = model.predict("def alpha():\n    return ")
        self.assertEqual(prediction.text, "1")
        self.assertEqual(prediction.probability, 2 / 3)
        self.assertNotEqual(prediction.text, "2")
        self.assertIn("ast_slot=FunctionDef", prediction.notes)

    def test_call_argument_counts(self):
        model = train_on_sources(
            [
                "foo(bar)\n",
                "foo(bar)\n",
                "foo(baz)\n",
            ]
        )
        prediction = model.predict("foo(")
        self.assertEqual(prediction.text, "bar")
        self.assertEqual(prediction.probability, 2 / 3)
        self.assertFalse(prediction.used_backoff)
        self.assertIn("ast_slot=Call", prediction.notes)

    def test_if_counts(self):
        model = train_on_sources(
            [
                "if cond:\n    pass\n",
                "if cond:\n    pass\n",
                "if other:\n    pass\n",
            ]
        )
        prediction = model.predict("if ")
        self.assertEqual(prediction.text, "cond")
        self.assertEqual(prediction.probability, 2 / 3)

    def test_for_counts(self):
        model = train_on_sources(
            [
                "for item in xs:\n    pass\n",
                "for item in xs:\n    pass\n",
                "for item in ys:\n    pass\n",
            ]
        )
        prediction = model.predict("for item in ")
        self.assertEqual(prediction.text, "xs")
        self.assertEqual(prediction.probability, 2 / 3)
        self.assertIn("ast_slot=unparsed", prediction.notes)
        header = model.predict("for item in xs:")
        self.assertIn("ast_slot=For", header.notes)

    def test_assignment_counts(self):
        model = train_on_sources(
            [
                "x = 1\n",
                "x = 1\n",
                "x = 2\n",
            ]
        )
        prediction = model.predict("x = ")
        self.assertEqual(prediction.text, "1")
        self.assertEqual(prediction.probability, 2 / 3)
        self.assertIn("ast_slot=unparsed", prediction.notes)

    def test_attribute_counts(self):
        model = train_on_sources(
            [
                "obj.method\n",
                "obj.method\n",
                "obj.other\n",
            ]
        )
        prediction = model.predict("obj.")
        self.assertEqual(prediction.text, "method")
        self.assertEqual(prediction.probability, 2 / 3)
        self.assertTrue(prediction.syntax_ok)
        self.assertIn("ast_slot=unparsed", prediction.notes)

    def test_empty_prefix_uses_the_only_observed_first_token(self):
        model = train_on_sources(["x = 1\n"])
        prediction = model.predict("")
        # The only observation at the empty prefix is the first token, `x`.
        self.assertEqual(prediction.text, "x")
        self.assertEqual(prediction.probability, 1.0)
        self.assertFalse(prediction.used_backoff)
        self.assertEqual(prediction.syntax_ok, True)

    def test_invalid_prefix_backs_off_but_still_predicts(self):
        model = train_on_sources(["x = 1\n"])
        # `x ` parses, so the only unparsed training prefix is `x = `, whose next token is `1`.
        # `))))` is also unparsed. The full key misses (previous token `)` was never seen)
        # and the shorter key without previous_token hits `1`.
        prediction = model.predict("))))")
        self.assertIsInstance(prediction, Prediction)
        self.assertEqual(prediction.text, "1")
        self.assertEqual(prediction.probability, 1.0)
        self.assertTrue(prediction.used_backoff)
        self.assertIn("ast_slot=unparsed", prediction.notes)

    def test_live_incomplete_prefixes_do_not_raise(self):
        model = train_on_sources(["x = 1\n"])
        for prefix in ("def add(", "for item in ", "while cond:", ""):
            prediction = model.predict(prefix)
            self.assertIsInstance(prediction, Prediction)
            self.assertEqual(prediction.model_id, "ast-syntax")
            self.assertIsInstance(prediction.syntax_ok, bool)
            self.assertGreaterEqual(prediction.latency_ms, 0.0)

    def test_syntax_ok_false_does_not_replace_the_argmax(self):
        # `a = ` is followed by `=` once, and `a = = ` is followed by `1` once.
        # Those prefixes share the key (previous token `=`). Count tie, `=` > `1`.
        model = train_on_sources(["a = = 1\n"])
        prediction = model.predict("a=")
        self.assertEqual(prediction.text, "=")
        self.assertEqual(prediction.probability, 1 / 2)
        self.assertFalse(prediction.used_backoff)
        # `a=` + `=` is the single token `==`, so the prediction is not a plausible next token.
        self.assertFalse(prediction.syntax_ok)

    def test_while_header_backoff_on_a_model_that_never_saw_it(self):
        model = train_on_sources(["x = 1\n"])
        prediction = model.predict("while cond:")
        self.assertEqual(_state("while cond:").slot, "While")
        self.assertEqual(prediction.text, "x")
        self.assertTrue(prediction.used_backoff)
        self.assertEqual(prediction.probability, 1 / 3)

    def test_pickle_roundtrip(self):
        model = train_on_sources(["foo(bar)\n", "foo(bar)\n", "foo(baz)\n"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ast_model.pkl"
            save_model(model, path)
            loaded = load_model(path)
        self.assertIsInstance(loaded, AstPredictor)
        self.assertEqual(loaded.model_id, "ast-syntax")
        self.assertEqual(loaded.predict("foo(").text, "bar")

    def test_evaluation_csv_records_unparsed_count_and_rate(self):
        stats = {
            "predictions": 4,
            "correct": 2,
            "distance_sum": 3,
            "nonempty": 4,
            "backoff": 1,
            "latency_sum": 8.0,
            "skipped": 0,
            "unparsed": 3,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ast_evaluation.csv"
            write_evaluation_csv(stats, path)
            row = path.read_text().splitlines()
        self.assertEqual(row[0].split(",")[-2:], ["unparsed", "unparsed_rate"])
        self.assertEqual(row[1].split(",")[-2:], ["3", "0.750000"])


if __name__ == "__main__":
    unittest.main()
