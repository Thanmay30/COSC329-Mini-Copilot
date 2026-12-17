# Mini-Copilot project notes

Single working notes file for requirements, status, methods, tests, editor checks, and limits. The graded write-up is `report/final_report.pdf`. Development assistance is disclosed in `AI_ASSISTANCE.md`.

## 1. Requirements and status

Individual project scope:

- At least ten documented Python projects and a 70/30 train/test split by whole repository
- Letter and word n-grams for n = 1 through 10, with backoff for unseen contexts
- An AST predictor with recovery for incomplete prefixes
- Exact-match accuracy and mean edit distance for every configuration
- A justified best-model choice and an editor comparison of that model with one other model
- An account of the coding experience and limits

Pair-project items that are out of scope here: five-fold cross-validation, a hybrid model, and five simultaneous suggestions.

Status: the dataset, all 21 scored models, saved model files, unit tests, local editor, and final report are in place. The unit suite has 86 tests and passes when the processed data are present. Without those directories, 85 pass and the dataset test is skipped.

Bug status: no open blocking bugs. Remaining gaps are the known limits in section 6 (add-one does not spell an unseen identifier, letter empty/long tokens, high AST unparsed rate, no validation split), not unfinished required features.

| Requirement | Evidence |
|---|---|
| Ten projects, pinned commits | `data/sources.md`, `scripts/restore_sources.py` |
| 70/30 split by project | 884/364 files (70.83%/29.17%); tokens 412,231 / 468,931 |
| Letter and word n=1-10 | `src/letter_ngram.py`, `src/word_ngram.py`, `results/evaluation.csv` |
| Backoff | Longest seen context, then shorter history |
| AST with recovery | `src/ast_model.py`, `src/syntax_recovery.py`, `results/ast_evaluation.csv` |
| Accuracy and edit distance | Same held-out next-token target for all 21 rows |
| Best model | Word n=10 on exact match (31.1395%) |
| Editor comparison | Word n=10 and letter n=10 in the report |
| Tests | `tests/`, 86 passing with the dataset restored |

## 2. Dataset and evaluation method

Ten public Python repositories are pinned and restored by commit. The prepare step copies `.py` files and keeps each repository entirely in training or entirely in testing. The file split is 884/364. Training has 412,231 kept tokens and testing has 468,931. `rich` is held out and contributes a large share of the test tokens.

The evaluation target is the next kept Python lexical token. Comments, newlines, indentation, and the end marker are dropped. Empty predictions stay in the denominator. Mean edit distance is Levenshtein distance. Letter next-character accuracy is a separate diagnostic and is not compared with complete-token accuracy.

## 3. Architecture

- Shared token positions and metrics feed every model family
- Word n-grams count next tokens after kept-token contexts
- Letter n-grams count next characters and spell one token (cap 80)
- AST counts next tokens under a recovered syntax key from the last 60 lines of the prefix
- `syntax_ok` and `grammar_status` describe a prediction; they do not replace it
- The editor is a local HTTP server with ghost text, Tab accept, Escape dismiss, model switching, and extra choices from names already used in the current source

## 4. Testing

Run:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Coverage includes tokenization, counts, backoff, edit distance, incomplete-prefix recovery, restored-split checks, accuracy consistency with `correct / predictions`, and editor API behavior. Live API and browser checks covered ghost text, switching, Tab, Escape, empty suggestions, reset, and settlement after rapid switching.

## 5. Editor observations

Checked prefixes on the running editor (word / letter / AST when loaded):

- Empty buffer: word often suggests `)`; letter may be empty; AST may suggest `import`
- `for item in `: `value` / `values` / `result`
- `def add(`: all three can suggest `)`
- `if x ==`: word `0` with backoff; letter often empty; AST may suggest a quoted `__main__` token with failed recovery

Personal comparison for the report used word n=10 and letter n=10 on one function. The word model suggested more often. The letter model was better once (`=` after `total +`) and was empty in several places. Neither model reliably used names already defined in the function.

## 6. Known limitations

- Indentation and comments are not predicted
- File share (70.83%/29.17%) and token share (46.78%/53.22%) diverge
- Published tables use the most frequent continuation and backoff. Word probabilities are add-one, with one unseen-word category, and that does not change the winner or spell a new identifier
- Letter n=1 can spell an empty token; letter n=2 can emit long repeated runs
- AST recovery left 304,015 of 468,931 test positions unparsed (64.8315%)
- `syntax_ok` is lexical only and does not prove valid Python
- No separate validation split for choosing n
- No cross-validation and no hybrid model
- Latency depends on the machine that ran evaluation

## 7. Week plan map

The original plan is [`project-plan.md`](project-plan.md). The table is where each planned step ended up.

| Focus | Main paths |
|---|---|
| Dataset and split | `data/sources.md`, `src/prepare_dataset.py` |
| Letter and word n-grams | `src/letter_ngram.py`, `src/word_ngram.py` |
| Evaluation | `src/evaluate_ngrams.py`, `results/evaluation.csv` |
| AST | `src/ast_model.py`, `src/syntax_recovery.py` |
| Editor | `editor/server.py`, `editor/static/` |
| Report and tests | `report/`, `tests/` |
