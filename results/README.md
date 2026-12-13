# Results and provenance

## Primary tables

- `evaluation.csv` contains 20 letter/word configurations, orders n=1 through 10.
- `ast_evaluation.csv` contains the AST row.
- All 21 rows use the same held-out target: the next kept Python lexical token at each token boundary. Accuracy is exact matches divided by all targets. Mean Levenshtein distance includes exact, incorrect, and empty predictions. Coverage is the share of nonempty predictions.
- `letter_character_accuracy.csv` is a separate next-character diagnostic. Do not compare it with the full-token accuracy rows.
- `figures/` contains charts generated from the full-token result table.
- Regenerate the accuracy and edit-distance curves with `src.evaluate_ngrams`; regenerate the selected-model comparison and coverage chart with `scripts/plot_model_comparison.py`.

The best observed exact-match result is word n=10 (31.1395%); the lowest mean edit distance is word n=5 (4.661888). The difference in accuracy between word n=5 and n=10 is about 0.56 percentage points. These are test-set observations; n was not selected on a separate validation set.

## Dataset split and caveats

Ten pinned public repositories are documented in `data/sources.md`. The repository-level split is 884 train files and 364 test files (70.83/29.17). The recorded kept-token counts are 412,231 train and 468,931 test, so the token share is 46.8/53.2. `rich` contributes about 52.6% of the test tokens. The split separates projects, not token mass, and exact-hash checks do not rule out every near duplicate.

The word n=10 result reports 94.1173% backoff under the CSV definition: a shorter matched order than the available prefix could support. A separate histogram in `results/phase3_audit.json` gives 94.45995% below order 10 because its denominator also counts early-file positions where order 10 was impossible. Do not treat those percentages as interchangeable.

The AST CSV records 304,370 unparsed positions out of 468,931 (64.9072%). This is a full-test count from the 2 Dec rerun. The separate systematic audit sample in `results/phase3_sample.jsonl` found 7,517 of 11,897 sampled positions unparsed (63.2%); the sample selects token indices divisible by 40 within each file and is not a random sample. `results/phase3_audit.json` records the sample size and stride, and it does not store the unparsed count.

The same audit sample includes actual predictions and targets for all three families. An independent recomputation confirmed its exact-match flags and edit distances. Its sample metrics are not substitutes for the full-test results.

## Reproduction and artifact status

The tracked CSVs and charts are full-run outputs. The data source trees and model pickles are excluded from Git. To rebuild from a fresh checkout, use Python 3.12, run `scripts/restore_sources.py`, then `src/prepare_dataset.py`, `src/run_ngram_training.py`, `src/evaluate_ngrams.py`, and `src/ast_model.py` in that order. The latter three commands retrain and overwrite the corresponding ignored models/result tables. Keep the full-run outputs separate from any sample-only audit.

The release audit records which commands were run in the current environment and whether the 21-row run was reproduced there. The saved model hashes are in `models/manifest.json` after training; that file is ignored and therefore is not part of a fresh clone.
