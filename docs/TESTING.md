# Testing

This file records the checks used for the final submission. Passing a unit test means the software behaved as specified. It does not mean a model predicted the held-out token correctly.

## How to run

From the repository root, after installing `requirements.txt`:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The unit suite uses fixtures and does not require the trained pickle files, except that some editor tests write temporary model files. The dataset split test runs when `data/processed/train` and `data/processed/test` exist, and it skips otherwise.

## Criteria

| Kind | Pass criterion |
| --- | --- |
| Unit and regression tests | The assertion holds. |
| Dataset checks | File counts, project separation, and nonempty hash separation match the recorded split. |
| Metric checks | Accuracy equals `correct / predictions`. Edit distance matches the known examples. |
| Scientific evaluation | All 21 configurations use the same 468,931 targets. Accuracy below 100% is a measured result, not a failed test. |
| Live API checks | The trained models load and return predictions for the documented prefixes. |
| Browser checks | Ghost text, model switching, Tab, and Escape match the selected model. |

## Baseline and final unit results

Baseline on 12 Dec 2026, before the extra checks were added:

```text
Ran 70 tests in 0.065s
OK
```

The final command is the same discovery command. On 12 Dec 2026, after the added checks, the suite ran 78 tests and passed, including the restored-split check. The same command was run again later that evening and again ran 78 tests with no failures. After the keyword-recovery check was added, the suite ran 79 tests and passed. After the local-name suggestion checks were added, the suite ran 81 tests and passed.

## Test cases

| Test ID | Feature | Description | Input | Expected | Actual on 12 Dec 2026 | Status | Command or file | Data | Limitation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T01 | F09/F10 | Known Levenshtein values | `kitten`/`sitting`, empty strings | 3, and length of the other string | Matched | Pass | `tests/test_shared.py` | Hand examples | Does not score models |
| T02 | F10 | Assignment edit-distance examples | `value`/`values`, empty/`value` | 0 for identical, 1, and 5 | Matched | Pass | `tests/test_final_checks.py` | Hand examples | Character distance, not token distance |
| T03 | F10 | Distance matches RapidFuzz | Short pairs | Same integer distance | Matched | Pass | `tests/test_shared.py` | Hand examples | RapidFuzz is a check, not the stored metric |
| T04 | F04 | Word counts and prediction | Fixture sequences | Most frequent next token | Matched | Pass | `tests/test_ngrams.py` | Unit fixture | Not the full corpus |
| T05 | F04 | Order n uses at most n-1 previous tokens | One sequence, n=3 | Context `item in` predicts `value` | Matched | Pass | `tests/test_final_checks.py` | Unit fixture | Checks stored context length |
| T06 | F04 | Tie-breaking | Equal counts | Lexicographically greater token | Matched | Pass | `tests/test_ngrams.py` | Unit fixture | Stable, not semantic |
| T07 | F05 | Unseen context backs off | Unseen history | Shorter known context | Matched | Pass | `tests/test_ngrams.py` | Unit fixture | Backoff, not Laplace smoothing |
| T08 | F03 | Letter counts and prediction | Fixture text | Next character from counts | Matched | Pass | `tests/test_ngrams.py` | Unit fixture | Character prediction |
| T09 | F03 | Letter n=1 empty token | Unigram space model | Empty complete token | Matched | Pass | `tests/test_final_checks.py` | Unit fixture | Explains zero complete-token accuracy |
| T10 | F03 | Letter n=2 repeated run | `erererer` | Generated token continues the pair | Matched | Pass | `tests/test_final_checks.py` | Unit fixture | Explains long wrong guesses |
| T11 | F03 | Token completion ignores answer length | Character oracle | Stops at a token boundary | Matched | Pass | `tests/test_shared.py` | Hand snippets | Completer only |
| T12 | F04 | Saved compact model reload | Hand-counted word model | Same backoff prediction | Matched | Pass | `tests/test_ngrams.py` | Unit fixture | In-memory compact form |
| T13 | F02 | Training refuses the test folder | Folder named `test` | Raises | Matched | Pass | `tests/test_ngrams.py` | Path check | Does not scan file contents |
| T14 | F02 | Restored split counts and separation | Processed train/test trees | 884/364, no shared projects, no nonempty shared hashes | Matched on the restored local split | Pass | `tests/test_final_checks.py` | Restored dataset | Skips if data is absent |
| T15 | F01 | Source documentation | `data/sources.md` | Ten URLs, licenses, and commits | Present | Pass | Manual inspection | `data/sources.md` | Trees themselves are gitignored |
| T16 | F06/F07 | Recovered structural slots | List, function, for, if, empty module | Named slots | Matched | Pass | `tests/test_ast.py`, `tests/test_final_checks.py` | Hand prefixes | Recovery is heuristic |
| T17 | F07 | Incomplete prefixes | `def add(`, missing closers | Prediction does not raise | Matched | Pass | `tests/test_ast.py` | Hand prefixes | Some remain unparsed |
| T18 | F08 | Candidate compliance | List closer, mismatched closer, empty prediction | Succeeded, failed, no prediction | Matched | Pass | `tests/test_final_checks.py` | Hand prefixes | Recovery success is not correctness |
| T19 | F08 | Lexical flag does not replace the argmax | Prefix where the guess is a poor continuation | Predicted token stays the count winner | Matched | Pass | `tests/test_ast.py` | Unit fixture | Flag is diagnostic |
| T20 | F06 | Structural counts | Assignment, attribute, call, if, for | Counts follow the recovered context | Matched | Pass | `tests/test_ast.py` | Unit fixture | Small trained fixture |
| T21 | F13 | Editor serves the page | `GET /` | HTML is returned | Matched | Pass | `tests/test_editor.py` | In-process server | Does not press keys |
| T22 | F13/F14 | Predict and compare endpoints | Fixture model and source | Suggestion fields and one row per model | Matched | Pass | `tests/test_editor.py` | Three-line fixture | Not the corpus models |
| T23 | F14 | Model switch changes the predictor | Two model ids | Response uses the requested model | Matched | Pass | `tests/test_editor.py` | Fixture predictors | Server-side switch |
| T24 | F15 | Insert only the untyped suffix | Partial name | `insert_text` is the remainder | Matched | Pass | `tests/test_shared.py` | Hand prefix | Frontend Tab checked separately |
| T25 | F15 | Disagreeing partial is not inserted | Partial that the guess does not continue | Empty insert text | Matched | Pass | `tests/test_shared.py` | Hand prefix | Inspector can still show the full token |
| T26 | F17 | Unknown model | Model id `nope` | 404 and no suggestion | Matched | Pass | `tests/test_editor.py` | Fixture server | |
| T27 | F17 | Missing model file | Manifest path absent | Load error is reported | Matched | Pass | `tests/test_editor.py` | Temporary files | |
| T28 | F17 | Invalid payload | Non-string source, missing model | 400 with an error | Matched | Pass | Live API on 12 Dec 2026 | Running editor | |
| T29 | F14 | Stale response guard | Client script | Older responses are ignored | Matched | Pass | `tests/test_editor.py` | Source inspection plus unit check | Browser race checked live |
| T30 | F13 | Live models load | Saved pickles | Three models, empty error list | `word-ngram-n10`, `letter-ngram-n10`, `ast-syntax` | Pass | `GET /api/models` | Local trained models | Requires rebuilt or local pickles |
| T31 | F13/F16 | Live comparison | `for item in ` | Word `value`, letter `values`, AST `result` | Matched | Pass | `POST /api/compare` | Local trained models | Not a held-out label |
| T32 | F16 | Backoff and empty prediction | `if x ==` | Word `0` with backoff, letter empty | Matched | Pass | `POST /api/compare` | Local trained models | |
| T33 | F15 | Ghost text follows the selected model | Type `for item in `, switch to letter | Ghost `value`, then `values` | Matched | Pass | Browser session | Live editor | |
| T34 | F15 | Tab accepts the continuation | Letter ghost `values` | Buffer becomes `for item in values` | Matched, caret at end | Pass | Browser session | Live editor | |
| T35 | F15 | Escape dismisses without editing | Letter ghost `values` | Buffer stays `for item in ` | Matched | Pass | Browser session | Live editor | |
| T36 | F14 | Rapid switching settles on the selected model | Type `def add(`, switch models | Final inspector is `word-ngram-n10` with `)` | Matched | Pass | Browser session | Live editor | |
| T37 | F18 | Reset restores the demo | Reset demo | Demo source returns and a prediction appears | Matched | Pass | Browser session | `editor/demo_reset.json` | |
| T38 | F11 | Result table completeness | CSV rows | 20 n-gram rows and 1 AST row, 468,931 predictions each | Matched | Pass | `results/evaluation.csv`, `results/ast_evaluation.csv` | Full evaluation | Latency can change if evaluation is rerun |
| T39 | F09 | Accuracy ratios | `correct / predictions` | Equals the stored six-decimal accuracy | Matched for all 21 rows | Pass | Independent recount | Result CSVs | |
| T40 | F12 | Best observed models | Result CSVs | Highest exact match is word n=10; lowest mean edit distance is word n=5 | Matched | Pass | Result CSVs | Full evaluation | Chosen on the test set |

## Data used

- Unit fixtures are written in the test files.
- The restored dataset is documented in `data/sources.md` and `data/processed/split-info.txt`.
- Full evaluation outputs are `results/evaluation.csv`, `results/ast_evaluation.csv`, and `results/letter_character_accuracy.csv`.
- The systematic sample is `results/phase3_sample.jsonl`. It takes token indices divisible by 40 in each file. It is not a random sample and does not replace the full-test metrics.
- Representative AST cursors are in `results/ast_examples.md`.
- Live editor prefixes used on 12 Dec 2026 are listed in `docs/EDITOR_EXPERIENCE.md`.

## Scientific acceptance

The models are accepted as evaluated when the methodology is consistent, the metrics are implemented as defined, every required configuration is reported, and the outputs can be regenerated from the documented commands. A low exact-match rate is an experimental result.
