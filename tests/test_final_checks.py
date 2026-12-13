# Extra checks for metrics, letter-token generation, and the restored split.
# Dataset checks skip when the ignored source trees have not been restored.

import hashlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.letter_ngram import build_letter_model, predict_next_char
from src.metrics import levenshtein
from src.model_store import LetterPredictor
from src.syntax_recovery import analyze_prefix, continuation_status
from src.word_ngram import build_ngram_model, predict_next_token_detail


class MetricAndGenerationTests(unittest.TestCase):
    def test_edit_distance_assignment_examples(self):
        self.assertEqual(levenshtein("value", "value"), 0)
        self.assertEqual(levenshtein("value", "values"), 1)
        self.assertEqual(levenshtein("", "value"), 5)
        self.assertEqual(levenshtein("values", ""), 6)

    def test_word_order_uses_at_most_n_minus_one_previous_tokens(self):
        model = build_ngram_model([["for", "item", "in", "value"]], 3)
        self.assertEqual(len(model["tables"]), 3)
        self.assertIn(("item", "in"), model["tables"][2])
        guess = predict_next_token_detail(model, ["for", "item", "in"])
        self.assertEqual(guess.text, "value")

    def test_letter_unigram_space_completes_to_an_empty_token(self):
        model = build_letter_model(["a   b   c   "], 1)
        self.assertEqual(predict_next_char(model, ""), " ")
        prediction = LetterPredictor(model, "letter-ngram-n1").predict("for item in ")
        self.assertEqual(prediction.text, "")
        self.assertFalse(prediction.covered)

    def test_letter_bigram_can_repeat_a_character_pair(self):
        model = build_letter_model(["erererer"], 2)
        prediction = LetterPredictor(model, "letter-ngram-n2").predict("e")
        self.assertTrue(prediction.text.startswith("r"))
        self.assertGreaterEqual(len(prediction.text), 4)


class RecoveryComplianceTests(unittest.TestCase):
    def test_recovered_list_and_function_slots(self):
        self.assertEqual(analyze_prefix("values = [1, 2").slot, "List")
        self.assertEqual(analyze_prefix("def add(a, b):\n    ").slot, "FunctionDef")
        self.assertEqual(analyze_prefix("for item in range(3):\n    ").slot, "For")
        self.assertEqual(analyze_prefix("if x == 1:\n    ").slot, "If")
        self.assertEqual(analyze_prefix("").slot, "Module")

    def test_incomplete_headers_can_remain_unparsed(self):
        self.assertEqual(analyze_prefix("for item in ").slot, "unparsed")
        self.assertEqual(analyze_prefix("if x == 1").slot, "unparsed")
        self.assertEqual(analyze_prefix("def add(").slot, "unparsed")

    def test_candidate_compliance_positive_negative_and_empty(self):
        self.assertEqual(continuation_status("values = [1, 2", "]"), "recovery_parse_succeeded")
        self.assertEqual(continuation_status("values = [1, 2", ")"), "recovery_parse_failed")
        self.assertEqual(continuation_status("def add(", ""), "no_prediction")
        self.assertEqual(continuation_status("x = foo ", "bar"), "recovery_parse_failed")
        self.assertEqual(continuation_status("if x:", "else"), "recovery_parse_failed")


class DatasetSplitTests(unittest.TestCase):
    def test_restored_split_keeps_projects_apart(self):
        train_dir = ROOT / "data" / "processed" / "train"
        test_dir = ROOT / "data" / "processed" / "test"
        if not train_dir.is_dir() or not test_dir.is_dir():
            self.skipTest("processed dataset is not restored")
        train = sorted(path for path in train_dir.rglob("*.py") if path.is_file())
        test = sorted(path for path in test_dir.rglob("*.py") if path.is_file())
        if not train or not test:
            self.skipTest("processed dataset is empty")
        self.assertEqual(len(train), 884)
        self.assertEqual(len(test), 364)
        train_projects = {path.relative_to(train_dir).parts[0] for path in train}
        test_projects = {path.relative_to(test_dir).parts[0] for path in test}
        self.assertFalse(train_projects & test_projects)
        self.assertEqual(
            train_projects,
            {"project-01", "project-02", "project-05", "project-07", "project-08", "project-09", "project-10"},
        )
        self.assertEqual(test_projects, {"project-03", "project-04", "project-06"})

        def hashes(paths):
            found = {}
            for path in paths:
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                found.setdefault(digest, []).append(path)
            return found

        shared = set(hashes(train)) & set(hashes(test))
        nonempty = []
        train_hashes = hashes(train)
        test_hashes = hashes(test)
        for digest in shared:
            for path in train_hashes[digest] + test_hashes[digest]:
                if path.read_bytes().strip():
                    nonempty.append(str(path))
        self.assertEqual(nonempty, [])


if __name__ == "__main__":
    unittest.main()
