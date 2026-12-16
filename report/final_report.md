# Mini-Copilot: Comparing Statistical and Syntax-Based Models for Python Code Prediction

**Thanmay Gopal**

COSC 329 Learning Analytics

University of British Columbia Okanagan

Individual project

December 2026

## 1. Introduction

Code completion is useful because a programmer often knows the next construct before finishing every character. This project builds a small Python assistant that predicts the next kept token from the code already typed. It is not a replacement for GitHub Copilot. The predictions come from counts learned on a small set of open-source repositories.

The project compares three families required by the assignment. Letter n-grams predict the next character and then spell one token. Word n-grams predict the next Python token from the previous tokens. The AST model predicts the next token from syntax features recovered from the current prefix. These methods were chosen because they can be trained on a small dataset, inspected, and compared with the same targets.

The research question is: how effectively can character-level, token-level, and syntax-based statistical models predict the next Python token, and which approach is most useful in an interactive editor? On this test set, word n=10 had the highest exact-match accuracy (31.1395%).

Each model is judged by exact-match accuracy, edit distance, coverage, and backoff on the same held-out tokens.

## 2. Project objectives and features

The individual option needs ten documented projects, a 70/30 split, letter and word n-grams for n = 1 through 10, an AST predictor with incomplete-code recovery, accuracy and edit distance for every configuration, a justified best model, and an editor comparison of that model with one other model.

Pipeline: restore sources → repository-disjoint split → train letter, word, and AST models → score the same held-out tokens → load the saved models in a local browser editor.

Pair-only items (5-fold CV, hybrid model, top-5 suggestions) are out of scope here.

## 3. Dataset

Python was chosen because the project is written in Python and the standard library can tokenize and parse it. Ten public repositories are used. URLs, licenses, and pinned commits are in `data/sources.md`. Table 1 summarizes the split roles.

| Folder | Project | Role |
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

A restore step checks out those pinned commits. A prepare step copies `.py` files and keeps each repository entirely in training or entirely in testing. The split is the seven-versus-three project assignment whose file count is closest to 70%.

The restored split contains 1,248 Python files: 884 training files (70.83%) and 364 testing files (29.17%). The kept-token counts are 412,231 in training (46.78%) and 468,931 in testing (53.22%). The test side has more tokens because the repositories differ in size, and `rich` is held out.

A recount confirmed those file and token counts, zero skipped files, and no overlapping project folders. One file hash is shared across the split, and the shared files are empty. That check does not rule out near-duplicates.

The dataset is small and library-oriented. Repository-specific names do not transfer cleanly to another project. Files with no kept tokens still count in the file split: 128 training files and 10 testing files contribute zero tokens. Of those, 126 training files are zero-byte files; the rest tokenize but yield no kept tokens after comments and indentation are dropped.

## 4. Methodology

### 4.1 Word n-gram model

A word here is a kept Python token: a name, number, string, operator, or similar lexical item. Comments, newlines, indentation, and the end marker are dropped.

For order n, the model counts the next token after each observed context of length 0 through n-1. An order-n model therefore uses at most n-1 previous tokens. The predicted token is the most frequent continuation of the longest context that was seen. Ties go to the higher count, then to the lexicographically greater token.

The probability shown for a prediction is the winning count divided by the total count at the matched context. It is an empirical frequency, not a calibrated confidence.

If the longer context was never seen, the model backs off to a shorter context and finally to the unigram. Backoff is the smoothing used for unseen histories. For unseen words, the code also implements Laplace add-k probability mass for a reserved novel outcome (`src.word_ngram.add_k_probability` and `unseen_token_add_k_probability`). Published Table 2 still reports MLE argmax with backoff, because add-k does not change the winner among tokens that already have counts. A token that never appeared in training still cannot become an exact-match hit.

Example: after `for item in`, an order-10 word model may match a shorter history such as the tokens ending in `in`, then choose the most common next token from that table.

### 4.2 Letter n-gram model

The letter model counts the next character, including spaces and newlines. It then generates characters until a token boundary. Generation stops at whitespace outside a string, at a tokenizer boundary, or at 80 characters. The true token length is never given to the model.

Complete-token evaluation lets the letter model be compared with the word model on the same target. Next-character accuracy is kept as a separate diagnostic. A correct next character is not the same event as a correctly spelled token.

Letter probabilities describe the first generated character only. They should not be compared directly with a word model's complete-token probability.

### 4.3 AST model

An abstract syntax tree represents the grammatical structure of a program. The AST model counts the next token under a syntax key built only from the prefix.

The syntax key uses five features together:

1. recovered AST slot (`FunctionDef`, `Call`, `If`, `For`, `unparsed`, …)
2. last keyword in the prefix
3. innermost unclosed bracket
4. whether the prefix ends at a dot
5. previous kept token

Prediction backs off from the full key to the key without the previous token, then to the previous token, then to the unigram. Ties use the same rule as the word model: higher count, then lexicographically greater token.

Recovery is separate from the later candidate checks. Recovery uses the last 60 lines of the prefix: drop a trailing partial name, keep a completed keyword, close unclosed brackets, add indented `pass` after a trailing colon, then `ast.parse`. If that fails, leading lines are dropped and the parse is tried again. If recovery still fails, the slot is `unparsed` and a prediction is still returned from the remaining features.

After a token is chosen, two diagnostics describe it without replacing it. `syntax_ok` is true when the tokenizer sees the proposed text as the next lexical token, but that does not prove the resulting code is valid Python. `grammar_status` then tries to recover and parse the prefix plus the proposed token (`no_prediction`, `not_a_lexical_token`, `recovery_parse_failed`, `recovery_parse_succeeded`).

Example: `values = [1, 2` recovers as a `List`. Adding `]` succeeds recovery. Adding `)` fails recovery. `for item in ` currently remains `unparsed`, so a later suggestion on that prefix can be a lexical token even when recovery fails.

### 4.4 Training process

Training reads only the processed training split. Word training tokenizes each file into one sequence. Letter training uses the raw file text. The order-10 tables contain the shorter contexts, so the smaller orders are slices of those tables.

The AST trainer walks each training file, takes the prefix before each kept token, recovers the syntax key, and counts the token that actually followed. Counts are compacted to the winning token, its count, and the bucket total, then saved as trained model files for the editor to load. The editor loads those files and does not train at startup.

### 4.5 Evaluation methodology

Evaluation uses complete test files to find the true next token. The model sees only the text before that token. Future tokens are not part of the prediction input.

Exact-match accuracy is the number of correctly predicted target tokens divided by the number of evaluated target tokens. An empty prediction stays in the denominator and counts as incorrect.

Levenshtein distance counts insertions, deletions, and substitutions, each with cost 1. Identical strings have distance 0. `value` and `values` have distance 1. An empty prediction has distance equal to the target length. Mean edit distance is the average over the same targets used for accuracy, including exact matches and empty predictions. It is not normalized by token length.

Coverage is the share of nonempty predictions. Backoff rate is the share of predictions whose matched context was shorter than the context available. For the AST model, the unparsed rate is the share of positions whose recovered slot was `unparsed`.

## 5. Implementation

The dataset pipeline, trainers, and evaluators are separate from a local browser editor. The editor is a local HTTP server with a static page that calls prediction and comparison endpoints.

The page sends the current source and insertion point to the predict endpoint for the selected model and to the compare endpoint for every loaded model. Ghost text shows only the continuation that has not already been typed. The inspector shows the full token, probability, matched context, backoff, latency, and, for the AST model, the lexical flag and grammar status.

Tab inserts the ghost text. Escape hides it and leaves the code unchanged. A prediction that does not continue the characters already typed is shown in the inspector and is not inserted. Older responses are ignored when a newer request has already been made.

Missing model files and invalid requests return errors instead of invented predictions.

![Editor after typing def add( with ghost closing paren](assets/editor-def-add.png)

Figure 1. Live editor after typing `def add(`. The gray `)` is ghost text from the word model (not yet accepted). The comparison strip shows `)` from word, letter, and AST.

![Editor running on for item in with word, letter, and AST suggestions](assets/editor-running-example.png)

Figure 2. Live editor after typing `for item in `. The gray `value` is ghost text from the word model. The comparison strip shows `value` (word), `values` (letter), and `result` (AST).

## 6. Experimental results

Table 2 reports every required configuration. Every row uses 468,931 held-out token positions.

| Model | n | Predictions | Correct | Accuracy | Mean edit distance | Coverage | Backoff rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| word | 1 | 468931 | 37266 | 0.079470 | 4.922065 | 1.000000 | 0.000000 |
| word | 2 | 468931 | 86726 | 0.184944 | 4.837639 | 1.000000 | 0.153502 |
| word | 3 | 468931 | 127436 | 0.271759 | 4.749741 | 1.000000 | 0.365977 |
| word | 4 | 468931 | 135714 | 0.289411 | 4.710714 | 1.000000 | 0.559850 |
| word | 5 | 468931 | 143398 | 0.305798 | 4.661888 | 1.000000 | 0.723200 |
| word | 6 | 468931 | 144844 | 0.308881 | 4.685169 | 1.000000 | 0.821112 |
| word | 7 | 468931 | 145245 | 0.309736 | 4.702502 | 1.000000 | 0.886007 |
| word | 8 | 468931 | 145630 | 0.310557 | 4.700724 | 1.000000 | 0.913712 |
| word | 9 | 468931 | 145901 | 0.311135 | 4.696454 | 1.000000 | 0.930794 |
| word | 10 | 468931 | 146023 | 0.311395 | 4.692678 | 1.000000 | 0.941173 |
| letter | 1 | 468931 | 0 | 0.000000 | 5.003879 | 0.000000 | 0.000000 |
| letter | 2 | 468931 | 8876 | 0.018928 | 23.859348 | 0.427304 | 0.000004 |
| letter | 3 | 468931 | 34419 | 0.073399 | 9.064694 | 0.722799 | 0.019512 |
| letter | 4 | 468931 | 61662 | 0.131495 | 12.082481 | 0.742557 | 0.048745 |
| letter | 5 | 468931 | 76913 | 0.164018 | 6.311632 | 0.745238 | 0.102665 |
| letter | 6 | 468931 | 85477 | 0.182281 | 7.039385 | 0.748893 | 0.184982 |
| letter | 7 | 468931 | 96702 | 0.206218 | 6.912836 | 0.761752 | 0.255728 |
| letter | 8 | 468931 | 103051 | 0.219757 | 6.733202 | 0.774093 | 0.322653 |
| letter | 9 | 468931 | 109786 | 0.234120 | 6.608100 | 0.781895 | 0.390588 |
| letter | 10 | 468931 | 114354 | 0.243861 | 6.229450 | 0.789528 | 0.445477 |
| AST | | 468931 | 107028 | 0.228238 | 4.836707 | 1.000000 | 0.253378 |

The AST row also records 304,015 unparsed positions, a rate of 0.648315.

![Exact-token accuracy versus n](assets/accuracy_vs_n.png)

Figure 3. Complete-token accuracy against n. Word accuracy rises quickly and then flattens. Letter accuracy stays lower and continues to rise through n=10.

![Mean edit distance versus n](assets/edit_distance_vs_n.png)

Figure 4. Mean Levenshtein distance against n. Letter n=2 is much higher than the other orders. Word distances stay near 4.7 to 4.9.

![Comparison of selected models](assets/model_comparison.png)

Figure 5. Letter n=10, word n=5, word n=10, and the AST model on the same held-out targets.

![Prediction coverage versus n](assets/coverage_vs_n.png)

Figure 6. Coverage is the share of nonempty predictions. Word coverage stays at 1. Letter coverage starts at 0 for n=1 and reaches about 0.79 at n=10.

![Backoff rate versus n](assets/backoff_vs_n.png)

Figure 7. Backoff becomes more common as n grows, especially for the word models.

![AST parsed and unparsed positions](assets/ast_recovery.png)

Figure 8. On the full test set, 164,916 positions recovered a slot and 304,015 remained unparsed.

The highest observed exact-match accuracy is word n=10 at 31.1395%. The lowest mean edit distance is word n=5 at 4.661888. Word n=10 is 0.56 percentage points above word n=5. Letter n=10 reaches 24.3861%. The AST model reaches 22.8238%, below letter n=10 at 24.3861% and below the stronger word models.

Letter n=1 has zero complete-token accuracy and zero coverage. Letter n=2 has mean edit distance 23.859348, much larger than the neighboring orders.

The next-character diagnostic is separate. Letter n=10 next-character accuracy is 0.627068. That number measures the next character, not the completed token.

## 7. Testing and validation

Criteria: unit assertions must pass; restored-split counts must match `data/processed/split-info.txt`; stored accuracy must equal `correct / predictions`; live API prefixes in Section 8 must match the loaded models.

The suite in `tests/` covers tokenization, counts, backoff, add-k mass for unseen tokens, edit distance, recovery, editor API behavior, string/comment quiet mode, and restored-split separation. After `scripts/restore_sources.py` and `src/prepare_dataset.py`, the suite has 83 tests and passes. Quick start can skip restore when `models/` already contains the shipped pickles; rebuild still needs the source trees.

Live checks used the real server. Tab acceptance requires the editor textarea to be focused (not the model picker). Alternatives clear while a refresh is pending so an old Alt+1 choice cannot insert a stale suffix. Passing unit tests does not establish predictive accuracy; accuracy is the measured experimental result in Table 2.

## 8. Interactive editor experience

I compared word n=10 and letter n=10 while writing one summing function in the local editor. Exact prefixes below use a trailing space where it matters.

After `for item ` (space), both models suggested `in`. After typing `i`, Tab inserted only the missing `n`. After `total +`, the letter model suggested `=` (useful for `+=`) while the word model suggested `1`. After `return ` (space), both models suggested `self` even though the name I needed was `total`.

The ghost text always comes from the selected model. The Suggestions list can also show names already used in the current source (for example `total` as a used-name choice). That list is separate from the ghost text, so accepting the main suggestion still inserted `self` unless I picked the local name instead.

I prefer the word model for everyday typing because it suggested more often and it has higher held-out exact-match accuracy (0.311395 vs 0.243861 for letter n=10). The letter model was quieter and sometimes empty, but it won on the `+=` case. Exact-match scores do not measure whether a suggestion fits the names already defined in the function.

## 9. Discussion

### Why word n-grams perform better

A Python token is already a meaningful unit: a keyword, identifier, operator, or punctuation mark. Predicting that unit directly matches the evaluation target. A letter model has to spell the same unit one character at a time, so one wrong character can spoil the whole token. The measured results fit that difference. Word accuracy is higher than letter complete-token accuracy at every order, and word coverage stays complete.

This explanation is consistent with the results. The experiment does not isolate every cause, because the two families also differ in context definition and generation.

### Increasing n and diminishing returns

Longer context can identify a more specific continuation, which helps most at low orders. Word accuracy rises from 7.9470% at n=1 to 27.1759% at n=3 and 30.5798% at n=5. After that the gain is small: word n=10 is only 0.56 percentage points above word n=5.

Long exact contexts are rarer in a small corpus. The word n=10 backoff rate is 94.1173%, so the highest-order model often answers from a shorter matched context. Increasing n further would add sparsity without much extra exact-match accuracy.

### Accuracy versus edit distance

Word n=10 has the most exact matches. Word n=5 has the lowest mean edit distance. A prediction can miss the exact token and still be close in characters, or it can miss by a larger string. Exact-match accuracy rewards only identical tokens. Mean edit distance also records how far a wrong or empty guess is from the target. The two metrics therefore describe different strengths. For this editor, exact next-token matches are the main usefulness measure, and the edit-distance difference between word n=5 and word n=10 is small.

### Unexpected letter-model behavior

Letter n=1 has zero complete-token accuracy because its most common next character is a space. The saved unigram space count is 732,756 of 2,986,565 characters. Token completion stops when the first generated character is whitespace, so the spelled token is empty. Empty predictions stay in the denominator, which produces accuracy 0 and coverage 0. A small regression test reproduces the same stopping rule.

Letter n=2 can continue a short repeated pair. The systematic sample records guesses such as long runs of `er`, some reaching the 80-character cap. Those long wrong strings produce the unusually large mean edit distance of 23.859348. Higher orders use more context, generate fewer runaway strings, and improve complete-token accuracy. Some letter predictions remain empty, including the live letter suggestion for `if x ==`.

### AST performance

Syntax features could help because the next token often depends on the surrounding construct. On the full test set, AST exact-match accuracy is 0.228238, below word n=10 at 0.311395.

Recovery failure and AST feature backoff are different events. Recovery left 304,015 of 468,931 positions unparsed (64.8315%). Separately, the AST backoff rate is 0.253378, which counts shorter feature keys, not failed parses.

On the systematic sample of 11,897 positions, recovered prefixes had AST accuracy 0.240155 and word n=10 accuracy 0.250398 on those same recovered rows. Unparsed prefixes had AST accuracy 0.183635 and word n=10 accuracy 0.307702. Word n=10 still leads AST when both are scored on the recovered subset alone, so the gap is not only from comparing recovered AST rows to the full-test word score. Sparse keys, the 60-line window, and heuristic recovery remain plausible limits. These figures show an association; they do not prove how much a different parser would help.

A claim that n above 10 would keep helping is only a hypothesis here. The word backoff rate is already 94.1173% at n=10, so longer exact contexts are rarely used.

### Model coverage

Coverage is not accuracy. The word models and the AST model produced a token for every evaluated position, and many of those tokens were wrong. The letter models sometimes produced nothing. An empty suggestion can be preferable when the model has no token to offer, as on the live letter prediction for `if x ==`. A wrong nonempty suggestion can interrupt coding if it is accepted without reading it. The editor reduces that risk by inserting only a continuation that matches the partial token, and by requiring Tab.

### Experimental setup limitations

Ten repositories are a small sample of Python code. The repositories differ in size, so the file share (70.83%/29.17%) and the token share (46.78%/53.22%) diverge. Held-out projects contain names that training never saw. Some files are empty, generated, or repetitive. The best n was read from the test results because there was no separate validation set. Exact-token accuracy ignores useful near misses except through the separate edit-distance metric. The personal coding notes in section 8 come from comparing word n=10 and letter n=10 on the same function. That comparison is one person's use of the editor. It is not a larger user study.

### Practical interpretation

Word n=10 is the default for the editor because it has the highest exact-match accuracy and complete coverage. Word n=5 is close and slightly better on mean edit distance. Letter n=10 is the second interactive model. The AST model adds syntax information and still scores lower on this test set.

## 10. Limitations

The main limits are the small repository-level dataset, file share versus token share, MLE table results that do not promote novel tokens to exact matches, empty or overlong letter predictions, incomplete AST recovery, and diagnostic syntax checks that do not change the chosen token. The editor does not complete strings or comments. There is no separate validation split for choosing n.

## 11. Future work

Useful next steps are more repositories, a validation split, earlier stopping for runaway letter generation, stronger incomplete-code recovery, and scoring accuracy by token category (names versus operators).

## 12. Conclusion

Word n=10 reached 31.1395% exact-match accuracy versus 30.5798% for word n=5, a gain of 0.56 points with a slightly higher mean edit distance. That tradeoff is why the editor defaults to word n=10. The same editor still missed local names such as `total` after `return `, where both n-gram models preferred `self`. Token context beat letter spelling and AST features on this dataset, and raising n helped less once backoff was already common.

## 13. References

1. Course project description: https://cmps-people.ok.ubc.ca/bowenhui/analytics/project.html
2. Dataset pins (URLs, licenses, commits): `data/sources.md` in this repository
3. requests (Apache-2.0): https://github.com/psf/requests
4. flask (BSD-3-Clause): https://github.com/pallets/flask
5. click (BSD-3-Clause): https://github.com/pallets/click
6. rich (MIT): https://github.com/Textualize/rich
7. typer (MIT): https://github.com/fastapi/typer
8. httpx (BSD-3-Clause): https://github.com/encode/httpx
9. attrs (MIT): https://github.com/python-attrs/attrs
10. schedule (MIT): https://github.com/dbader/schedule
11. python-dotenv (BSD-3-Clause): https://github.com/theskumar/python-dotenv
12. alive-progress (MIT): https://github.com/rsalmei/alive-progress
13. Python `tokenize` and `ast` modules
14. Development assistance: I used AI coding tools for drafting documentation and the report, debugging the n-gram evaluator, AST recovery, and editor, and extending tests. I chose the requirements, checked measured scores against the evaluation scripts and CSVs, and wrote the Section 8 editor comparison myself. The trained models were not replaced with a hosted language model. Details are in `docs/AI_ASSISTANCE.md`.

## Appendix: reproduction commands

Expected counts after restore and prepare: 884 train files, 364 test files, 412,231 train tokens, 468,931 test tokens.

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

Open http://127.0.0.1:8765. The measured accuracy and edit-distance values in this report come from that evaluation on 468,931 held-out positions.
