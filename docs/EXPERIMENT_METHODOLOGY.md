# Experiment methodology

## Dataset

Ten public Python repositories are listed with licenses in `data/sources.md`.

| Folder | Project | Split |
| --- | --- | --- |
| project-01 | requests | train |
| project-02 | flask | train |
| project-03 | click | test |
| project-04 | rich | test |
| project-05 | typer | train |
| project-06 | httpx | test |
| project-07 | attrs | train |
| project-08 | schedule | train |
| project-09 | python-dotenv | train |
| project-10 | alive-progress | train |

Recounted on 1 Dec 2026 from `data/processed`:

- 1,248 Python files
- 884 training files (70.83%)
- 364 testing files (29.17%)

The split is by repository. No project directory appears on both sides. The only byte-identical files across the split are empty `__init__.py` files and one empty script. They carry no code.

File count is near 70/30. Byte count is not. Training files are about 2.99 MB and test files are about 3.32 MB, because `rich` (project-04) is in the test set and contains large Unicode tables. Report both figures. Do not claim a 70/30 byte split.

Training logs show 756 non-empty token sequences and 758 non-empty character sequences out of 884 files. The gap is empty files and files with only comments. Those files are not errors. `week9-training.txt` reports zero tokenizer failures.

## Prediction target

Every primary number answers the same question: at a token boundary in a held-out file, what is the next kept Python token?

Positions come from the full file, because that is how the true token is known. The model receives only `text[:start]`. It does not receive the token, later tokens, or an AST built from later code.

A letter model that is right on the next character is not counted as right in the primary table. It has to spell the token. Character accuracy is written to `results/letter_character_accuracy.csv` and labeled diagnostic.

Failed and empty predictions stay in the denominator.

- Accuracy = exact string matches / predictions
- Mean edit distance = mean Levenshtein distance, including zeros for exact matches
- Coverage = non-empty predictions / predictions
- Backoff rate = predictions whose matched context was shorter than the context available, divided by predictions
- Skipped files = test files `parse_source` rejected

Edit distance is `src.metrics.levenshtein`. It matches RapidFuzz on the checked pairs. Use this function for new results so the definition cannot drift.

## Models that must appear

Twenty n-gram rows (letter n=1..10 and word n=1..10) plus one AST row. Same test files, same token positions.

Word rows should reproduce the Week 9 table if the tokenizer is unchanged:

| n | Week 9 word accuracy | Week 9 mean edit distance |
| --- | --- | --- |
| 5 | 0.3058 | 4.6619 |
| 10 | 0.3114 | 4.6927 |

The Week 9 letter "word accuracy" (12.49% at n=10) used whitespace-separated words. Do not put that number in the comparison chart. It is not the same target.

## Choosing the best model

Pick the best model by exact token accuracy, and report mean edit distance beside it. If two models are close, say so, and say which one is more useful in the editor. Do not assume the largest n wins. The Week 9 word curve was already flat after n=5.

Do not tune against the test set. The tables are fixed by training counts. There is no threshold to sweep.

## Reproducibility

```bash
.venv/bin/python tests/test_shared.py
.venv/bin/python tests/test_ngrams.py
.venv/bin/python -m src.run_ngram_training
.venv/bin/python -m src.evaluate_ngrams
```

The evaluation command must print the output path it wrote. A result without that command is not a result.
