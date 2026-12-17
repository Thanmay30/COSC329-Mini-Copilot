# COSC 329 Mini-Copilot

**Thanmay Gopal, COSC 329 Learning Analytics, UBC Okanagan, individual project**

Mini-Copilot is a small Python code completion project for COSC 329. It predicts the next kept token from the code already typed, using letter n-grams, word n-grams, and an AST model trained on open-source Python repositories.

The research question is how well those models predict the next Python token, and which one is most useful in a small editor.

The three model families are:

- letter n-grams for orders 1 through 10
- word n-grams for orders 1 through 10
- an AST model that uses recovered syntax features from the current prefix

Repository: https://github.com/Thanmay30/COSC329-Mini-Copilot

## Project status

Completed:

- Ten documented Python projects, pinned commits, and a restore script
- Repository-level train/test split of 884/364 files (70.83%/29.17%)
- Letter and word n-gram models for n = 1 through 10
- Longest-seen-context backoff for unseen contexts
- AST prediction with recovery for incomplete prefixes
- Exact-match accuracy and mean Levenshtein distance for all 21 configurations
- Saved models, result tables, and figures
- Local editor with model switching, comparison, ghost text, Tab acceptance, Escape dismissal, and extra choices from names already used in the current source
- Unit tests and recorded live checks
- Personal editor reflection for word n=10 and letter n=10 in report section 8

Bug status: no open blocking bugs. The unit suite has 86 tests and passes when the processed dataset is present. Without `data/processed/`, 85 pass and the dataset test is skipped. Remaining issues are known model and dataset limits (word add-one smoothing does not spell unseen identifiers, letter empty/long tokens, frequent AST unparsed prefixes, no validation split). Those are listed under Known limitations below and in `docs/PROJECT_NOTES.md`.

## Requirements

- Python 3.12
- Git, used by the restore script
- macOS or Linux
- Internet access to restore the ten source repositories
- Enough disk space for the source trees and the trained models. The local trained n-gram files are about 110 MB together.

Pinned dependencies are in `requirements.txt`: `rapidfuzz==3.14.6` and `matplotlib==3.11.2`. The running parser uses the Python standard library. `rapidfuzz` is used by the edit-distance test. `matplotlib` is used to draw the result figures.

## Quick start

If the trained models are already present in `models/`, start the editor without retraining:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python editor/server.py
```

Open http://127.0.0.1:8765.

The trained model files are included under `models/`. A fresh clone still does not include the downloaded source trees. Restore those sources only when the split or the models need to be rebuilt.

## Full reproduction

From the repository root:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/restore_sources.py
.venv/bin/python src/prepare_dataset.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.run_ngram_training
.venv/bin/python -m src.evaluate_ngrams
.venv/bin/python -u -m src.ast_model
.venv/bin/python scripts/plot_model_comparison.py
.venv/bin/python editor/server.py
```

`scripts/restore_sources.py` checks out the commits listed in `data/sources.md`. It refuses to overwrite local edits. `src/prepare_dataset.py` writes `data/processed/train` and `data/processed/test`.

Training writes:

- `models/word_ngrams.pkl`
- `models/letter_ngrams.pkl`
- `models/ast_model.pkl`

`models/manifest.json` is written by `.venv/bin/python -m src.evaluate_ngrams`. The editor needs that file to load the word and letter models. The AST file is loaded when `models/ast_model.pkl` exists.

Evaluation writes `results/evaluation.csv`, `results/letter_character_accuracy.csv`, `results/ast_evaluation.csv`, and the figures in `results/figures/`.

Full n-gram evaluation and AST training take several minutes. Do not retrain merely to open the editor when the model files already exist.

## Plan and where each part lives

The original week-by-week plan is [`docs/project-plan.md`](docs/project-plan.md). The finished work maps to those weeks as follows. More detail is in `docs/PROJECT_NOTES.md`.

| Plan step | Where it is |
| --- | --- |
| Week 8: ten Python projects, documented sources, and a 70/30 split | `data/sources.md`, `scripts/restore_sources.py`, `src/prepare_dataset.py` |
| Week 9: letter and word n-grams for n=1 through 10, with backoff | `src/letter_ngram.py`, `src/word_ngram.py`, `src/run_ngram_training.py` |
| Week 11: accuracy and edit distance for every n | `src/evaluate_ngrams.py`, `src/metrics.py`, `results/evaluation.csv` |
| Week 12: AST model with recovery for incomplete code | `src/ast_model.py`, `src/syntax_recovery.py`, `results/ast_evaluation.csv` |
| Week 12: editor with the best model and one other model | `editor/server.py`, `editor/static/` |
| Week 13: tables, figures, and the model comparison | `results/figures/`, `report/final_report.md` |
| Week 14: tests, documentation, and the submission report | `tests/`, `docs/PROJECT_NOTES.md`, `FINAL_SUBMISSION/` |

## File structure

```text
README.md project overview, setup, and demonstration
requirements.txt Python dependencies
data/sources.md dataset URLs, licenses, and commits
data/README.md dataset layout and restore notes
data/processed/split-info.txt recorded file counts for the split
scripts/restore_sources.py restores the ten pinned repositories
scripts/plot_model_comparison.py draws comparison and coverage figures
src/prepare_dataset.py copies Python files into the train/test split
src/word_ngram.py word n-gram counts, backoff, and prediction
src/letter_ngram.py letter n-gram counts and character prediction
src/token_complete.py turns character predictions into one token
src/local_names.py extra choices from names already used in the current source
src/run_ngram_training.py trains and saves the n-gram models
src/evaluate_ngrams.py scores letter and word models
src/ast_model.py trains, saves, and scores the AST model
src/syntax_recovery.py recovers a syntax slot from an incomplete prefix
src/examples.py shared token positions for evaluation
src/metrics.py Levenshtein edit distance
src/predictor.py shared prediction and suggestion interface
src/model_store.py saves and loads predictors for the editor
editor/server.py local editor server and prediction API
editor/static/ editor page, styles, and browser behavior
models/ trained word, letter, and AST files used by the editor
results/evaluation.csv letter and word results for every n
results/ast_evaluation.csv AST result
results/figures/ accuracy, edit distance, coverage, comparison, backoff, recovery
results/representative_predictions.md example live and held-out predictions
tests/ unit, metric, recovery, dataset, and editor tests
docs/project-plan.md original week-by-week plan
docs/PROJECT_NOTES.md requirements, methods, tests, editor notes, and limits
docs/AI_ASSISTANCE.md assistance disclosure
docs/screenshots/ extra editor checks that are not the report figures
report/README.md describes the report sources and PDF copies
report/final_report.md final project report
report/final_report.html printable source for the PDF
report/final_report.pdf printable report
report/Thanmay_Gopal_COSC329_Final_Report.pdf named copy of the report PDF
FINAL_SUBMISSION/Thanmay_Gopal_COSC329_Final_Report.pdf upload copy of the report PDF
FINAL_SUBMISSION/submission_info.txt submission note and start commands
presentation/ slides and demonstration notes from the presentation stage
```

## Main feature demonstration

1. Start the editor and open http://127.0.0.1:8765.
2. Clear the buffer and type `def add(`. The word model shows ghost text `)`. The comparison strip shows `)` from word, letter, and AST. This matches Figure 1 in the report.
3. Clear the buffer and type `for item in ` with the trailing space. The word model shows `value`. The comparison strip shows `value`, `values`, and `result`. This matches Figure 2 in the report.
4. Switch the picker to `letter-ngram-n10`. The ghost text changes to `values`.
5. Click inside the editor textarea so it is focused (not the model picker), then press Tab. The editor inserts only the suggestion. The Suggestions list also shows names already used in the current source. Alt+1 through Alt+4 inserts one of those choices only after the latest refresh finishes, and never inside a string or comment.
6. Type `for item in ` again, wait for the suggestion, and press Escape. The ghost text disappears and the code stays the same.
7. Type `if x ==` with no trailing space. The word model suggests `0` and the inspector shows backoff. The letter model can return an empty suggestion, which the comparison strip shows as `(empty)`.
8. Switch to `ast-syntax`. The inspector shows the AST slot in the notes and the grammar recovery status. A lexical `true` is not the same as a successful grammar recovery.
9. Use Reset demo to restore the starter source.

An empty buffer usually suggests `)` from the word model; that is expected unigram behavior, not a crash. Screenshots used in the report are `report/assets/editor-def-add.png` and `report/assets/editor-running-example.png`. Extra browser checks are in `docs/screenshots/`.

## Results

All 21 configurations were scored on the same 468,931 held-out tokens.

- Highest observed exact-match accuracy: word n=10, 0.311395, or 31.1395%, with 146,023 correct predictions.
- Lowest mean edit distance: word n=5, 4.661888.
- Best letter complete-token accuracy: letter n=10, 0.243861.
- AST accuracy: 0.228238, mean edit distance 4.836707.
- Word n=10 improved on word n=5 by about 0.56 percentage points.
- Letter n=1 complete-token accuracy is 0 because the model spells an empty token when the most common next character is whitespace.
- AST recovery left 304,015 positions unparsed, 64.8315% of the test positions.

The full tables are in `results/evaluation.csv` and `results/ast_evaluation.csv`. The next-character diagnostic is in `results/letter_character_accuracy.csv` and is not comparable with complete-token accuracy. Letter n=10 next-character accuracy is 0.627068.

## Testing

```bash
.venv/bin/python -m unittest discover -s tests -v
```

With `data/processed/train` and `data/processed/test` restored, the suite is 86 tests, all passing, none skipped. A fresh clone does not include those directories. The same command then passes 85 tests and skips `test_restored_split_keeps_projects_apart`.

The test cases, expected behavior, data, and criteria are summarized in `docs/PROJECT_NOTES.md`.

## Known limitations

- The file split is 884 training files and 364 testing files (70.83% / 29.17%). The token split is not the same: training has 412,231 kept tokens and testing has 468,931, and rich is a large part of the test set.
- Backoff handles unseen contexts.
- Published accuracy tables use the most frequent continuation, with backoff. The word model reports an add-one probability for that token, including one unseen-word category. The extra count does not change the winner, and it does not spell an identifier that never occurred in training.
- Letter models can emit empty or overly long tokens.
- AST recovery often fails on incomplete editor prefixes.
- `syntax_ok` checks that the prediction is the next lexical token, but it does not prove that the resulting code is valid Python.
- The editor does not complete text inside strings or comments.
- The best n was observed on the test set. There is no separate validation split.

## Dataset sources

See `data/sources.md` for the ten repositories, licenses, and commits.

## Final report

The report is `report/final_report.md`, with a PDF copy at `report/final_report.pdf`. The same PDF is also saved as `report/Thanmay_Gopal_COSC329_Final_Report.pdf`. The upload copy is `FINAL_SUBMISSION/Thanmay_Gopal_COSC329_Final_Report.pdf`, and the accompanying note is `FINAL_SUBMISSION/submission_info.txt`. `report/README.md` describes these report files and the personal editor comparison.

## AI assistance

Development assistance is disclosed in `docs/AI_ASSISTANCE.md`.
