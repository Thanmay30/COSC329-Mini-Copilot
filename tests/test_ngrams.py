# small checks that do not use the real dataset

import pickle
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.letter_ngram import (
    build_letter_model,
    predict_next_char,
    predict_next_char_detail,
    predict_word,
)
from src.model_store import (
    LetterPredictor,
    WordPredictor,
    compact_model,
    slice_model,
)
from src.token_complete import complete_token
from src.word_ngram import (
    add_k_probability,
    build_ngram_model,
    load_training_files,
    predict_next_token,
    predict_next_token_detail,
    tokenize_python,
    unseen_token_add_k_probability,
    vocabulary_from_model,
)

# Hand counts for this corpus, read left to right within each sequence only:
#   go left now | go left now | go left later | stop
# unigram: go 3, left 3, now 2, later 1, stop 1, total 10
# "left" beats "go" on the tie because l > g
# ("go", "left") -> now 2, later 1, total 3
HAND_SEQUENCES = [
    ["go", "left", "now"],
    ["go", "left", "now"],
    ["go", "left", "later"],
    ["stop"],
]

# characters of "ab ", "ab ", "ac ":
# a 3, b 2, space 3, c 1, total 9
# "a" beats space on the tie
# context "a" -> b 2, c 1, total 3
HAND_TEXTS = ["ab ", "ab ", "ac "]

SAMPLE = "def add(a, b):\n    return a + b\n"


class NgramTests(unittest.TestCase):
    def test_word_counts_and_prediction(self):
        tokens = tokenize_python(SAMPLE)
        self.assertIsNotNone(tokens)
        self.assertIn("def", tokens)
        self.assertIn("return", tokens)
        self.assertNotIn("#", "".join(tokens))
        model = build_ngram_model([tokens], 3)
        self.assertGreater(len(model["tables"][0][()]), 0)
        predicted = predict_next_token(model, tokens[:2])
        self.assertIsNotNone(predicted)

    def test_letter_counts_and_prediction(self):
        model = build_letter_model([SAMPLE], 3)
        self.assertIn("d", model["tables"][0][""])
        predicted = predict_next_char(model, "de")
        self.assertEqual(predicted, "f")

    def test_unseen_context_uses_backoff(self):
        tokens = tokenize_python(SAMPLE)
        model = build_ngram_model([tokens], 4)
        predicted = predict_next_token(model, ["not", "in", "the", "sample"])
        self.assertIn(predicted, model["tables"][0][()])
        letters = build_letter_model([SAMPLE], 4)
        predicted_char = predict_next_char(letters, "zzzz")
        self.assertIn(predicted_char, letters["tables"][0][""])
        self.assertIsInstance(predict_word(letters, "zzzz"), str)

    def test_n_equals_1_and_10(self):
        tokens = tokenize_python(SAMPLE)
        unigram = build_ngram_model([tokens], 1)
        self.assertEqual(predict_next_token(unigram, ["def"]), predict_next_token(unigram, []))
        long_model = build_ngram_model([tokens], 10)
        self.assertEqual(long_model["n"], 10)
        self.assertIsNotNone(predict_next_token(long_model, tokens[:9]))
        letter_model = build_letter_model([SAMPLE], 10)
        self.assertEqual(letter_model["n"], 10)
        self.assertIsNotNone(predict_next_char(letter_model, SAMPLE[:9]))

    def test_invalid_n(self):
        with self.assertRaises(ValueError):
            build_ngram_model([["a"]], 0)
        with self.assertRaises(ValueError):
            build_ngram_model([["a"]], 11)
        with self.assertRaises(ValueError):
            build_letter_model(["abc"], 0)

    def test_training_refuses_test_folder(self):
        with self.assertRaises(ValueError):
            load_training_files(ROOT / "data" / "processed" / "test")

    def test_hand_counted_word_conditional_backoff_and_compact_load(self):
        model = build_ngram_model(HAND_SEQUENCES, 3)
        pair = model["tables"][2][("go", "left")]
        self.assertEqual(pair["now"], 2)
        self.assertEqual(pair["later"], 1)
        self.assertEqual(sum(pair.values()), 3)
        unigram = model["tables"][0][()]
        self.assertEqual(unigram["go"], 3)
        self.assertEqual(unigram["left"], 3)
        self.assertEqual(sum(unigram.values()), 10)

        matched = predict_next_token_detail(model, ["go", "left"])
        self.assertEqual(matched.text, "now")
        self.assertEqual(matched.order_used, 3)
        self.assertFalse(matched.used_backoff)
        self.assertAlmostEqual(matched.probability, 2 / 3)
        self.assertEqual(predict_next_token(model, ["go", "left"]), "now")

        # one previous token can support a bigram, and ("go",) was stored
        bigram = predict_next_token_detail(model, ["go"])
        self.assertEqual(bigram.text, "left")
        self.assertEqual(bigram.order_used, 2)
        self.assertFalse(bigram.used_backoff)
        self.assertAlmostEqual(bigram.probability, 1.0)

        # unseen history falls through to the unigram, where left and go tie
        backed = predict_next_token_detail(model, ["missing"])
        self.assertEqual(backed.text, "left")
        self.assertEqual(backed.order_used, 1)
        self.assertTrue(backed.used_backoff)
        self.assertAlmostEqual(backed.probability, 3 / 10)

        longer = predict_next_token_detail(model, ["left", "zzz"])
        self.assertEqual(longer.text, "left")
        self.assertEqual(longer.order_used, 1)
        self.assertTrue(longer.used_backoff)
        self.assertEqual(
            min(model["n"], len(["left", "zzz"]) + 1),
            3,
        )

        # a unigram model cannot back off: nothing longer was available to it
        unigram_model = build_ngram_model(HAND_SEQUENCES, 1)
        only = predict_next_token_detail(unigram_model, ["go", "left", "now"])
        self.assertEqual(only.text, "left")
        self.assertEqual(only.order_used, 1)
        self.assertFalse(only.used_backoff)

        compact = compact_model(model)
        loaded = pickle.loads(pickle.dumps(compact))
        contexts = [
            ["go", "left"],
            ["go"],
            ["missing"],
            ["left", "zzz"],
            [],
            ["extra", "go", "left"],
        ]
        for context in contexts:
            self.assertEqual(
                predict_next_token_detail(model, context),
                predict_next_token_detail(loaded, context),
            )

        # order 2 trained directly matches the prefix of the order-10 compact tables
        direct = build_ngram_model(HAND_SEQUENCES, 2)
        prefix = slice_model(compact_model(build_ngram_model(HAND_SEQUENCES, 10)), 2)
        for context in contexts:
            self.assertEqual(
                predict_next_token_detail(direct, context),
                predict_next_token_detail(prefix, context),
            )

        predictor = WordPredictor(loaded, "word-ngram-n3")
        prediction = predictor.predict("go left ")
        self.assertEqual(prediction.model_id, "word-ngram-n3")
        self.assertEqual(prediction.text, "now")
        self.assertEqual(prediction.model_order, 3)
        self.assertEqual(prediction.context_size, 2)
        self.assertEqual(prediction.backoff_order, 3)
        self.assertFalse(prediction.used_backoff)
        self.assertTrue(prediction.covered)
        self.assertAlmostEqual(prediction.probability, 2 / 3)

        # incomplete code still yields the tokens that were already closed
        incomplete = predictor.predict("go lef")
        self.assertEqual(incomplete.text, "left")
        self.assertTrue(incomplete.used_backoff)
        self.assertEqual(incomplete.backoff_order, 1)
        self.assertAlmostEqual(incomplete.probability, 3 / 10)

    def test_tie_breaks_toward_the_lexicographically_greater_string(self):
        model = build_ngram_model([["aa", "xx"], ["aa", "yy"]], 2)
        bucket = model["tables"][1][("aa",)]
        self.assertEqual(bucket["xx"], 1)
        self.assertEqual(bucket["yy"], 1)
        detail = predict_next_token_detail(model, ["aa"])
        self.assertEqual(detail.text, "yy")
        self.assertAlmostEqual(detail.probability, 0.5)
        self.assertEqual(predict_next_token_detail(compact_model(model), ["aa"]), detail)

    def test_letter_hand_count_backoff_and_token_spelling(self):
        model = build_letter_model(HAND_TEXTS, 3)
        after_a = model["tables"][1]["a"]
        self.assertEqual(after_a["b"], 2)
        self.assertEqual(after_a["c"], 1)
        self.assertEqual(sum(after_a.values()), 3)
        unigram = model["tables"][0][""]
        self.assertEqual(unigram["a"], 3)
        self.assertEqual(unigram[" "], 3)
        self.assertEqual(sum(unigram.values()), 9)

        matched = predict_next_char_detail(model, "a")
        self.assertEqual(matched.text, "b")
        self.assertEqual(matched.order_used, 2)
        self.assertFalse(matched.used_backoff)
        self.assertAlmostEqual(matched.probability, 2 / 3)
        self.assertEqual(predict_next_char(model, "a"), "b")

        backed = predict_next_char_detail(model, "zz")
        self.assertEqual(backed.text, "a")
        self.assertEqual(backed.order_used, 1)
        self.assertTrue(backed.used_backoff)
        self.assertAlmostEqual(backed.probability, 3 / 9)

        compact = compact_model(model)
        loaded = pickle.loads(pickle.dumps(compact))
        for context in ("", "a", "ab", "z", "zz", "ac"):
            self.assertEqual(
                predict_next_char_detail(model, context),
                predict_next_char_detail(loaded, context),
            )

        def spell(source_model, prefix):
            return complete_token(
                lambda ctx: predict_next_char(source_model, ctx) or "",
                prefix,
                max_context=source_model["n"] - 1,
            )

        # "" -> unigram "a"; "a" -> "b"; "ab" -> space, so the token is "ab"
        self.assertEqual(spell(model, ""), "ab")
        self.assertEqual(spell(loaded, ""), "ab")
        self.assertEqual(spell(model, "a"), spell(loaded, "a"))

        predictor = LetterPredictor(loaded, "letter-ngram-n3")
        prediction = predictor.predict("")
        self.assertEqual(prediction.text, "ab")
        self.assertEqual(prediction.model_order, 3)
        self.assertEqual(prediction.context_size, 0)
        self.assertEqual(prediction.backoff_order, 1)
        self.assertFalse(prediction.used_backoff)
        self.assertTrue(prediction.covered)
        self.assertAlmostEqual(prediction.probability, 3 / 9)
        self.assertIn("first character", prediction.notes)

    def test_empty_model_does_not_invent_a_probability(self):
        empty = {"n": 1, "tables": [{}], "compact": True}
        guess = predict_next_token_detail(empty, ["a"])
        self.assertEqual(guess.text, "")
        self.assertIsNone(guess.probability)
        self.assertEqual(predict_next_token(empty, ["a"]), None)
        self.assertIsNone(predict_next_char_detail(empty, "a").probability)

    def test_add_k_gives_mass_to_an_unseen_token(self):
        model = build_ngram_model(HAND_SEQUENCES, n=3)
        vocab = vocabulary_from_model(model)
        self.assertIn("go", vocab)
        self.assertNotIn("brand_new_name", vocab)
        # Unigram bucket: total 10, |V|=5, add-1 with |V|+1 for the reserved unseen outcome.
        p_unseen = add_k_probability(0, 10, len(vocab) + 1, k=1.0)
        self.assertGreater(p_unseen, 0.0)
        self.assertAlmostEqual(p_unseen, 1.0 / (10 + 6))
        # Matched backoff context still exposes add-k mass for a novel token.
        p_context = unseen_token_add_k_probability(model, ["go", "left"], k=1.0)
        self.assertIsNotNone(p_context)
        self.assertGreater(p_context, 0.0)


if __name__ == "__main__":
    unittest.main()
