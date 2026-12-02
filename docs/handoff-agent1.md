# Agent 1 handoff

Word and letter n-gram models are trained, saved compact, and scored on every kept token in `data/processed/test`. The Week 9 word regression matched. No tokenizer change was made.

## Commands

From `/Users/thanmaygopal/Documents/a1-329/COSC329-Mini-Copilot`, with the existing `.venv`:

```bash
.venv/bin/python tests/test_shared.py
.venv/bin/python tests/test_ngrams.py
.venv/bin/python -m src.run_ngram_training
.venv/bin/python -m src.evaluate_ngrams
```

Training reads only `data/processed/train` (884 files, 756 non-empty token sequences, 758 non-empty character sequences, 0 files skipped). It trains order 10 once per family. Smaller n is the prefix of those tables. The command rewrote `results/week9-training.txt` and saved the compact pickles. Context counts match the previous training log (word n = 10 has 301,456 contexts; letter n = 10 has 772,040).

Evaluation reads only `data/processed/test`. It printed `wrote .../results/evaluation.csv` and exited 0. `results/week9-evaluation.txt` was not modified.

## Tests

`tests/test_ngrams.py`: 10 tests, OK. `tests/test_shared.py`: 12 tests, OK.

The n-gram tests include a hand-counted corpus (`go left now` twice, `go left later`, `stop`). The context `("go", "left")` has `now` 2 and `later` 1, so the probability is 2/3 and the order used is 3. An unseen history backs off to the unigram, where `go` and `left` tie at 3 and `left` wins because it is lexicographically greater (probability 3/10, order 1, backoff true). A pickle round-trip of the compact tables matches the in-memory Counter model on argmax, backoff, and probability. An order-2 slice of an order-10 compact model matches a model trained directly at n = 2.

The letter check uses `"ab "`, `"ab "`, `"ac "`. After `"a"` the counts are `b` 2 and `c` 1. `complete_token` on an empty prefix spells `ab`. The letter predictor's probability on that call is the first character's unigram probability, 3/9, and the note says the probability and backoff describe that first character.

`SKIP_TYPES` is unchanged. `tests/test_shared.py` still asserts it equals `src.examples.SKIP_TYPES`.

## Week 9 regression

Matched. Same tokenizer, same 468,931 test tokens, 0 files skipped.

| check | this run, four decimals | Week 9 |
| --- | --- | --- |
| word n = 10 accuracy | 0.3114 | 0.3114 |
| word n = 5 mean edit distance | 4.6619 | 4.6619 |

Every other word row also matches `results/week9-evaluation.txt` to four decimals (accuracy and mean edit distance). The six-decimal values are in the CSV below. There is no mismatch to explain.

The Week 9 letter "word accuracy" (0.1249 at n = 10, 295,493 whitespace-separated words) was whitespace-based and is not comparable. See `results/ngram_interpretation.md`.

The next-character diagnostic also reproduces the Week 9 character table to four decimals, including 0.6271 at n = 10 on 3,260,303 characters. That file is `results/letter_character_accuracy.csv` and is labeled diagnostic. It is not in the comparison chart.

## evaluation.csv

`target` is `python-token` on every row. `predictions` is 468,931. `skipped_files` is 0. Mean latency is milliseconds for the prediction call only.

| family | n | correct | accuracy | mean edit distance | coverage | backoff rate | mean latency ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| word | 1 | 37266 | 0.079470 | 4.922065 | 1.000000 | 0.000000 | 0.000859 |
| word | 2 | 86726 | 0.184944 | 4.837639 | 1.000000 | 0.153502 | 0.000986 |
| word | 3 | 127436 | 0.271759 | 4.749741 | 1.000000 | 0.365977 | 0.001152 |
| word | 4 | 135714 | 0.289411 | 4.710714 | 1.000000 | 0.559850 | 0.001286 |
| word | 5 | 143398 | 0.305798 | 4.661888 | 1.000000 | 0.723200 | 0.001340 |
| word | 6 | 144844 | 0.308881 | 4.685169 | 1.000000 | 0.821112 | 0.001513 |
| word | 7 | 145245 | 0.309736 | 4.702502 | 1.000000 | 0.886007 | 0.001777 |
| word | 8 | 145630 | 0.310557 | 4.700724 | 1.000000 | 0.913712 | 0.001894 |
| word | 9 | 145901 | 0.311135 | 4.696454 | 1.000000 | 0.930794 | 0.002128 |
| word | 10 | 146023 | 0.311395 | 4.692678 | 1.000000 | 0.941173 | 0.002703 |
| letter | 1 | 0 | 0.000000 | 5.003879 | 0.000000 | 0.000000 | 0.001222 |
| letter | 2 | 8876 | 0.018928 | 23.859348 | 0.427304 | 0.000004 | 0.223740 |
| letter | 3 | 34419 | 0.073399 | 9.064694 | 0.722799 | 0.019512 | 0.242310 |
| letter | 4 | 61662 | 0.131495 | 12.082481 | 0.742557 | 0.048745 | 0.085149 |
| letter | 5 | 76913 | 0.164018 | 6.311632 | 0.745238 | 0.102665 | 0.055175 |
| letter | 6 | 85477 | 0.182281 | 7.039385 | 0.748893 | 0.184982 | 0.059959 |
| letter | 7 | 96702 | 0.206218 | 6.912836 | 0.761752 | 0.255728 | 0.062094 |
| letter | 8 | 103051 | 0.219757 | 6.733202 | 0.774093 | 0.322653 | 0.062419 |
| letter | 9 | 109786 | 0.234120 | 6.608100 | 0.781895 | 0.390588 | 0.062136 |
| letter | 10 | 114354 | 0.243861 | 6.229450 | 0.789528 | 0.445477 | 0.060527 |

Letter `backoff_rate` counts a backoff on the first character of `complete_token`. Word `backoff_rate` counts a backoff on the token itself.

Figures, two lines each (word token and letter token), with no character accuracy:

- `results/figures/accuracy_vs_n.png`
- `results/figures/edit_distance_vs_n.png`

## Best models

`models/manifest.json` lists the accuracy winners. Ties break toward the smaller n. Both winners are n = 10, so the n = 10 ids are not repeated. There is no AST entry.

| model id | file | accuracy | mean edit distance |
| --- | --- | ---: | ---: |
| `word-ngram-n10` | `word_ngrams.pkl` | 0.311395 | 4.692678 |
| `letter-ngram-n10` | `letter_ngrams.pkl` | 0.243861 | 6.229450 |

Paths in the manifest are filenames inside `models/`.

## How the editor should load them

Do not train on startup. Read `models/manifest.json`, then:

```python
from src.model_store import load_predictor

word = load_predictor("word-ngram-n10")
letter = load_predictor("letter-ngram-n10")
prediction = word.predict(source_prefix)
```

`load_predictor` accepts `word-ngram-n1` through `word-ngram-n10` and `letter-ngram-n1` through `letter-ngram-n10`. It loads `models/word_ngrams.pkl` or `models/letter_ngrams.pkl` and slices to that n. A missing file raises `FileNotFoundError` naming `word_ngrams.pkl` or `letter_ngrams.pkl`.

`predict(source_prefix)` returns a `Prediction`:

- Word: `tokenize_prefix` from `src.examples`, then `predict_next_token_detail`. An incomplete prefix such as `def add(` still yields the tokens that were already closed.
- Letter: `complete_token` with `max_context = n - 1`, fed by `predict_next_char_detail`.
- `text` is the token to show. `covered` is true when `text` is non-empty.
- `model_order` is n.
- `context_size` is the matched context length. `backoff_order` is that length plus one, the order that fired.
- `used_backoff` is true when `backoff_order` is less than `min(n, len(context) + 1)`.
- `probability` is the winning count divided by the bucket total. It is `None` when no bucket hit. For the letter model this probability, and the context and backoff fields, describe the first character only. `prediction.notes` says so. The probability is not a probability for the whole spelled token.
- `latency_ms` is left at 0 so `suggest()` can time the call.

The saved tables store, for each context, the winning symbol, its count, and the bucket total. That is enough for the same argmax, the same tie break (higher count, then the lexicographically greater string), the same backoff, and the same probability as the in-memory counters. The unit test on the hand-built corpus checks that. The full test-set word numbers matching Week 9 is the same check on the real word model.

## Files written

- `src/word_ngram.py`, `src/letter_ngram.py`, `src/evaluate_ngrams.py`, `src/run_ngram_training.py`, `src/model_store.py`
- `tests/test_ngrams.py`
- `models/word_ngrams.pkl`, `models/letter_ngrams.pkl`, `models/manifest.json`
- `results/evaluation.csv`, `results/letter_character_accuracy.csv`
- `results/figures/accuracy_vs_n.png`, `results/figures/edit_distance_vs_n.png`
- `results/ngram_interpretation.md`, `results/week9-training.txt` (rewritten by the training command)
- `docs/handoff-agent1.md`
