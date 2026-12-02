# Implementation status

Audited 1 Dec 2026 from the files on disk. Historical notes in the README were checked rather than trusted.

## Verified

- Ten repositories, documented in `data/sources.md` with GitHub URLs and licenses.
- 884 train files and 364 test files. 1,248 total. 70.83% / 29.17% by file count.
- Project-level split. No shared project directories. Cross-split duplicates are empty files only.
- Letter and word count models for n=1..10, with longest-context backoff, in `src/letter_ngram.py` and `src/word_ngram.py`.
- `tests/test_ngrams.py`: 6 tests, passed.
- `tests/test_shared.py`: 12 tests, passed. These cover edit distance, shared token positions, incomplete prefixes, token completion, and editor suggestions.
- Week 9 evaluation file exists and matches the numbers previously reported: word n=10 accuracy 0.3114, letter character n=10 accuracy 0.6271, word n=5 mean edit distance 4.6619. Those runs were not repeated in this audit.

## Not yet true

- Letter and word models have not been compared on one token target. The letter "word" score in the Week 9 file is a whitespace-word score.
- Models are not saved. Training prints a log and discards the tables.
- There is no AST predictor. `requirements.txt` mentions tree-sitter, but no project code imports it.
- There is no editor.
- There are no charts.
- There is no presentation.

## Requirement labels

| Requirement | Label |
| --- | --- |
| At least 10 documented Python repositories | Complete and verified |
| About 70/30, leakage prevented | Complete and verified for projects and files. Byte split is about 47/53 because rich is in test. |
| Smoothing or backoff | Implemented (backoff) and covered by unit tests. Full-data backoff rate not yet reported. |
| Letter n-grams 1 through 10 | Implemented. Primary token-level scores missing. |
| Word n-grams 1 through 10 | Implemented. Preliminary token scores exist. Not re-run in this audit. |
| AST prediction | Missing |
| Incomplete code | Prefix tokenizer and recovery design exist. AST recovery is not implemented. |
| Accuracy and edit distance on comparable targets | Partial |
| Best-model choice | Blocked on the comparable table |
| Editor with two models | Missing |

## Next work

1. Retrain, save, and score all 20 n-gram settings on the shared token target. Confirm the word rows against Week 9.
2. Implement and score the AST model on those same positions.
3. Load the saved models in the editor and compare two of them live.
4. Build the presentation only from the new table, plus the dataset counts above.
