# Mini-Copilot: Comparing Statistical and Syntax-Based Models for Python Code Prediction

**Thanmay Gopal**

COSC 329 Learning Analytics

University of British Columbia Okanagan

Individual project

December 2026

## 1. Introduction

Code completion is useful because a programmer often knows the next construct before finishing every character. This project builds a small Python assistant that predicts the next kept token from the code already typed. It is not a replacement for GitHub Copilot. The predictions come from counts learned on a small set of open-source repositories.

The project compares three families required by the assignment. Letter n-grams predict the next character and then spell one token. Word n-grams predict the next Python token from the previous tokens. The AST model predicts the next token from syntax features recovered from the current prefix. These methods were chosen because they can be trained on a small dataset, inspected, and compared with the same targets.

The research question is: how effectively can character-level, token-level, and syntax-based statistical models predict the next Python token, and which approach is most useful in an interactive editor?

The comparison is an analytics task. Each model is judged by measured outcomes on held-out code: exact-match accuracy, edit distance, coverage, and backoff. Those measurements are what make the later choice of model checkable.

## 2. Project objectives and features

The individual project asks for at least ten documented Python projects, a 70/30 train and test split, letter and word n-grams for n = 1 through 10, an AST predictor that can handle incomplete code, accuracy and edit-distance results for every configuration, a justified choice of the best model, and an editor comparison of that model with one other model.

The implemented system collects the dataset, trains the models, evaluates them on held-out files, and serves predictions in a local browser editor. The editor can use the word 10-gram, the letter 10-gram, and the AST model.

```text
source repositories
        |
        v
train/test split by repository
        |
        +--> letter n-grams, n=1..10
        +--> word n-grams, n=1..10
        +--> AST counts from recovered prefix features
        |
        v
evaluation on the same held-out token positions
        |
        v
saved models --> editor API --> ghost-text suggestions
```

Five-fold cross-validation, a hybrid model, and five simultaneous suggestions belong to the pair project and were not required here.

## 3. Dataset

Python was chosen because the project is written in Python and the standard library can tokenize and parse it. Ten public repositories are used. Their URLs, licenses, and pinned commits are listed in the References section and summarized in Table 1:

Table 1 lists the dataset projects and their split role.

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

The dataset is small and library-oriented. Repository-specific names do not transfer cleanly to another project. Empty files remain in the file count and contribute no tokens: 128 training files and 10 testing files have no kept tokens.

## 4. Methodology

### 4.1 Word n-gram model

A word here is a kept Python token: a name, number, string, operator, or similar lexical item. Comments, newlines, indentation, and the end marker are dropped.

For order n, the model counts the next token after each observed context of length 0 through n-1. An order-n model therefore uses at most n-1 previous tokens. The predicted token is the most frequent continuation of the longest context that was seen. Ties go to the higher count, then to the lexicographically greater token.

The probability shown for a prediction is the winning count divided by the total count at the matched context. It is an empirical frequency, not a calibrated confidence.

If the longer context was never seen, the model backs off to a shorter context and finally to the unigram. This is the smoothing used for unseen contexts. The implementation does not add Laplace or add-k mass to unseen tokens. Backoff can reuse a shorter history that occurred in training. It cannot invent an identifier that never appeared as a training token.

Example: after `for item in`, an order-10 word model may match a shorter history such as the tokens ending in `in`, then choose the most common next token from that table.

### 4.2 Letter n-gram model

The letter model counts the next character, including spaces and newlines. It then generates characters until a token boundary. Generation stops at whitespace outside a string, at a tokenizer boundary, or at 80 characters. The true token length is never given to the model.

Complete-token evaluation lets the letter model be compared with the word model on the same target. Next-character accuracy is kept as a separate diagnostic. A correct next character is not the same event as a correctly spelled token.

Letter probabilities describe the first generated character only. They should not be compared directly with a word model's complete-token probability.

### 4.3 AST model

An abstract syntax tree represents the grammatical structure of a program. The AST model counts the next token under a syntax key built only from the prefix.

The key uses:

- the recovered AST slot, such as `FunctionDef`, `Call`, `If`, `For`, or `unparsed`
- the last keyword in the prefix
- the innermost unclosed bracket
- whether the prefix ends at a dot
- the previous kept token

Prediction backs off from the full key to the key without the previous token, then to the previous token, then to the unigram.

Incomplete code is recovered before parsing. The recovery uses the last 60 lines of the prefix. It drops a trailing partial name, keeps a completed keyword, closes unclosed brackets, and adds an indented `pass` after a trailing colon. It then parses with the standard-library `ast` module. If that fails, it drops lines from the front of the window and tries again. If recovery still fails, the slot is `unparsed` and a prediction is still returned from the remaining features.

`syntax_ok` is true when the tokenizer sees the proposed text as the next token, but it does not prove that the resulting code is valid Python. `grammar_status` first applies that lexical check, then tries to recover and parse the prefix plus the proposed token. The statuses are `no_prediction`, `not_a_lexical_token`, `recovery_parse_failed`, and `recovery_parse_succeeded`. These checks do not replace the predicted token. A successful recovery parse means a tree was produced, but it does not mean the prediction is correct.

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

![Empty editor with the word model suggestion on an empty buffer](assets/editor-empty.png)

Figure 1. The editor after loading the trained models. On an empty buffer the word model suggests `)`, the letter model has no token, and the AST model suggests `import`.

![Editor showing the word model suggestion after def add(](assets/editor-def-add.png)

Figure 2. After `def add(`, the word model suggests `)`, and the comparison strip shows the same closer from all three loaded models.

![Editor running on for item in with word, letter, and AST suggestions](assets/editor-running-example.png)

Figure 3. A live run of the editor on `for item in `. The word model suggests `value` as ghost text. The comparison strip shows `value` (word), `values` (letter), and `result` (AST).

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

Figure 4. Complete-token accuracy against n. Word accuracy rises quickly and then flattens. Letter accuracy stays lower and continues to rise through n=10.

![Mean edit distance versus n](assets/edit_distance_vs_n.png)

Figure 5. Mean Levenshtein distance against n. Letter n=2 is much higher than the other orders. Word distances stay near 4.7 to 4.9.

![Comparison of selected models](assets/model_comparison.png)

Figure 6. Letter n=10, word n=5, word n=10, and the AST model on the same held-out targets.

![Prediction coverage versus n](assets/coverage_vs_n.png)

Figure 7. Coverage is the share of nonempty predictions. Word coverage stays at 1. Letter coverage starts at 0 for n=1 and reaches about 0.79 at n=10.

![Backoff rate versus n](assets/backoff_vs_n.png)

Figure 8. Backoff becomes more common as n grows, especially for the word models.

![AST parsed and unparsed positions](assets/ast_recovery.png)

Figure 9. On the full test set, 164,916 positions recovered a slot and 304,015 remained unparsed.

The highest observed exact-match accuracy is word n=10 at 31.1395%. The lowest mean edit distance is word n=5 at 4.661888. Word n=10 is 0.56 percentage points above word n=5. Letter n=10 reaches 24.3861%. The AST model reaches 22.8238%, below letter n=10 at 24.3861% and below the stronger word models.

Letter n=1 has zero complete-token accuracy and zero coverage. Letter n=2 has mean edit distance 23.859348, much larger than the neighboring orders.

The next-character diagnostic is separate. Letter n=10 next-character accuracy is 0.627068. That number measures the next character, not the completed token.

## 7. Testing and validation

Unit tests check tokenization, counts, backoff, edit distance, recovery, and editor API behavior. A restored-split test checks file counts, project separation, and nonempty hash separation. Metric checks confirm the stored accuracy equals `correct / predictions`. Extra regression checks cover the assignment edit-distance examples, letter n=1 empty completion, letter n=2 repeated generation, recovered slots, candidate compliance, the restored split, and completed-keyword recovery. The unit suite has 81 tests and passes.

Live API checks loaded the three trained models and reproduced the documented prefixes. Browser checks confirmed ghost text, model switching, Tab acceptance, Escape dismissal, empty suggestions, reset, and settlement after rapid switching.

The trained model files are included with the submission. A clean clone still needs the restore step for the downloaded source trees if the split or the models must be rebuilt. Passing unit tests does not establish predictive accuracy. Accuracy is the measured experimental result.

## 8. Interactive editor experience

I wanted to see how useful the two models would actually be when writing a normal Python function. I compared word n=10 and letter n=10 on the same function.

The word model gave suggestions more often. It usually had a prediction while I was typing. Both models were good at some common parts of the code. Both suggested `in` after `for item`, and they could finish that word after I typed just the letter `i`. Some word suggestions still did not fit the function I was writing.

The letter model builds a token one character at a time. It was better in one case, because it suggested `=` after `total +`. There were several points where it gave no suggestion at all. Tab was useful because it only added the missing letters. Both models were fast enough in the recorded tests that speed did not seem to be a major issue.

Neither model was good at recognizing variable names. Both suggested `self` after `return` even though the variable needed was `total`. A common part such as `in` was useful while typing. A wrong name was less useful, because I still had to ignore it and type `total` myself. More suggestions did not always make coding easier.

I would choose the word model because it gives suggestions more consistently and it had better overall accuracy. Higher accuracy did not mean every suggestion helped while I was writing. Some word suggestions were still not useful. The letter model sometimes gave no suggestion, so the editor stayed quiet until I typed the next part myself.

I would like the editor to recognize variables that are already being used in the code. Having a few suggestions to choose from would also make the editor more useful.

Overall, the models helped with some common parts of the function. They still missed names that depended on the code I had already written. Predicting from earlier patterns helped with short common tokens, and it was weaker when the next word depended on this function.

Recorded checks on the same kind of prefix match those notes. After `for item `, both word n=10 and letter n=10 suggested `in`. After `return `, both suggested `self`. After `total +`, the letter model suggested `=` and the word model suggested `1`. On the held-out set, word n=10 accuracy is 0.311395 and letter n=10 accuracy is 0.243861. Those scores measure exact next-token matches. They do not measure whether a suggestion fits the names already used in the function being typed.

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

Syntax features could help because the next token often depends on the surrounding construct. A call often continues with an argument or a closer. A function body often continues a statement. The implemented model does use recovered slots when recovery succeeds. Changing the prefix can change the slot and the prediction. Displaying a slot alone would not prove that the feature helped; the held-out scores are the comparison.

The AST model scored below the strongest word models. Recovery failed on 64.8315% of test positions, so many predictions fell back to weaker features. On the systematic sample, parsed or recovered positions had AST exact-match rate 0.240155, and unparsed positions had rate 0.183635. Parsed contexts were better on that sample, and they were still not as accurate as the full-test word n=10 result. Sparse structural keys, the 60-line window, and heuristic recovery are all plausible limits. The unparsed rate shows a parsing difficulty. It does not by itself prove that parsing failure is the only reason for the lower accuracy.

### Model coverage

Coverage is not accuracy. The word models and the AST model produced a token for every evaluated position, and many of those tokens were wrong. The letter models sometimes produced nothing. An empty suggestion can be preferable when the model has no token to offer, as on the live letter prediction for `if x ==`. A wrong nonempty suggestion can interrupt coding if it is accepted without reading it. The editor reduces that risk by inserting only a continuation that matches the partial token, and by requiring Tab.

### Experimental setup limitations

Ten repositories are a small sample of Python code. The repositories differ in size, so the file share (70.83%/29.17%) and the token share (46.78%/53.22%) diverge. Held-out projects contain names that training never saw. Some files are empty, generated, or repetitive. The best n was read from the test results because there was no separate validation set. Exact-token accuracy ignores useful near misses except through the separate edit-distance metric. The personal coding notes in section 8 come from comparing word n=10 and letter n=10 on the same function. That comparison is one person's use of the editor. It is not a larger user study.

### Meaningful future improvements

A larger and more varied set of repositories would reduce dependence on a few libraries. A separate validation split would let n be chosen without reading the test score. Interpolated n-grams or a documented smoothing method could combine short and long contexts instead of taking only the longest seen context. Better identifier handling could treat unseen names differently from unseen punctuation. Letter generation could stop earlier when a repeated pair starts to run on. Stronger recovery could parse more incomplete calls and headers. Combining token context with recovered syntax, and reranking candidates by grammatical compatibility, could use the syntax checks that currently only describe a prediction. Latency measurements and accuracy by token category would show where the editor helps and where it does not.

### Practical interpretation

Word n=10 is the most suitable current default for the editor. It has the highest observed exact-match accuracy, complete coverage, and low latency in the live checks. Word n=5 is close in accuracy and slightly better in mean edit distance, so it remains a reasonable alternative. Letter n=10 is useful as the second model because it shows a different kind of prediction, but it is less reliable for complete tokens. The AST model adds syntax information and still scores lower on this test set. The highest exact-match model on these held-out repositories is not automatically the best model for every user or every codebase.

## 10. Limitations

The main limitations are the small repository-level dataset, the difference between file share and token share, backoff without count smoothing, empty or overlong letter predictions, incomplete AST recovery, and diagnostic syntax checks that do not change the chosen token. The editor does not complete strings or comments. It keeps the model prediction as the first choice and can also offer names already used in the current source. The trained models are included with the submission, and the downloaded sources can be restored when a rebuild is needed. The personal comparison is written in section 8. It covers one function and two models.

## 11. Future work

The most direct improvements are more repositories, a validation split, interpolated contexts, earlier stopping for runaway letter generation, stronger incomplete-code recovery, and a syntax-aware reranker that still reports when recovery is indeterminate. Accuracy by token category would show whether keywords, names, and punctuation behave differently. A short controlled editor study would measure usefulness more directly than exact-match accuracy alone.

## 12. Conclusion

The project built a small Python token predictor and compared letter n-grams, word n-grams, and an AST model on the same held-out targets. Word n=10 had the highest observed exact-match accuracy, 31.1395%. Word n=5 had the lowest mean edit distance. The AST model recovered syntax for some prefixes and remained unparsed on 64.8315% of test positions. The editor demonstrates the word model, the letter model, and the AST model with ghost text and model switching. The main limitation is that a small statistical model still misses most exact next tokens, and incomplete code is often hard to parse. The experiment shows that token context is the strongest of the three approaches on this dataset, and that a higher order helps less once backoff is already common.

## 13. References

1. Course project description: https://cmps-people.ok.ubc.ca/bowenhui/analytics/project.html
2. requests, Apache-2.0: https://github.com/psf/requests
3. flask, BSD-3-Clause: https://github.com/pallets/flask
4. click, BSD-3-Clause: https://github.com/pallets/click
5. rich, MIT: https://github.com/Textualize/rich
6. typer, MIT: https://github.com/fastapi/typer
7. httpx, BSD-3-Clause: https://github.com/encode/httpx
8. attrs, MIT: https://github.com/python-attrs/attrs
9. schedule, MIT: https://github.com/dbader/schedule
10. python-dotenv, BSD-3-Clause: https://github.com/theskumar/python-dotenv
11. alive-progress, MIT: https://github.com/rsalmei/alive-progress
12. Python `tokenize` and `ast` modules, used by the implementation.
13. Development assistance: AI coding tools were used for drafting, debugging, and editing. The author set the requirements, checked the measured results against the evaluation scripts, and kept the personal editor comparison as an original write-up. The trained models were not replaced with a hosted language model.

## Appendix: reproduction outline

Create a Python 3.12 virtual environment, install the pinned dependencies, restore the ten pinned source repositories, build the train/test split, train the letter and word models, evaluate them, train and score the AST model, regenerate the comparison charts, run the unit suite, and start the local editor. The measured accuracy and edit-distance values in this report come from that evaluation on 468,931 held-out positions. Representative live checks are already described in Sections 4 and 8, including `for item `, `return `, `total +`, and `if x ==`.
