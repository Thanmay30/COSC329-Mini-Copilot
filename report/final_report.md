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
| 2. Dataset and experimental split | 1 |
| 3. Training the n-gram models | 2 |
| 4. Syntax recovery and evaluation | 3 |
| 5. Mini-Copilot editor | 3 |
| 6. Experimental results | 4 |
| 7. Implementation and testing | 7 |
| 8. Coding with the two models | 7 |
| 9. Discussion | 8 |
| 10. Limitations and future work | 8 |
| 11. Conclusion | 9 |
| 12. References | 9 |
| Appendix. Reproduction | 9 |

## 1. Introduction and model selection

When I was trying the editor, I typed a space after `for item` and both the word and letter models suggested `in`. That was the word I was about to type. Near the end of the same function I pressed space after `return`, and both suggested `self`. I needed `total`. I had already been using it to keep the sum.

Both guesses came from counts in the training files. Only one of them was useful while I was typing. That difference is what I used to decide which model I would actually leave on.

I built a small Python completion system with word n-grams, letter n-grams, and a model that uses Python’s abstract syntax tree. I trained on seven public libraries and tested on three the models had never seen. A token is one piece of code: a name such as `total`, a keyword such as `return`, or an operator such as `+=`. The context is the code before the cursor. The target is the token that really comes next. Order n may look at up to n−1 earlier tokens. Backoff means dropping the oldest token when that exact sequence was never counted. Each guess saw only the code before that token.

Word n=10 was my choice for the editor. The gap between it and word n=5 is smaller than the ranking first suggests. It was right on 2,625 more of the 468,931 test tokens, 146,023 against 143,398, which is 31.14% against 30.58%. The average guess got 0.031 edits worse, 4.693 against 4.662. I still want the exact matches. Tab inserts the whole suggestion at once, so a token that is exactly right is the one I can take without thinking. The percentage still hides the line that bothered me. After `return ` I had to look at `self`, decide it was wrong, and type `total` myself.

Table 1. The four models I compared most closely. Every row uses the same 468,931 test positions.

| Model | Accuracy | Mean edits | Why I looked at it |
| --- | ---: | ---: | --- |
| Word n=10 | **31.14%** | 4.693 | Most exact matches |
| Word n=5 | 30.58% | **4.662** | Smallest average edit |
| Letter n=10 | 24.39% | 6.229 | Best letter model on whole tokens |
| AST | 22.82% | 4.837 | Uses the shape of the code |

## 2. Dataset and experimental split

I stayed with Python so one tokenizer and one parser could read everything. The ten projects are public web libraries, command-line tools, and HTTP clients. The styles differ, and they are still libraries. I did not have application code in the set.

I split by project rather than by file. Files from the same repository share names, helpers, and habits. If the same project had landed in both sets, the model could learn those names and then get credit for guessing them on a file it had, in effect, already seen. Keeping each project on one side is closer to the situation I cared about: opening a codebase the model was not trained on. My script tried all 120 ways to choose seven training projects and kept the split closest to 70% of the files.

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

The file split is close to the target I set: 884 training files (70.83%) and 364 test files (29.17%). Counted in tokens, the test side is larger. Training has 412,231 tokens (46.78%) and the test has 468,931 (53.22%). Rich alone is 246,682 tokens, 52.6% of the test set. The reported accuracy is an average over tokens, not over projects, so Rich pulls the headline number more than Click and HTTPX together.

All 1,248 files could be read. After filtering, 128 training files and 10 test files had nothing left. The only files that were identical on both sides were empty. A file that had been copied and then edited a little would slip past that check.

## 3. Training the n-gram models

I trained by counting what followed each bit of code, one file at a time. A count was not allowed to run off the end of one file and into the next.

### Words

The tokenizer kept names, numbers, strings, operators, punctuation, and pieces of formatted strings. I dropped comments, indentation, line breaks, and end-of-file markers.

Order n may look at up to n−1 earlier tokens. Order 1 ignores the prefix and always picks the most common token in training. Order 10 may look at the previous nine tokens. If that exact sequence has never been seen, the model drops the oldest token and tries again.

I looked for `if x ==` in the training files and found no continuation. The shorter sequence `x ==` did occur, 18 times, and `0` was the next token in 6 of those. The model does not know that zero is common in comparisons, and it does not know what `x` is. It answers `0` because that was the most frequent continuation of the shorter context. That is both the simplicity and the limit of the word model. It can make a sensible suggestion without knowing what the code is for.

Table 3. Three sequences I counted in the training files.

| Previous tokens | Cases | Top choice | How often |
| --- | ---: | --- | --- |
| `for item` | 23 | `in` | 22 of 23 |
| `for item in` | 22 | `value` | 4 of 22 |
| `x ==` | 18 | `0` | 6 of 18 |

After `for item in`, `value` and `completions` were tied at four each. The tie goes to whichever token comes later in alphabetical order, so the recorded choice is `value`.

The scores in Table 6 use that observed winner, with backoff when the long history is missing. I also tried add-one smoothing on a made-up table of 10 tokens and 5 words. An unseen word gets probability 1/16. That check is a unit test. It is not what produced Table 6. The saved word file keeps the winning continuation, its count, and the total for each history. Backoff can handle an unfamiliar sequence of tokens the model has already seen. It cannot spell a token that never appeared in training.

### Letters

The letter model counts characters, including spaces and newlines, up to n−1 of them. It guesses a character, sticks it on, and keeps going until a token boundary, a space outside a string, or 80 characters. It is not told how long the real token is. The probability and the backoff for a letter model describe only that first character.

The two families use the same idea, but the same order is not the same amount of context. Nine earlier tokens can cover a short Python phrase. Nine earlier characters may not finish the name I am typing, and every one of those characters has to be right. An early mistake also stays in the string the letter model is still building.

## 4. Syntax recovery and evaluation

Counting previous tokens works when the same short patterns keep showing up. Two pieces of Python can have a similar shape without sharing the same names. I added an AST model to see whether that shape would help predict the next token.

The difficulty is that the parser wants a finished line, and I usually want a suggestion before the line is finished. The syntax model reads at most the last 60 lines. It drops a half-typed name, keeps a finished keyword, closes open brackets, and adds an indented `pass` after a colon that has no body yet. If the parser still fails, it drops lines from the top of that window and tries again. All of that happens on a copy. For `values = [1, 2`, adding a `]` lets the parser see a list. The same check accepts `]` and rejects `)`. The prefix `for item in ` still has no recovered structure.

Five clues describe the spot: the recovered structure, the last keyword, the innermost open bracket, whether the code ends in a dot, and the previous token. If nothing parses, the first clue is `unparsed`. An unfamiliar combination falls back to the clues without the previous token, then to the previous token alone, then to the most common token in training. After the model picks the most frequent continuation, it checks whether Python accepts that string as a token and whether the repaired code parses. On the scored run those checks are labels. They do not replace a bad guess.

A syntax check that passes is not the same as a useful suggestion. `return self` can be legal Python and still be the wrong ending for the function I am writing. I can see the check in the editor. The prediction stays what the counts picked.

Each test file was walked token by token. The model saw the original code up to the token and no further. If it guessed wrong, I did not leave the wrong token in the file for the next question. Producing a guess on a finished file is also not the same problem as producing one while the file is still being typed. In the editor the cursor can sit in the middle of a name or after an unfinished expression, which is why the recovery step exists at all.

Accuracy is exact matches divided by all 468,931 positions, blanks included. Mean edit distance is the average number of single-character insertions, deletions, and substitutions needed to turn the guess into the answer. Each edit costs one. That is unit-cost Levenshtein distance.

Table 4. What the two scores do to the target `value`.

| Prediction | Exact match | Edit distance | What happened |
| --- | --- | ---: | --- |
| `value` | Yes | 0 | Every character matches. |
| `values` | No | 1 | The extra s has to be deleted. |
| Empty | No | 5 | All five characters have to be inserted. |

## 5. Mini-Copilot editor

The editor loads word n=10, letter n=10, and the AST model. I can switch models without retyping the line. The page receives the text and the cursor, and the suggestion is computed only from the text before the cursor. Seeing the three guesses side by side is the point. A difference that would disappear if I used only one model stays visible.

![Editor after def add( with a closing parenthesis from all three models](assets/editor-def-add.png)

Figure 1. After `def add(`, all three models suggested `)`. The grey mark is the preview. Tab inserts it. Escape clears it and leaves the code as I typed it.

![Editor after for item in with value, values and result](assets/editor-running-example.png)

Figure 2. After `for item in ` with the space, the word model suggested `value`, the letter model suggested `values`, and the AST model suggested `result`. The word model was the one selected. Same prefix, three different names.

![AST model selected after for item in, with recovery failed](assets/editor-ast-for-item.png)

Figure 3. The same prefix with the AST model selected. The comparison row is unchanged. The inspector says grammar recovery failed, so `result` is not coming from a parsed loop.

If I then type `va`, the grey text is only `lue` for the word model and `lues` for the letter model. The editor does not insert letters that are already on the screen. If I type `ra`, both previews disappear, because neither suggestion starts that way.

Names that already appear in the file are a separate list. I can pick one with the mouse or with Alt and a number. They are not the grey text, and they are not what the accuracy score counts. After `return `, the grey text can still be `self` while that side list offers `total`.

The inspector’s probability for the letter model is the probability of the first character, not of the finished word.

The prefixes below are not the summing function in Section 8, and they are not scored test questions. They are what the editor returned with the same three models loaded.

![Empty editor with a closing parenthesis, an empty letter suggestion, and import](assets/editor-empty.png)

Figure 4. On an empty file the word model suggested `)`, the letter model had nothing to insert, and the AST model suggested `import`. The inspector records backoff to order 1, which is the most common training token, not a guess about this file.

After `def ` the word model and the AST model both suggested `main`. The letter model started spelling `test_script`. After `if x ==` the word model backed off and suggested `0`, the same continuation I counted in Table 3. The letter model was empty again. The AST model suggested `"__main__"`, and that prefix still did not parse. A suggestion can appear even when the line is not valid Python yet.

Table 5. What the three models returned on the prefixes I tried in the editor. These rows are not held-out test questions, and they are not the summing function in Section 8.

| Prefix | Word n=10 | Letter n=10 | AST |
| --- | --- | --- | --- |
| Empty file | `)` | nothing | `import` |
| `def add(` | `)` | `)` | `)` |
| `for item in ` | `value` | `values` | `result` |
| `def ` | `main` | `test_script` | `main` |
| `if x ==` | `0` | nothing | `"__main__"` |

## 6. Experimental results

Word n=10 has the most exact matches. Word n=5 has the lowest mean edit distance. I did not understand that until I looked only at the mistakes. A wrong guess from word n=10 takes 6.81 edits to repair. A wrong guess from word n=5 takes 6.72. So n=10 is wrong less often, and the misses it still makes are a little farther from the answer. Table 6 averages those misses together with the correct guesses, which cost zero. One metric says how often the whole token is right. The other says how far the mistakes are. For this editor I still treat the exact match as the main result, because that is the suggestion Tab can accept in one key.

Table 6. Next-token results. Each row is 468,931 positions, and a blank guess stays in the denominator.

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

Higher accuracy is better. Lower mean edits are better. Percentages are rounded to two decimals and mean edits to three. A rate that is positive but below 0.01% is written <0.01%. The unrounded files are `results/evaluation.csv` and `results/ast_evaluation.csv`. The 6.81 and 6.72 figures come from dividing each model’s total edit distance by its number of wrong guesses.

Coverage is how often the model typed something. Backoff is how often it had to use a shorter history than the prefix allowed. For letters, that is only the first character. For the AST, 25.34% means a shorter combination of the five clues. An unparsed prefix can still match all five clues, so those two rates answer different questions.

![Accuracy of word and letter models as n grows](assets/accuracy_vs_n.png)

Figure 5. The word curve sits above the letter curve at every order. Most of the word model’s gain is already there by n=5. From n=5 to n=10 it only moves from 30.58% to 31.14%. The letter model moves from 16.40% to 24.39% and is still rising at the right edge.

Moving from n=1 to n=3 changed the word model much more than moving from n=5 to n=10. By n=5, most of the gain in this experiment was already there. The backoff rate explains why the last orders add so little. At n=10 the word model shortened its history on 94.12% of predictions. Being allowed to look at nine earlier tokens did not mean those nine-token patterns were in the training files. The letter curve is still rising at n=10, so I cannot tell whether a higher order would have done better. I stopped at 10 because that is as far as I trained.

![Mean edit distance of word and letter models](assets/edit_distance_vs_n.png)

Figure 6. Letter n=2 sits far above the others, at 23.859 edits. The word models stay between 4.662 and 4.922. Letter accuracy rises from n=3 to n=4, and the mean distance rises too. Fewer wrong tokens can still be farther from the answer when the wrong strings get longer.

The letter n=2 distance is easier to believe once I look at one saved guess. With only one previous character, the model sometimes bounced between two characters until it hit the 80-character cap. In Click’s `aliases.py`, at index 160, the expected token was a single period. The guess had grown to 80 characters. Exact match counts that as one miss. Edit distance says how bad the miss was: turning the string into a period cost 80 edits.

![Accuracy and edit distance for four selected models](assets/model_comparison.png)

Figure 7. Letter n=10 beats the AST model on exact match, 24.39% against 22.82%. The AST model is closer in characters, 4.837 edits against 6.229. A missing letter and a long repeated string are both one miss. The edit distance is what tells them apart. I never measured whether either one saved me time.

![How often each model returned a token](assets/coverage_vs_n.png)

Figure 8. The word model returned a token at every position. Letter n=10 did so on 78.95% of positions. The empty ones still count as misses. That matches what I felt in the editor. The letter model was quiet in places where the word model still had a guess.

Letter n=1 always predicts a space, because a space is its most common next character: 732,756 of 2,986,565 training characters. A space ends the token immediately, so the finished guess is empty and the accuracy is 0.00%. On a separate check, letter n=10 got the next character right 62.71% of the time, over 3,260,303 characters. That denominator is characters, not the 468,931 tokens. The 24.39% whole-token score is the one the editor needs, because a usable completion is a finished token. A correct first character can still be ruined by a wrong ending.

![How often the models had to shorten their history](assets/backoff_vs_n.png)

Figure 9. At n=10 the word model backed off on 94.12% of positions, and the letter model backed off on 44.55% of first characters. Short prefixes at the start of a file are included, so order 10 is not always available.

![How many AST prefixes recovered a structure](assets/ast_recovery.png)

Figure 10. The AST model recovered a structure at 164,916 positions and left 304,015 unparsed, which is 64.83%. The 25.34% backoff in Table 6 is the share of predictions that used fewer clues. A prefix can be unparsed and still use the full set of clues.

Table 7. One sample of 11,897 positions, every 40th token starting at index 0 in each test file. This is not the full test.

| Prefix type | Positions | AST correct | Word n=10 correct | Gap in points |
| --- | ---: | ---: | ---: | ---: |
| Recovered | 4,393 | 1,055 (24.02%) | 1,100 (25.04%) | 1.02 |
| Unparsed | 7,504 | 1,378 (18.36%) | 2,309 (30.77%) | 12.41 |

When a structure was recovered, the word model was ahead by 45 tokens. On unparsed prefixes the gap was much wider. The two groups are different pieces of code, so I cannot read that gap as proof that a better parser would have closed it. It does tell me that syntax recovery is worth working on before I conclude that structure is less useful than token counts.

## 7. Implementation and testing

I kept implementation correctness separate from whether a suggestion is the one I wanted. A guess can be the wrong name for my function and still be exactly what the counts say. `self` after `return` is that kind of result. The unit tests ask whether the program does what I think it does. The held-out set asks how often that behaviour matches the next token.

Table 8. What I checked on the saved models and in the editor.

| Check | What had to happen | What I saw |
| --- | --- | --- |
| Unit tests | Every assertion passes once the data are restored | 83 passed, none skipped |
| Dataset | No project is in both sets | 7 training projects, 884 files; 3 test projects, 364 files |
| Reported scores | Correct guesses divided by 468,931 | All 21 ratios match the CSV files to six decimals |
| Syntax recovery | Only the matching closer should pass | For `values = [1, 2`, `]` passed and `)` failed |
| Editor keys | Tab adds only the missing letters. Escape leaves the code alone | Both worked with the editor focused |
| Old suggestions | A shortcut should ignore a stale choice | After `for item in z`, Alt+1 left the line ending in `z` |

Before the data are restored, 82 tests pass and the dataset test is skipped. Figures 1 to 4 show the editor at the prefixes in Table 5. The keyboard checks are separate from those screenshots. None of them changes the score on the 468,931 tokens.

The stale-suggestion check matters because the code can change before I accept a guess. A suggestion that fit the previous cursor can be wrong one character later. After `for item in z`, Alt+1 left the `z` in place. I did not want an older choice written over a key I had just pressed.

## 8. Coding with the two models

I tried word n=10 and letter n=10 on one function that adds up a list of numbers. I used the same function for both models so I could compare them on a task I already knew how to finish. This is the part I trust most, because I was the one typing.

The loop was easy. After `for item ` both models suggested `in`. If I had already typed the `i`, Tab filled in the `n` and nothing else. I was finishing a word, not accepting a whole idea.

The letter model helped once in a way the word model did not. I had typed `total +` and I wanted `+=`. The letter model suggested `=`. The word model suggested `1`. Python stores `+=` as a single token, so I was already halfway through the token the offline test would have scored as a whole. Table 6 always starts at a token boundary. It never asks the model to finish a token I have started. That is why the letter model can feel more useful in the editor than its 24.39% suggests.

The return line is the one I keep coming back to. I wanted `return total`. Both models put `self` in the grey text. The side list of names I had already used could offer `total`, but that list is not the suggestion and it is not what the score counts. I ignored `self` and typed the name.

More suggestions did not always make coding easier. `in` was something I could take immediately. `self` was one more thing I had to notice and reject. I would still keep the word model on. It suggested something more often, and its test score is higher. The letter model was quiet in several places. Less noise, and also less help, except for that one `+=`.

The change I would want next is the names inside the function I am writing. In this example, knowing that I had already introduced `total` would have helped more than knowing that `self` often follows `return` in other people’s code.

## 9. Discussion

I went back to the training counts because `self` after `return` felt unfair. `total` appears 100 times in the training tokens. It never appears as the token right after `return`. Of the 2,707 tokens that do follow `return`, `self` is the most common, 256 times. Both models suggesting `self` is what those counts predict. My function had already introduced `total`. Once the matched history is only `return`, the tables do not look back at that.

I also checked the pair `item` then `return` in the training files. That check is an illustration. It is not the exact line from the function I typed. The pair has no recorded next token, so the model drops `item` and answers from `return` alone. The result is `self` again.

The 31.14% headline mixes easy symbols with hard names. Operators and punctuation are 239,608 of the 468,931 test positions, 51.10%. Identifiers are 122,437, 26.11%. On the word n=10 predictions, those symbols were right 44.94% of the time (107,683 of 239,608). Keywords were right 33.43% of the time. Identifiers, the `NAME` tokens that are not keywords, were right 18.42% of the time (22,555 of 122,437). Closing a bracket is often a local pattern. Choosing the variable usually needs something about what the function is doing. If I am trying to finish a name, 18.42% is the number that matches the editor. `in`, `=`, and `)` felt easier because that is where the hits are.

The same split shows up on held-out lines in Click, not only in my function. After `self` inside `__init__` in `aliases.py`, the AST model suggested `.` and that was the next token. One token later, after `self.`, it suggested `invoke`. The file had `path`. After a bare `from ` in `conf.py`, it suggested `.` and the next token was `pallets_sphinx_themes`. It could close `get_version("Click"` with `)`, which was right. It could not name the thing after a dot or after `from`.

Short histories work as far as they do because code repeats. `for item` is followed by `in` in 22 of 23 training cases. Hindle, Barr, Gabel, Su, and Devanbu described that kind of local repetition in source code. In this experiment the repeated patterns were predictable, and the unfamiliar names were not. My own backoff rate is the limit of that idea. The word model is allowed to look at nine earlier tokens, and 94.12% of the time that long prefix is missing.

The extra accuracy of n=10 is not spread across the test set.

Table 9. Exact matches by test project, scored with the same positions at both orders.

| Project | Targets | Word n=5 | Word n=10 | Change |
| --- | ---: | ---: | ---: | ---: |
| Click | 140,794 | 64,740 (45.98%) | 67,280 (47.79%) | +2,540 |
| Rich | 246,682 | 53,457 (21.67%) | 53,618 (21.74%) | +161 |
| HTTPX | 81,455 | 25,201 (30.94%) | 25,125 (30.85%) | −76 |
| Combined | 468,931 | 143,398 (30.58%) | 146,023 (31.14%) | +2,625 |

Click supplies 2,540 of the 2,625 extra hits. Rich is more than half the test tokens and barely moves. On HTTPX the shorter model is slightly ahead. A longer history helped on this collection, and it helped mostly in one project. I would not assume n=10 is the best order for every Python project. I would have missed that split if I had only looked at 31.14%.

## 10. Limitations and future work

The number in Table 6 is the first guess at each kept token in three existing projects. It does not say whether I would have accepted that guess, or whether another legal token would have been just as good. A name I pick from the side list is not counted as a hit. Section 8 is one function. I did not count how often I pressed Tab, and I am not claiming the suggestions saved me time.

I chose n=10 after seeing these test scores. There is no separate validation set, so I do not know whether the same order would win on another three projects. Next time I would pick the order on projects that are not these three, then score that choice once.

Comments, indentation, and line breaks are removed before counting, so the models never try to predict them. A token that never appears in training cannot be an exact match. The add-one check only gives an unseen word a little probability in a toy table. The saved models still cannot spell a word they have never counted.

The syntax check can tell me that `]` fits `values = [1, 2` and `)` does not. On the scored run it labels the guess. It does not replace it. `)` was what I wanted after `def add(`. `self` was legal-looking after `return `, and it was not what I needed. I did not run five-fold cross-validation, and I did not blend the word model with the AST model into one list. This individual project stops at the three families.

The changes I would make follow from those results. I would let a name I had already used in the file outrank `self`. I would stop a letter string that starts repeating, the way the period in `aliases.py` ran to 80 characters. I would spend more time on prefixes that stay unparsed, 304,015 of them on the full test, before deciding that structure cannot help. And I would choose the order on projects I do not then use as the final score.

## 11. Conclusion

I would keep word n=10 as the default. It had the most exact matches on the three test projects, and it was the model that kept offering something while I typed. The letter model was useful once, when I had already started `+=` and it offered the missing `=`.

What stayed with me is where the guesses stopped being useful. The models could finish a familiar pattern such as `for item ` with `in`. They could not see that `return ` should be followed by `total` in the function I was writing. The next change I would make is to use the names from that function. The model did not need more examples of what usually follows `return`. It needed a way to notice that `total` was the name I was already using.

## 12. References

1. The course brief for this project is at https://cmps-people.ok.ubc.ca/bowenhui/analytics/project.html
2. Jurafsky, D., and Martin, J. H. N-gram Language Models. *Speech and Language Processing*, chapter 3. https://web.stanford.edu/~jurafsky/slp3/3.pdf The backoff step in Section 3 is the one described there.
3. Python Software Foundation. Tokenizing Python source. https://docs.python.org/3.12/library/tokenize.html This is the tokenizer behind Section 3.
4. Python Software Foundation. Abstract syntax trees. https://docs.python.org/3.12/library/ast.html This is the parser behind Section 4.
5. Black, P. E., editor. Levenshtein distance. *Dictionary of Algorithms and Data Structures*, National Institute of Standards and Technology. https://xlinux.nist.gov/dads/HTML/Levenshtein.html The mean edits in Table 6 use this unit-cost distance.
6. The ten revisions and licenses are the links in Table 2. The same list is in `data/sources.md`.
7. Hindle, A., Barr, E. T., Gabel, M., Su, Z., and Devanbu, P. On the Naturalness of Software. *Communications of the ACM*, 59(5), 122–131, 2016. https://dl.acm.org/doi/10.1145/2902362 The short patterns in Section 9 are the kind of repetition this paper describes. My backoff rate is the part that repetition does not cover.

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

Table 3 counts the next filtered token after each matching sequence, file by file, including across line breaks inside one file. The 6.81 and 6.72 edits divide each model’s total edit distance by its wrong guesses. Table 9 runs the same word scorer at n=5 and n=10 and groups the hits by test project. The token-type rates use Python’s `NAME` tokens, excluding keywords, as identifiers, and `OP` tokens as operators and punctuation.
