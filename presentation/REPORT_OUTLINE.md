# Final report outline

Course prompt sections, in order. Status comes from `docs/IMPLEMENTATION_STATUS.md` audited on 1 December 2026, checked again against the files on disk while this outline was written.

**Done** means the facts for that section are already verified, so the prose can be written without waiting. **Pending** means a required artifact is still missing. Do not finish a Pending section by copying Week 9 letter scores into the token table.

`results/evaluation.csv`, `results/ast_evaluation.csv`, and `results/figures/accuracy_vs_n.png` were not on disk. No best model is selected. No editor session has been written up.

## 1. Introduction and motivation

**Status: Done**

Write from `README.md` and `docs/PROJECT_REQUIREMENTS.md`.

- Individual option. Student: Thanmay Gopal. Course: COSC 329 Learning Analytics, UBC Okanagan.
- Task: predict the next Python token from a prefix. No large language model in the prediction path.
- Three families were required: letter n-grams, word n-grams, and an AST model.
- Five-fold cross-validation, a hybrid model, and five suggestions at once are out of scope.
- Video: 2 December 2026, 2:00 PM. Code and report: 13 December 2026, 11:59 PM.

The report file itself is not written yet. The facts for this section are.

## 2. Related concepts from the course

**Status: Pending**

No course-concept section was in the audit. Do not add papers or lecture titles that are not in the repo.

Material that is already in the code and in `docs/KNOWN_LIMITATIONS.md`, once you write the section:

- Count-based n-grams.
- Longest-context backoff. Add-k smoothing is not a second system, because it would not change the argmax when the winning token has a positive count.
- Levenshtein edit distance, including zeros for exact matches.
- A repository-level held-out split, so train and test do not share a project.

Leave this section short until those points are tied to the comparable table. That table is still missing.

## 3. Dataset and preprocessing

**Status: Done**

Verified in the status audit. Sources: `data/sources.md`, `data/processed/split-info.txt`, `docs/EXPERIMENT_METHODOLOGY.md`.

- 10 repositories: requests (Apache-2.0), flask (BSD-3-Clause), click (BSD-3-Clause), rich (MIT), typer (MIT), httpx (BSD-3-Clause), attrs (MIT), schedule (MIT), python-dotenv (BSD-3-Clause), alive-progress (MIT). URLs are in `data/sources.md`.
- Train: requests, flask, typer, attrs, schedule, python-dotenv, alive-progress.
- Test: click, rich, httpx.
- 1,248 Python files. 884 train (70.83%). 364 test (29.17%). Split by repository.
- Train about 2.99 MB. Test about 3.32 MB because rich is in the test set. Do not call the bytes 70/30.
- Cross-split byte-identical files are empty `__init__.py` files and one empty script.
- Training logs: 756 non-empty token sequences and 758 non-empty character sequences out of 884 files. The gap is empty files and comment-only files. `results/week9-training.txt` reports zero tokenizer failures.
- Kept tokens drop the encoding marker, comments, newlines, indentation, and the end marker.

Per-project file counts are in `data/processed/split-info.txt` if the report needs them. They are not required to state the split.

## 4. Letter n-gram methodology

**Status: Done**

`src/letter_ngram.py` implements n = 1..10 with longest-context backoff. `tests/test_ngrams.py` had 6 tests passed at the audit.

Write the method: character context, backoff to the unigram, then `complete_token` spells one token. A right next character is not the primary score. Character accuracy goes to a separate diagnostic file when that file exists.

Do not put token accuracy here. Those cells are pending. See section 8.

Full-data backoff rate: not reported.

## 5. Word n-gram methodology

**Status: Done**

`src/word_ngram.py` implements n = 1..10 with the same backoff. The preliminary Week 9 run scored next-token accuracy. It was not repeated in the audit.

You may cite, labeled preliminary and not as the final comparison:

- Word token accuracy at n=10: 0.3114.
- Word mean edit distance at n=5: 4.6619.

The Week 9 word curve was already flat after n=5. Do not assume the largest n wins.

Models were not saved at audit time. Say that if it is still true when you submit.

## 6. AST prediction methodology

**Status: Scored**

`src/ast_model.py` and `src/syntax_recovery.py` train on prefixes only. The parser is the standard-library `ast` module. Tree-sitter is not on the running path.

- Same next-token target as the n-gram models.
- Context is the last 60 lines. The model does not parse the rest of the file.
- Recovery drops a trailing partial name, closes unclosed brackets, and appends a newline and `pass` after a trailing colon. If parsing still fails, the slot is `unparsed` and a prediction is still returned. That happened on 64.9% of test cursors.
- `syntax_ok` is a measurement. It does not replace the argmax.

From `results/ast_evaluation.csv`, on 468,931 tokens: accuracy 0.227825, mean edit distance 4.831043, coverage 1, backoff rate 0.253378, mean latency 2.026797 ms, skipped files 0.

## 7. Experimental design

**Status: Done**

The protocol is written in `docs/EXPERIMENT_METHODOLOGY.md`. The run that applies it to all 21 rows is not done; that gap is section 8, not a second design.

- Primary question: next kept Python token at a boundary in a held-out file.
- The model sees `text[:start]` only.
- Accuracy = exact matches / predictions. Mean edit distance = mean Levenshtein, zeros included. Coverage = non-empty predictions / predictions. Backoff rate = predictions whose matched context was shorter than the context available, divided by predictions.
- Empty and failed predictions stay in the denominator.
- Same test files and the same positions for letter, word, and AST.
- Do not tune a threshold on the test set.
- Edit distance must stay `src.metrics.levenshtein`.

## 8. Evaluation results

**Status: Scored for all 21 rows**

Same 468,931 test tokens. Zero files skipped. Charts: `results/figures/accuracy_vs_n.png` and `results/figures/edit_distance_vs_n.png` (letter token and word token only).

| Model | Token accuracy | Mean edit distance |
| --- | ---: | ---: |
| Letter n=10 | 0.243861 | 6.229450 |
| Word n=5 | 0.305798 | 4.661888 |
| Word n=10 | 0.311395 | 4.692678 |
| AST | 0.227825 | 4.831043 |

Best exact match: word n=10. Best edit distance: word n=5. Letter n=1 accuracy is 0 and coverage is 0. Word n=10 backoff rate is 0.941173. AST backoff rate is 0.253378. Full rows are in `results/evaluation.csv` and `results/ast_evaluation.csv`.

Week 9 may appear only in a clearly labeled preliminary paragraph: word n=10 token accuracy 0.3114, word n=5 mean edit distance 4.6619, letter n=10 character accuracy 0.6271. State that 0.6271 is character accuracy and must not be compared with word-token accuracy.

Do not copy the Week 9 letter "word accuracy" column into this section or onto a chart. That column used whitespace-separated words. It is a different target.

When the CSVs exist, the columns to read are:

`family, n, target, predictions, correct, accuracy, mean_edit_distance, coverage, backoff_rate, mean_latency_ms, skipped_files`

Primary rows use `target=python-token`. Pick the best model by exact token accuracy, and report mean edit distance beside it. If two models are close, say so, and say which one is more useful in the editor. That editor note is also pending.

## 9. Editor experience and model comparison

**Status: Pending**

Status label: Missing. `docs/EDITOR_EXPERIENCE.md` does not exist. Do not claim a coding session.

When a session has actually been typed, the note needs one success, one disagreement between models, one failure, and one incomplete-code case, with the prefixes and the tokens the server returned.

Planned behaviour, which is not a result: Tab inserts `insert_text`, Escape clears ghost text, the picker lists models in the manifest, and a comparison strip calls the compare endpoint. Suggestions inside a string or a comment are out of scope. A prediction that does not continue the characters already typed is shown and not inserted.

Until then, write: "No editor session has been recorded."

## 10. Limitations

**Status: Done**

`docs/KNOWN_LIMITATIONS.md` is the source. These were limits at the audit. Keep them even if a later change softens one, and say what changed.

- Indentation and comments are not predicted.
- Byte balance is not 70/30, because rich is in the test set. The file split keeps repositories apart.
- Backoff uses the longest seen context and does not discount counts.
- Letter n=1 has almost no token signal.
- Spelled tokens are capped at 80 characters. The cap is fixed. It is not the length of the true token.
- Python 3.12 splits f-strings into several tokens. The character model still sees raw characters.
- The editor, once it exists, does not suggest inside a string or a comment. That sentence is a design limit until a session shows it.
- The AST window is the last 60 lines.
- No cross-validation and no hybrid model.
- Week 9 letter "word accuracy" is not comparable to word-model accuracy.

Also say, because the status audit found it: the AST model and the editor were not finished, models were not saved, and there is no comparable chart yet. Update those three sentences if they become false before 13 December, and point at the file that shows it.

## 11. Future improvements

**Status: Pending**

The next-work list in the status doc is the draft. Do not add a hybrid model or five-fold cross-validation ahead of this list.

1. Retrain, save, and score all 20 n-gram settings on the shared token target. Check the word rows against Week 9.
2. Implement and score the AST model on those same positions.
3. Load two saved models in the editor and write the coding notes.
4. Draw the charts from the new CSV, then fill section 8 and choose a best model.

Anything beyond that waits until those four are done.

## 12. References and development acknowledgements

**Status: Pending**

The repository list is ready. The acknowledgement is not finished, because other work was still in progress on 1 December 2026. Update it before submission so it matches what actually landed.

References to include, from `data/sources.md`:

1. requests — https://github.com/psf/requests — Apache-2.0
2. flask — https://github.com/pallets/flask — BSD-3-Clause
3. click — https://github.com/pallets/click — BSD-3-Clause
4. rich — https://github.com/Textualize/rich — MIT
5. typer — https://github.com/fastapi/typer — MIT
6. httpx — https://github.com/encode/httpx — BSD-3-Clause
7. attrs — https://github.com/python-attrs/attrs — MIT
8. schedule — https://github.com/dbader/schedule — MIT
9. python-dotenv — https://github.com/theskumar/python-dotenv — BSD-3-Clause
10. alive-progress — https://github.com/rsalmei/alive-progress — MIT

Acknowledgement source: `docs/AI_ASSISTANCE.md`. After the Week 9 n-gram work, further work in this repository on 1 December 2026 used AI coding tools. Thanmay Gopal set the requirements, the repository location, and the decision to split the work by file ownership. Numbers in `results/` come from the project scripts. Do not replace Week 9 figures with estimates. Add any later assistance the same way, in enough detail that a reader can see what was directed and what was generated.
