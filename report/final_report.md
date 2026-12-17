# Mini-Copilot: Predicting the next token in Python

Thanmay Gopal, University of British Columbia Okanagan

COSC 329 Learning Analytics, individual project, December 2026

Report: https://github.com/Thanmay30/COSC329-Mini-Copilot/blob/main/FINAL_SUBMISSION/Thanmay_Gopal_COSC329_Final_Report.pdf

Repository: https://github.com/Thanmay30/COSC329-Mini-Copilot

The scores below are frequency counts with backoff, from revision `dafbaec`.

## Contents

| Section | Page |
| --- | ---: |
| 1. Introduction and model selection | 1 |
| 2. Dataset and experimental split | 3 |
| 3. Training the n-gram models | 4 |
| 4. Syntax recovery and evaluation | 6 |
| 5. Mini-Copilot editor | 8 |
| 6. Experimental results | 11 |
| 7. Implementation and testing | 17 |
| 8. Coding with the two models | 18 |
| 9. Discussion | 19 |
| 10. Limitations and future work | 21 |
| 11. Conclusion | 22 |
| 12. References | 22 |
| Appendix. Reproduction | 23 |

## 1. Introduction and model selection

While testing Mini-Copilot, I typed `for item` followed by a space, and both the word and letter models suggested `in`. This was exactly what I intended to type. Towards the end of the same function, however, both models suggested `self` after `return`, even though I had already been using `total` to keep track of the sum.

Both suggestions came from patterns learned during training, but only one was useful in the context of my function. That distinction is what I kept coming back to. I wanted to know how accurately a small model could predict Python, and whether the model with the highest accuracy would also be the one I preferred while coding.

To investigate this, I built Mini-Copilot using word n-grams, letter n-grams, and a model based on Python’s abstract syntax tree. I trained the models on seven public Python projects and evaluated them on three projects they had not been trained on, then compared their suggestions in an editor.

A token is one piece of Python: a name such as `total`, a keyword such as `return`, or an operator such as `+=`. The context is the code before the cursor. The target is the token that actually comes next.

Of the 21 configurations I evaluated, word n=10 had the highest exact-match accuracy, 31.14%. Word n=5 was close, at 30.58%, and its mean edit distance was slightly lower. Across the 468,931 test positions, raising the order from five to ten added 2,625 correct predictions, 146,023 against 143,398, and increased the mean edit distance by 0.031, from 4.662 to 4.693. I chose word n=10 because Tab accepts a whole suggestion at once, so a token that is exactly right is the one I can take without editing it. Whether that statistical choice matched the model I wanted while typing is what I describe in Section 8.

Table 1. The four models I compared most closely. Every row uses the same 468,931 test positions. Higher exact-match accuracy is better. Lower mean edit distance is better.

| Model | Exact-match accuracy | Mean edit distance | Main distinction |
| --- | ---: | ---: | --- |
| Word n=10 | **31.14%** | 4.693 | Highest accuracy |
| Word n=5 | 30.58% | **4.662** | Lowest edit distance |
| Letter n=10 | 24.39% | 6.229 | Most accurate letter model |
| AST | 22.82% | 4.837 | Uses recovered syntax features |

<!-- break -->

## 2. Dataset and experimental split

I stayed with Python so that one tokenizer and one parser could read every file. The ten projects are public libraries and developer tools: web libraries, command-line tools, and HTTP clients. The styles differ, but the set is still that kind of code. The results may not generalise equally well to standalone applications or to smaller personal projects.

I split the data by repository rather than by file. Files in the same project often share naming conventions, helper functions, and recurring patterns. Putting some of those files in the test set could make the results look better without showing that the model handles an unfamiliar project. Keeping each repository entirely on one side is closer to the situation I cared about: opening a codebase the model had not been trained on. The split script tried all 120 ways to choose seven training projects and kept the combination closest to 70% of the Python files.

Table 2. Training and test data. Each project name opens the revision I pinned.

| Project | Split | Files | Tokens | Revision | License |
| --- | --- | ---: | ---: | --- | --- |
| [requests](https://github.com/psf/requests/commit/3c7baaa05ab4aa49cc819ce3a819d260de19c157) | Train | 37 | 50,383 | 3c7baaa | Apache-2.0 |
| [flask](https://github.com/pallets/flask/commit/49943b5a94413a530761350f04e896f76e8d620e) | Train | 83 | 72,681 | 49943b5 | BSD-3-Clause |
| [typer](https://github.com/fastapi/typer/commit/a5882dedf0bc7a46cd861fdfca020f88519e0f21) | Train | 638 | 153,561 | a5882de | MIT |
| [attrs](https://github.com/python-attrs/attrs/commit/c8bb9bfaa2843e7844b5bb13bed4370b51feec4f) | Train | 56 | 75,740 | c8bb9bf | MIT |
| [schedule](https://github.com/dbader/schedule/commit/82a43db1b938d8fdf60103bd41f329e06c8d3651) | Train | 4 | 13,522 | 82a43db | MIT |
| [python-dotenv](https://github.com/theskumar/python-dotenv/commit/bad5771ce54fd643538f177aab1465e4375e2039) | Train | 20 | 17,654 | bad5771 | BSD-3-Clause |
| [alive-progress](https://github.com/rsalmei/alive-progress/commit/69d9bf0aba6276e2434a3a595cceca55040d64d7) | Train | 46 | 28,690 | 69d9bf0 | MIT |
| [click](https://github.com/pallets/click/commit/2247b35ea1c47c727d7a06e51fa280e12a863ff6) | Test | 91 | 140,794 | 2247b35 | BSD-3-Clause |
| [rich](https://github.com/Textualize/rich/commit/9d8f9a372cc5916fd4781fec207ced7ddac2f08f) | Test | 213 | 246,682 | 9d8f9a3 | MIT |
| [httpx](https://github.com/encode/httpx/commit/b5addb64f0161ff6bfe94c124ef76f6a1fba5254) | Test | 60 | 81,455 | b5addb6 | BSD-3-Clause |

The split is close to the file target I set: 884 training files (70.83%) and 364 test files (29.17%). Measured in tokens, it is not a 70/30 split. The training files contain 412,231 tokens (46.78%) and the test files contain 468,931 (53.22%). The test side is larger because some of those projects have longer files. Rich alone is 246,682 tokens, 52.6% of the test set.

Accuracy is an average over tokens, not an average that gives each project equal weight. Performance on Rich therefore pulls the combined score more than performance on HTTPX. That becomes important in Section 9, when the gain from a longer context turns out not to be spread evenly across the three test projects.

All 1,248 files could be read. After filtering, 128 training files and 10 test files had nothing left to predict. The only files that were identical on both sides were empty. A near-copy that had been edited a little would pass that check.

<!-- break -->

## 3. Training the n-gram models

I trained by counting what followed each piece of code, one file at a time. A count was not allowed to run off the end of one file and into the next.

### Words

An n-gram model learns by counting sequences. For the word model, those sequences are Python tokens rather than characters. Order n can look at up to n−1 earlier tokens. Order 1 ignores the prefix and always picks the most common token in training. Order 3 can use the previous two tokens. Order 10 can use the previous nine, but only when that exact sequence was counted. If it was not, the model drops the oldest token and tries again. That step is backoff, as described by Jurafsky and Martin. The tokens themselves come from Python’s tokenizer. I kept names, numbers, strings, operators, punctuation, and pieces of formatted strings, and I dropped comments, indentation, line breaks, and end-of-file markers.

`if x ==` is a useful example because the long context is missing. I found no recorded continuation for that sequence. The model dropped `if` and looked up `x ==`, which had 18 recorded continuations. Six of them were `0`, so `0` won. The model does not know that zero is common in comparisons, and it does not know what `x` is. It predicts `0` because that was the most frequent continuation of the shorter context. That is both the simplicity and the limit of the word model. It can make a sensible suggestion without knowing what the code is for.

Table 3. Three sequences I counted in the training files. The last column is the winning count divided by the number of recorded continuations. It is an observed share, not a calibrated confidence score.

| Previous tokens | Recorded continuations | Selected token | Winning count | Share |
| --- | ---: | --- | ---: | ---: |
| `for item` | 23 | `in` | 22 | 95.65% |
| `for item in` | 22 | `value` | 4 | 18.18% |
| `x ==` | 18 | `0` | 6 | 33.33% |

The first two rows are why the models can agree after `for item` and then disagree after `for item in`. The keyword `in` has a very consistent role in a Python loop. The name that follows depends on the program. After `for item in`, `value` and `completions` were tied at four each. The tie goes to the token that comes later in alphabetical order, which is how Python orders strings, so the recorded choice is `value`.

Table 7 uses that observed winner, with backoff when the longer history is missing. I also tried add-one smoothing on a separate example of 10 tokens and 5 distinct values. Adding one to each value, and one extra category for an unseen token, gives the unseen category probability 1/16. That check is a unit test. It is not what produced Table 7. The saved word model stores the winning continuation, its count, and the total for each history. It does not store a smoothed probability for every word in the vocabulary.

Backoff can handle an unfamiliar sequence of tokens the model has already seen. It cannot produce a token that never appeared in training. Of the 468,931 test tokens, 72,017 never occur in the training tokens. That is 15.36% of the test positions. Those targets cannot be exact matches for the word model, whichever context it tries.

### Letters

The letter model uses the same idea on characters, including spaces and newlines, up to n−1 of them. It predicts one character, appends that character to the context, and continues. It stops at whitespace outside a string, at a token boundary, or at 80 characters. It is not told how long the real token is. The probability and the backoff reported for a letter model describe only that first character.

An early mistake stays in the string the model is still building, so the next character is predicted from a context that is already wrong. The same order is also not the same amount of context. Nine earlier tokens can cover a short Python expression. Nine earlier characters may not finish the name I am typing. The letter model can, however, assemble a string that was never stored as a whole token. The word model cannot.

<!-- break -->

## 4. Syntax recovery and evaluation

Counting previous tokens works well when the same short patterns keep appearing. Two pieces of Python can have a similar structure without using the same names. I added an AST model to see whether that structure would help predict the next token.

An abstract syntax tree describes the shape of the code rather than only its tokens. In an expression such as `total = price + tax`, there is an assignment and an addition. The names could change and the shape would stay similar. That expression is an illustration of the idea, not a prediction the model made.

The difficulty is that a completion is most useful before the line is finished, and Python’s parser expects code it can parse. The recovery step works on a copy of at most the last 60 lines, so the editor text is left as I typed it. It drops a half-typed name, keeps a finished keyword, closes open brackets, and inserts an indented `pass` when a colon has no body yet. If the parser still fails, it drops lines from the top of that window and tries again. For `values = [1, 2`, adding `]` lets the parser see a list. The same check accepts `]` and rejects `)`. The prefix `for item in` followed by a space still has no recovered structure.

Table 4. The five features the AST model counts. A prediction is the most frequent token recorded for a combination of these features.

| Feature | What it records |
| --- | --- |
| Recovered structure | The surrounding syntax, or `unparsed` when recovery fails |
| Last keyword | The most recent Python keyword |
| Innermost open bracket | The nearest unmatched `(`, `[`, or `{` |
| Trailing dot | Whether the prefix ends in `.` |
| Previous token | The token immediately before the prediction |

An unfamiliar combination falls back to the features without the previous token, then to the previous token alone, then to the most common token in training. After a token is chosen, the program checks whether Python accepts that string as a token and whether the repaired code parses. On the scored run those checks are labels. They do not replace the guess. A check that passes is not the same thing as a useful suggestion. `return self` can be legal Python and still be the wrong ending for the function I am writing.

During evaluation I walked each test file one token at a time. At each position the model saw only the original code before the target. In the tokens `for`, `item`, `in`, `values`, `:`, the question at `in` would show the model only `for item`, and `values` and `:` would stay hidden. That walk is an illustration of the procedure, not one of the recorded test rows. If the guess was wrong, I did not leave it in the file for the next question. All 21 configurations were scored on the same 468,931 positions. Predicting the next token of a finished file is still a different problem from suggesting one while the file is being typed. In the editor the cursor can sit in the middle of a name or after an unfinished expression, which is why the recovery step exists.

Exact-match accuracy is the number of exact matches divided by all 468,931 positions, including blank predictions. Mean edit distance is the average number of single-character insertions, deletions, and substitutions needed to turn the prediction into the target. Each edit costs one. That is unit-cost Levenshtein distance.

Table 5. What the two scores do to the target `value`.

| Prediction | Exact match | Edit distance | What happened |
| --- | --- | ---: | --- |
| `value` | Yes | 0 | Every character matches. |
| `values` | No | 1 | The extra s has to be deleted. |
| Empty | No | 5 | All five characters have to be inserted. |

<!-- break -->

## 5. Mini-Copilot editor

I loaded word n=10, letter n=10, and the AST model into a local editor so I could compare them while writing. The page sends the text and the cursor position, and the suggestion is computed only from the text before the cursor. I can change the active model without retyping the line.

I added the comparison row because one suggestion on its own does not show how the models differ. With the same prefix, I can see when they agree, when they produce different names, and when one of them returns nothing.

![Code line def add( and the comparison row, with a closing parenthesis from all three models](assets/editor-def-add-detail.png)

Figure 1. After `def add(`, all three models suggested `)`. The grey mark in the editor is the preview. Tab inserts it. Escape clears it and leaves the code as I typed it. The panels are the code line and the comparison row.

![Code line for item in value, with comparison predictions value, values, and result](assets/editor-running-detail.png)

Figure 2. After `for item in` followed by a space, the models received the same prefix and predicted three different names: `value`, `values`, and `result`. The word model was the one selected, so the preview shows `value`.

![AST model selected on for item in, predicting result, with grammar recovery failed](assets/editor-ast-detail.png)

Figure 3. The same prefix with the AST model selected. The comparison row is unchanged, and the preview is `result`. The inspector says grammar recovery failed, so that prediction is not coming from a parsed loop.

When part of the suggestion has already been typed, the editor shows only the rest. After `va`, the grey text is `lue` for the word model and `lues` for the letter model. It does not insert characters that are already on the screen. After `ra`, both previews disappear, because neither suggestion starts that way.

Names that already appear in the file are a separate list. I can insert one with the mouse or with Alt and a number. They are not the grey text, and they are not counted in the accuracy. After `return` and a space, the grey text can still be `self` while that list offers `total`.

The inspector’s probability for the letter model is the probability of the first character, not of the finished word.

The prefixes in Table 6 are editor demonstrations. They are not held-out test questions, and they are not the summing function in Section 8.

![Empty editor: a closing parenthesis, an empty letter suggestion, import, and backoff off at order 1](assets/editor-empty-detail.png)

Figure 4. On an empty file the word model suggested `)`, the letter model had nothing to insert, and the AST model suggested `import`. The inspector shows order 1 with backoff off. There is no preceding token, so `)` is the most common training token, not a history that was shortened for this file.

After `def` and a space, the word model and the AST model both suggested `main`. The letter model started spelling `test_script`. After `if x ==`, the word model backed off and suggested `0`, the same continuation as in Table 3. The letter model was empty again. The AST model suggested `"__main__"`, and that prefix still did not parse. A suggestion can appear before the line is valid Python.

Table 6. What the three loaded models returned on editor prefixes. A trailing space is written out, because the editor treats a finished token differently from the start of the next one.

| Prefix | Word n=10 | Letter n=10 | AST |
| --- | --- | --- | --- |
| Empty file | `)` | nothing | `import` |
| `def add(` | `)` | `)` | `)` |
| `for item in` and a space | `value` | `values` | `result` |
| `def` and a space | `main` | `test_script` | `main` |
| `if x ==` | `0` | nothing | `"__main__"` |

These rows also show what an empty context does. All three models agreed on `)` after `def add(`. They did not agree on the name after `for item in` and a space. On an empty file, the word model’s suggestion is simply its most frequent training token.

<!-- break -->

## 6. Experimental results

Word n=10 has the most exact matches. Word n=5 has the lowest mean edit distance. To see why both of those can be true, I separated the mistakes from the correct predictions. A wrong guess from word n=10 takes 6.81 edits to repair. A wrong guess from word n=5 takes 6.72. So n=10 is wrong less often, and the misses it still makes are a little farther from the target. Table 7 averages those misses together with the correct guesses, which cost zero. The two metrics are not interchangeable. One says how often the whole token is right. The other says how far the mistakes are. For this editor I still treat the exact match as the main result, because that is the suggestion Tab can accept in one key.

Table 7. Next-token results. Each row is 468,931 positions, and a blank prediction stays in the denominator.

| Model | n | Correct | Accuracy | Mean edits | Coverage | Backoff |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Word | 1 | 37,266 | 7.95% | 4.922 | 100.00% | 0.00% |
| Word | 2 | 86,726 | 18.49% | 4.838 | 100.00% | 15.35% |
| Word | 3 | 127,436 | 27.18% | 4.750 | 100.00% | 36.60% |
| Word | 4 | 135,714 | 28.94% | 4.711 | 100.00% | 55.98% |
| Word | 5 | 143,398 | 30.58% | **4.662** | 100.00% | 72.32% |
| Word | 6 | 144,844 | 30.89% | 4.685 | 100.00% | 82.11% |
| Word | 7 | 145,245 | 30.97% | 4.703 | 100.00% | 88.60% |
| Word | 8 | 145,630 | 31.06% | 4.701 | 100.00% | 91.37% |
| Word | 9 | 145,901 | 31.11% | 4.696 | 100.00% | 93.08% |
| Word | 10 | **146,023** | **31.14%** | 4.693 | 100.00% | 94.12% |
| Letter | 1 | 0 | 0.00% | 5.004 | 0.00% | 0.00% |
| Letter | 2 | 8,876 | 1.89% | 23.859 | 42.73% | <0.01% |
| Letter | 3 | 34,419 | 7.34% | 9.065 | 72.28% | 1.95% |
| Letter | 4 | 61,662 | 13.15% | 12.082 | 74.26% | 4.87% |
| Letter | 5 | 76,913 | 16.40% | 6.312 | 74.52% | 10.27% |
| Letter | 6 | 85,477 | 18.23% | 7.039 | 74.89% | 18.50% |
| Letter | 7 | 96,702 | 20.62% | 6.913 | 76.18% | 25.57% |
| Letter | 8 | 103,051 | 21.98% | 6.733 | 77.41% | 32.27% |
| Letter | 9 | 109,786 | 23.41% | 6.608 | 78.19% | 39.06% |
| Letter | 10 | 114,354 | 24.39% | 6.229 | 78.95% | 44.55% |
| AST | — | 107,028 | 22.82% | 4.837 | 100.00% | 25.34% |

Higher accuracy is better. Lower mean edits are better. Percentages are rounded to two decimals and mean edits to three. A positive rate below 0.01% is written <0.01%. The unrounded files are `results/evaluation.csv` and `results/ast_evaluation.csv`. The 6.81 and 6.72 figures divide each model’s total edit distance by its number of wrong guesses.

Coverage is how often the model returned a non-empty prediction. It is not a count of characters inserted into a file. Backoff is how often the matched history was shorter than both the model order and the tokens available in the prefix. For letters, that is only the first character. For the AST model, 25.34% means a shorter combination of the five features. An unparsed prefix can still match all five features, so the unparsed rate and the backoff rate answer different questions.

![Accuracy of word and letter models as n grows](assets/accuracy_vs_n.png)

Figure 5. Exact-match accuracy against order. The word curve is above the letter curve at every order. Most of the word model’s gain is in place by n=5.

The large gains for the word model are at the low orders. From n=1 to n=3, accuracy moves from 7.95% to 27.18%. From n=5 to n=10 it moves only from 30.58% to 31.14%, which is 0.56 percentage points. The backoff rate helps explain why the last orders add so little. At n=10 the word model was allowed to use nine earlier tokens, and it shortened that history on 94.12% of predictions. Those nine-token sequences were usually not in the training files. I would not call the backoff rate the only cause. It does show the limit of giving this model a longer history. The letter curve is still rising at n=10, from 16.40% at n=5 to 24.39%. I did not train a higher order, so this experiment does not say whether one would have done better. I stopped at 10.

![Mean edit distance of word and letter models](assets/edit_distance_vs_n.png)

Figure 6. Mean edit distance against order. Letter n=2 is far above the others, at 23.859 edits. The word models stay between 4.662 and 4.922.

The letter n=2 distance is easier to understand from one saved prediction. With only one previous character, the model can keep alternating between two characters until it hits the 80-character limit. In Click’s `aliases.py`, at index 160, the target was a single period. The prediction grew to 80 characters. Exact match counts that as one miss. Turning the string into a period cost 80 edits, which is the part exact match does not show. Letter accuracy also rises from n=3 to n=4 while the mean distance rises with it. Fewer wrong tokens can still be farther from the target when the wrong strings get longer.

![Accuracy and edit distance for four selected models](assets/model_comparison.png)

Figure 7. Letter n=10 is ahead of the AST model on exact match, 24.39% against 22.82%, and behind it on edits, 6.229 against 4.837. A one-character miss and an 80-character string are both one miss. Edit distance is what separates them. I did not measure whether either suggestion saved typing time.

![How often each model returned a non-empty prediction](assets/coverage_vs_n.png)

Figure 8. The word model returned a token at every position. Letter n=10 did so on 78.95% of positions. An empty prediction still counts as a miss. That matches the editor. The letter model was quiet in places where the word model still had a suggestion.

Letter n=1 always predicts a space, because a space is its most common next character: 732,756 of 2,986,565 training characters. A space ends the token immediately, so the finished prediction is empty and the accuracy is 0.00%. On a separate character-level check, letter n=10 predicted the next character correctly on 62.71% of 3,260,303 character positions. That denominator is characters, not the 468,931 tokens. Whole-token accuracy is 24.39%, because every generated character has to land on the target token. Whole-token accuracy is the fair comparison across the three families. It is not the whole story in the editor. Section 8 describes a case where finishing a token I had already started was useful, and Table 7 never scores that situation.

![How often the models shortened an available history](assets/backoff_vs_n.png)

Figure 9. At n=10 the word model backed off on 94.12% of positions, and the letter model backed off on 44.55% of first characters. A short prefix is not counted as backoff when the model uses every token that is actually there.

![How many AST prefixes recovered a structure](assets/ast_recovery.png)

Figure 10. The AST model recovered a structure at 164,916 positions and left 304,015 unparsed, which is 64.83%. The 25.34% backoff in Table 7 is the share of predictions that used fewer features. A prefix can be unparsed and still use the full set.

Table 8. One sample of 11,897 positions, every 40th token starting at index 0 in each test file. This is not the full test set.

| Prefix type | Positions | AST correct | Word n=10 correct | Gap in points |
| --- | ---: | ---: | ---: | ---: |
| Recovered | 4,393 | 1,055 (24.02%) | 1,100 (25.04%) | 1.02 |
| Unparsed | 7,504 | 1,378 (18.36%) | 2,309 (30.77%) | 12.41 |

When a structure was recovered, the word model was ahead by 45 tokens on this sample. On unparsed prefixes the gap was much wider. The two groups are different pieces of code, so the gap is not evidence that a better parser would have closed it. It does tell me that syntax recovery is worth improving before I conclude that structure is less useful than token counts.

<!-- break -->

## 7. Implementation and testing

I treated a correct program and a useful suggestion as different questions. The unit tests check whether the implementation does what I intended. The held-out set measures how often that behaviour matches the next token. A model can pass its tests and still suggest the wrong name. `self` after `return` can be exactly what the stored counts say, and still not be the variable I mean to return.

Table 9. Checks on the saved models and in the editor.

| Test or validation check | Expected behaviour | Recorded result |
| --- | --- | --- |
| Unit tests | Every assertion passes once the data are restored | 83 passed, none skipped |
| Dataset | No project is in both sets | 7 training projects, 884 files; 3 test projects, 364 files |
| Reported scores | Correct predictions divided by 468,931 | All 21 ratios match the CSV files to six decimals |
| Syntax recovery | Only the matching closer should pass | For `values = [1, 2`, `]` passed and `)` failed |
| Editor keys | Tab adds only the missing letters. Escape leaves the code alone | Both worked with the editor focused |
| Stale suggestion | A shortcut should ignore a choice from an earlier cursor | After `for item in z`, Alt+1 left the line ending in `z` |

Before the data are restored, 82 tests pass and the dataset test is skipped. Figures 1 to 4 show the prefixes in Table 6. The keyboard checks are separate from those screenshots. None of them changes the score on the 468,931 tokens. I am reporting the checks as they were recorded. I did not rerun the suite for this revision of the report.

The stale-suggestion check matters because the editor requests a new prediction when the text changes. A suggestion that fit the previous cursor can be wrong one character later. In the recorded check, typing `z` after `for item in` and then pressing Alt+1 left the `z` in place. I did not want an older choice written over a key I had just pressed.

<!-- break -->

## 8. Coding with the two models

After the test-set comparison, I wanted to see the two n-gram models on a task I already knew how to finish. I used word n=10 and letter n=10 on the same function, one that adds up a list of numbers. Using one function gave me the same moments to compare.

The models behaved the same way at the start of the loop. After `for item` and a space, both suggested `in`. If I had already typed the `i`, the grey text was only `n`, and Tab inserted that character. I was finishing a word I had already started, not accepting a whole line. It was useful because it was what I was about to type.

The letter model was more useful on the assignment. I had typed `total +` and I wanted `+=`. The letter model suggested `=`. The word model suggested `1`. Python stores `+=` as one token, so by then I was already halfway through the token that Table 7 would have asked the model to predict from scratch. The offline evaluation always starts at a token boundary. It never asks a model to finish a token I have started. That is a useful behaviour the 24.39% score does not show.

The return line is the one I keep coming back to. I had been using `total` for the sum, so I wanted `return total`. Both models put `self` in the grey text. The separate list of names already used in the file could offer `total`, but that list is not the model’s suggestion and it is not part of the accuracy. I ignored `self` and typed the name myself.

More suggestions did not always make coding easier. When the model suggested `in`, I could accept it immediately and keep writing. When it suggested `self`, I had to notice that it was wrong before I could continue. A suggestion that is merely present is not the same thing as a suggestion I can trust. I would still leave the word model on as the default. It offered something more often during this session, and it had the higher exact-match accuracy. I would not dismiss the letter model because of that accuracy. Its `=` after `total +` was the suggestion I actually wanted, in a place where the word model was not helpful.

The change I would make next is to use the names in the function I am writing. In this example, knowing that I had already introduced and updated `total` would have helped more than knowing that `self` often follows `return` in other projects.

Table 10. The two n=10 models while I wrote the summing function. These rows are that editing session, not held-out test questions, and not a count of how often I pressed Tab.

| Code I had typed | What I wanted | Word n=10 | Letter n=10 | What I did with it |
| --- | --- | --- | --- | --- |
| `for item` and a space | `in` | `in` | `in` | Accepted it |
| `total +` | `=` | `1` | `=` | Used the letter model |
| `return` and a space | `total` | `self` | `self` | Ignored both and typed `total` |

These notes come from one function, not from a usability study. They are still the part of the comparison that the token accuracy cannot make on its own. The model with the best score was not helpful at every cursor, and the model with the worse score was helpful at one of them.

<!-- break -->

## 9. Discussion

### 9.1 Operators, keywords, and names

The 31.14% score mixes tokens that are easy to continue with tokens that are not. Operators and punctuation are 239,608 of the 468,931 test positions, 51.10%. Identifiers, the `NAME` tokens that are not keywords, are 122,437, 26.11%. On the word n=10 predictions, operators and punctuation were right 44.94% of the time (107,683 of 239,608). Keywords were right 33.43% of the time. Identifiers were right 18.42% of the time (22,555 of 122,437). I do not have a separate denominator to publish for the keyword rate, so I am not treating 33.43% as a share of a stated count.

Closing a bracket is often a local pattern. Choosing a variable can depend on a name introduced earlier in the function, not on the two tokens before the cursor. That is consistent with the editor, where `)`, `in`, and `=` were often usable and a new name was harder. I would not read 18.42% as the accuracy of the one function in Section 8. It is the aggregate result, and it explains why the headline accuracy can look healthier than the suggestions that require a name.

The same split appears on held-out lines in Click, not only in my function. After `self` inside `__init__` in `aliases.py`, the AST model suggested `.`, and that was the next token. One token later, after `self.`, it suggested `invoke`. The file had `path`. After a bare `from` and a space in `conf.py`, it suggested `.`, and the next token was `pallets_sphinx_themes`. It closed `get_version("Click"` with `)`, which was right. It did not name the identifier after a dot or after `from`.

### 9.2 Why the word model preferred `self`

I went back to the training counts to see why the word model preferred `self` when `total` was already in my function. `total` appears 100 times in the training tokens. It never appears as the token immediately after `return`. Of the 2,707 tokens that do follow `return`, `self` is the most common, 256 times. Once the matched history is only `return`, the word model has no look at the variable I had just been updating.

I also checked the pair `item` then `return` in the training files. That check is an illustration. It is not the line from the function I typed. The pair has no recorded continuation, so the model drops `item` and answers from `return` alone. The result is `self` again.

Those counts explain the word model. They do not explain the letter model’s mechanism. The letter model also suggested `self` in the session, but it built that string one character at a time. I should not treat the token counts as the reason the letter model produced the same name.

### 9.3 The extra hits are mostly in one project

The combined gain from n=5 to n=10 looks evenly earned until it is split by project.

Table 11. Exact matches by test project, scored on the same positions at both orders.

| Project | Targets | Word n=5 | Word n=10 | Change |
| --- | ---: | ---: | ---: | ---: |
| Click | 140,794 | 64,740 (45.98%) | 67,280 (47.79%) | +2,540 |
| Rich | 246,682 | 53,457 (21.67%) | 53,618 (21.74%) | +161 |
| HTTPX | 81,455 | 25,201 (30.94%) | 25,125 (30.85%) | −76 |
| Combined | 468,931 | 143,398 (30.58%) | 146,023 (31.14%) | +2,625 |

Click supplies 2,540 of the 2,625 extra hits. Rich is more than half of the test tokens and barely moves. On HTTPX the shorter model is slightly ahead. A longer context helped on this collection of projects, and most of that help was in one codebase. I selected n=10 from the combined score. I would not assume it is the best order for every Python project. A validation set of other repositories, kept out of this table, is what I would use before making that choice again.

Short histories still get as far as they do because code repeats. `for item` is followed by `in` in 22 of 23 training cases. Hindle, Barr, Gabel, Su, and Devanbu studied that kind of local repetition with statistical language models. On this smaller set, familiar sequences were predictable and unfamiliar names were not. The 94.12% backoff rate is the part that repetition does not cover: being allowed to look at nine earlier tokens did not mean those sequences had been seen. This project does not repeat their experiment. It is a much smaller one, on three test libraries, with a backoff model rather than the models they compared.

### 9.4 What the AST sample can and cannot show

The AST model’s 22.82% is lower than I would want for the default. Table 8 is the more informative cut. On the sampled prefixes where recovery succeeded, the AST model and word n=10 were 45 tokens apart. On unparsed prefixes the word model was much further ahead. I cannot treat that as proof that fixing the parser would remove the gap, because the recovered lines and the unparsed lines are not the same code. It is a reason to work on recovery before deciding that syntax features are the weaker signal.

<!-- break -->

## 10. Limitations and future work

Table 7 measures the first prediction at each kept token in three existing projects. It does not say whether I would have pressed Tab, or whether another legal token would have been just as good. A name I pick from the side list is not a hit. Section 8 is one function. I did not count keystrokes or time, and I am not claiming the suggestions made me faster.

I chose n=10 after seeing these test scores. There is no separate validation set, so I do not know whether the same order would win on three other projects. Next time I would choose the order on projects that are not the ones in Table 11, and then score that choice once.

The offline targets are filtered Python tokens. Comments, indentation, and line breaks are not prediction targets. The word model is trained on those filtered tokens. The letter model keeps the raw characters, including spaces and newlines, and uses them as context while it builds a token. The reported scores do not measure completion of comments or of layout.

The word and AST models select a token they have already counted. An identifier that never appeared in training cannot be an exact match for them, which is why the 72,017 unseen test tokens in Section 3 bound the word model. The letter model builds its prediction one character at a time and can assemble a string it has not stored as a whole token. That string can still be the wrong name. The add-one example gives an unseen word probability 1/16 in a toy table. It was not used for Table 7.

The syntax check can say that `]` fits `values = [1, 2` and `)` does not. On the scored run it labels the guess. It does not replace it. `)` was what I wanted after `def add(`. `self` looked like legal Python after `return`, and it was not what I needed. This individual project compares the three families separately. It does not include five-fold cross-validation, or a hybrid that mixes the word model and the AST model into one suggestion list.

The changes I would make follow from those results, and they are future work, not part of this version. I would let a name already used in the current function outrank `self`. I would stop a letter string that starts repeating, the way the period in `aliases.py` ran to 80 characters. I would spend more time on the 304,015 prefixes that stayed unparsed before deciding that structure cannot help. I would choose the order on projects I do not then use as the final score. And I would want a later study that counts accepted suggestions, corrections, and time, instead of asking one function to stand in for that.

<!-- break -->

## 11. Conclusion

For this version of Mini-Copilot I would keep word n=10 as the default. It had the most exact matches on the three test projects, and it was the model that kept offering a suggestion while I typed. The letter model was less accurate overall. It was still the model that finished `+=` once I had typed the `+`, which the offline score did not ask it to do.

What I found most useful was seeing where the predictions stopped being ones I could take. The models could continue a familiar pattern, such as `for item` followed by `in`, and they were stronger on operators and punctuation than on names. They had no effective way to notice that `total` was the variable in the function I was writing.

The next change I would prioritise is making the suggestion depend on that function. The models had learned what commonly follows `return`. They had no way to prefer `total` because I was already using it. That is the difference, for me, between predicting a familiar piece of Python and helping with the code on the screen.

## 12. References

1. The course brief for this project is at https://cmps-people.ok.ubc.ca/bowenhui/analytics/project.html
2. Jurafsky, D., and Martin, J. H. N-gram Language Models. *Speech and Language Processing*, chapter 3. https://web.stanford.edu/~jurafsky/slp3/3.pdf The backoff step in Section 3 is the one described there.
3. Python Software Foundation. Tokenizing Python source. https://docs.python.org/3.12/library/tokenize.html This is the tokenizer behind the word model in Section 3.
4. Python Software Foundation. Abstract syntax trees. https://docs.python.org/3.12/library/ast.html This is the parser behind the recovery step in Section 4.
5. Black, P. E., editor. Levenshtein distance. *Dictionary of Algorithms and Data Structures*, National Institute of Standards and Technology. https://xlinux.nist.gov/dads/HTML/Levenshtein.html The mean edits in Table 7 use this unit-cost distance.
6. The ten revisions and licenses are the links in Table 2. The same list is in `data/sources.md`.
7. Hindle, A., Barr, E. T., Gabel, M., Su, Z., and Devanbu, P. On the Naturalness of Software. *Communications of the ACM*, 59(5), 122–131, 2016. https://dl.acm.org/doi/10.1145/2902362 Section 9 uses this for the repetition in local Python patterns. The citation is the journal version, not the earlier preprint.

I used AI tools to verify the results, format this report, and help with some tests.

## Appendix. Reproduction

### A.1 Software and revision

These tables match the frequency-with-backoff results from revision `dafbaec`. Check out that revision before the training commands if you want the same percentages again. Later scoring changes are not part of these numbers. Python 3.12 is enough. RapidFuzz 3.14.6 is used by the edit-distance test, and Matplotlib 3.11.2 draws the figures. The editor itself uses the standard library.

### A.2 Commands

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

Open http://127.0.0.1:8765. If the model files are already in the repository, the install and the last command are enough to open the editor. A full rebuild downloads the ten projects and replaces the generated files.

### A.3 How the extra counts were calculated

Table 3 counts the next filtered token after each matching sequence, file by file, including across line breaks inside one file. The shares in that table are the winning count divided by the number of continuations. The 72,017 unseen targets are test tokens whose string does not appear anywhere in the training tokens, using the same filtered tokenizer as the word model. The 6.81 and 6.72 edits divide each model’s total edit distance by its wrong guesses. Table 11 runs the same word scorer at n=5 and n=10 and groups the hits by test project. The token-type rates use Python’s `NAME` tokens, excluding keywords, as identifiers, and `OP` tokens as operators and punctuation. The keyword accuracy is reported without a separate denominator.
