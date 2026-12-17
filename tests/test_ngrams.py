import pickle
import sys
import tempfile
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
    save_compact,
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

HAND_SEQUENCES = [
    ["go", "left", "now"],
    ["go", "left", "now"],
    ["go", "left", "later"],
    ["stop"],
]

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

        bigram = predict_next_token_detail(model, ["go"])
        self.assertEqual(bigram.text, "left")
        self.assertEqual(bigram.order_used, 2)
        self.assertFalse(bigram.used_backoff)
        self.assertAlmostEqual(bigram.probability, 1.0)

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
        p_unseen = add_k_probability(0, 10, len(vocab) + 1, k=1.0)
        self.assertGreater(p_unseen, 0.0)
        self.assertAlmostEqual(p_unseen, 1.0 / (10 + 6))
        p_context = unseen_token_add_k_probability(model, ["go", "left"], k=1.0)
        self.assertIsNotNone(p_context)
        self.assertGreater(p_context, 0.0)

    def test_add_one_distribution_sums_to_one_and_keeps_the_winner(self):
        model = build_ngram_model(HAND_SEQUENCES, n=3)
        vocab = vocabulary_from_model(model)
        self.assertEqual(len(vocab), 5)
        bucket = model["tables"][2][("go", "left")]
        total = sum(bucket.values())
        self.assertEqual(total, 3)
        self.assertEqual(bucket["now"], 2)
        self.assertEqual(bucket["later"], 1)
        support = len(vocab) + 1
        prepared = dict(model)
        prepared["family"] = "word"
        prepared["vocab_size"] = len(vocab)
        guess = predict_next_token_detail(prepared, ["go", "left"])
        plain = predict_next_token_detail(model, ["go", "left"])
        self.assertEqual(guess.text, plain.text)
        self.assertEqual(guess.text, "now")
        self.assertFalse(guess.used_backoff)
        self.assertAlmostEqual(guess.probability, (2 + 1) / (total + support))
        self.assertAlmostEqual(plain.probability, 2 / 3)
        unseen = unseen_token_add_k_probability(prepared, ["go", "left"])
        self.assertAlmostEqual(unseen, 1 / (total + support))
        mass = unseen
        for token in vocab:
            mass += add_k_probability(bucket[token], total, support, k=1.0)
        self.assertAlmostEqual(mass, 1.0)

    def test_missing_vocab_size_does_not_invent_add_one(self):
        compact = compact_model(build_ngram_model(HAND_SEQUENCES, n=3))
        compact["family"] = "word"
        guess = predict_next_token_detail(compact, ["go", "left"])
        self.assertEqual(guess.text, "now")
        self.assertAlmostEqual(guess.probability, 2 / 3)
        self.assertIsNone(unseen_token_add_k_probability(compact, ["go", "left"]))
        compact["vocab_size"] = 0
        self.assertAlmostEqual(predict_next_token_detail(compact, ["go", "left"]).probability, 2 / 3)
        compact["vocab_size"] = "many"
        self.assertAlmostEqual(predict_next_token_detail(compact, ["go", "left"]).probability, 2 / 3)

    def test_saved_word_model_keeps_add_one_and_letter_model_does_not(self):
        word = build_ngram_model(HAND_SEQUENCES, n=3)
        letters = build_letter_model(HAND_TEXTS, n=3)
        with tempfile.TemporaryDirectory() as folder:
            word_path = Path(folder) / "word.pkl"
            letter_path = Path(folder) / "letter.pkl"
            save_compact(word, word_path, "word")
            save_compact(letters, letter_path, "letter")
            with word_path.open("rb") as handle:
                saved_word = pickle.load(handle)
            with letter_path.open("rb") as handle:
                saved_letter = pickle.load(handle)
        self.assertEqual(saved_word["vocab_size"], 5)
        self.assertEqual(saved_word["family"], "word")
        self.assertNotIn("vocab_size", saved_letter)
        sliced = slice_model(saved_word, 3)
        guess = predict_next_token_detail(sliced, ["go", "left"])
        self.assertEqual(guess.text, "now")
        self.assertAlmostEqual(guess.probability, 3 / 9)
        self.assertAlmostEqual(predict_next_char_detail(saved_letter, "a").probability, 2 / 3)
        predictor = WordPredictor(saved_word, "word-ngram-n3")
        prediction = predictor.predict("go left ")
        self.assertEqual(prediction.text, "now")
        self.assertAlmostEqual(prediction.probability, 3 / 9)
        self.assertIn("add-one", prediction.notes)
        tied = build_ngram_model([["aa", "xx"], ["aa", "yy"]], 2)
        tied["family"] = "word"
        tied["vocab_size"] = 3
        self.assertEqual(predict_next_token_detail(tied, ["aa"]).text, "yy")


if __name__ == "__main__":
    unittest.main()
