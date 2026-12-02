# Presentation slide transcript

Visible slide text extracted from `index.html`. The charts are listed by their alt text; the files themselves remain in `results/figures/`.

## Slide 1

thanmay_gopal.py individual COSC 329 · Learning Analytics · UBC Okanagan Mini-Copilot Next-token prediction for Python. No large language model. Thanmay Gopal 2 December 2026 · about 4 minutes 45 seconds Thanmay Gopal COSC 329 · UBC Okanagan ← → 1 / 13

## Slide 2

purpose.py 0:00–0:25 Purpose Guess the next Python token. Input The code already typed. The model does not see the answer, later tokens, or a parse of later code. Output One next kept token. Comments, newlines, and indentation are not targets. Letter n-grams n = 1 through 10. Spell one token from characters. Word n-grams n = 1 through 10. Predict the next token from earlier tokens. AST model Prefix syntax. Token accuracy 0.2278 on the same test tokens. Thanmay Gopal COSC 329 · UBC Okanagan ← → 2 / 13

## Slide 3

data/sources.md 0:25–0:55 Dataset 10 repositories. Split by project. Train requests flask typer attrs schedule python-dotenv alive-progress Test click rich httpx No project directory is on both sides. Licenses are in data/sources.md (Apache-2.0, BSD-3-Clause, MIT). Thanmay Gopal COSC 329 · UBC Okanagan ← → 3 / 13

## Slide 4

split-info.txt 0:25–0:55 Split 70/30 is a file count, not a byte count. 1,248 Python files 884 train · 70.83% 364 test · 29.17% Bytes Train about 2.99 MB . Test about 3.32 MB . Test is larger because rich is held out. Leakage The only byte-identical files across the split are empty __init__.py files and one empty script. They carry no code. Thanmay Gopal COSC 329 · UBC Okanagan ← → 4 / 13

## Slide 5

target.py 0:55–1:40 Shared question What is the next kept Python token? Positions come from the full held-out file, so the true token is known. The model receives only the prefix before that token. Kept tokens From tokenize.generate_tokens , after dropping the encoding marker, comments, newlines, indentation, and the end marker. Not the same score A letter model that gets the next character right is not counted as right in the primary table. It has to spell the token. Thanmay Gopal COSC 329 · UBC Okanagan ← → 5 / 13

## Slide 6

letter_ngram.py · word_ngram.py 0:55–1:40 Letter and word Count tables, n = 1 through 10, with backoff. Word Context is the previous kept tokens. Prediction is the next token. On this test set, n=10 is the highest exact match, 0.3114. Letter Context is recent characters. The primary score is the spelled token, not the next character. Best letter model: n=10, token accuracy 0.2439. Backoff keeps the longest context that was seen. If none was seen, the unigram is used. For a word model, the probability is that winning token’s count divided by the bucket total. For a letter model, the same fields describe the first character only. Thanmay Gopal COSC 329 · UBC Okanagan ← → 6 / 13

## Slide 7

ast_model.py 0:55–1:40 AST · scored 2 Dec 2026 Syntax from the prefix. Same next token. What the model actually uses Last 60 lines. Close brackets. Add pass after a trailing colon. The guess is the most common next token for that slot, keyword, bracket, and previous token. A failed recovery still predicts. The grammar check does not replace the guess, and it is not the accuracy score. Status on 2 Dec 2026 Token accuracy: 0.2278 Mean edit distance: 4.8310 Below word n=10 (0.3114). Recovery remained unparsed for 304,370 / 468,931 test positions (64.91%); the model still predicted. tree-sitter is listed in requirements and is not the parser for this project. Thanmay Gopal COSC 329 · UBC Okanagan ← → 7 / 13

## Slide 8

metrics.py 1:40–2:30 Evaluation Same files. Same token positions. Accuracy Exact string matches divided by predictions. Failed and empty predictions stay in the denominator. Mean edit distance Mean Levenshtein distance. Exact matches contribute zero. The function is src.metrics.levenshtein . Twenty n-gram rows plus one AST row, all on 468,931 tokens. Character accuracy is diagnostic. It is not plotted against token accuracy. No threshold is tuned on the test set. The individual option has no cross-validation and no hybrid model. Thanmay Gopal COSC 329 · UBC Okanagan ← → 8 / 13

## Slide 9

results/ 1:40–2:30 Results Same 468,931 tokens. Word n=10 is the best exact match on this test set. Comparable rerun · 2 Dec 2026 · Python token Model Token accuracy Mean edit distance Letter n=1 0.0000 5.0039 Letter n=10 0.2439 6.2295 Word n=1 0.0795 4.9221 Word n=5 0.3058 4.6619 Word n=10 0.3114 4.6927 AST 0.2278 4.8310 How to read it Highest exact match on this test set word n=10 Best edit distance word n=5 Letter character n=10, diagnostic 0.6271 0.6271 is the next character, not the next token. Word accuracy reproduced the Week 9 figures. Accuracy rises quickly through n=5, then barely moves. At n=10, 94% of word predictions back off to a shorter context. n was not chosen on a separate validation split. Thanmay Gopal COSC 329 · UBC Okanagan ← → 9 / 13

## Slide 10

results/figures/ 1:40–2:30 Charts Token accuracy and edit distance, from the CSV. results/figures/accuracy_vs_n.png . Letter and word token accuracy versus n. Character accuracy stays off this chart. [Chart: Token accuracy versus n for word and letter models] results/figures/edit_distance_vs_n.png . Mean edit distance versus n, same two token lines. [Chart: Mean edit distance versus n for word and letter models] Thanmay Gopal COSC 329 · UBC Okanagan ← → 10 / 13

## Slide 11

editor/ 2:30–4:15 Editor demonstration · API checked 2 Dec 2026 Type the prefix. Read the ghost text. Prefix to type for item in Checked on the running editor: word value , letter values , AST result . Read the screen if it differs. Then show a miss if x == Checked once: word suggested 0 with backoff. Letter returned no token. AST suggested "__main__" and recovery failed. Do not invent a suggestion. Highest exact match on this test set: word n=10. Thanmay Gopal COSC 329 · UBC Okanagan ← → 11 / 13

## Slide 12

KNOWN_LIMITATIONS.md 4:15–4:45 Limitations What the project does not do. Indentation and comments are removed before counting, so they are not predicted. The test set is heavier in bytes because rich is held out. Backoff does not discount counts. Add-k smoothing is not a second system. Letter n=1 token accuracy is 0. The most common character is a space. Spelled tokens are capped at 80 characters. The AST window is the last 60 lines. That limit is also what the editor is designed to use. A guess that does not continue the characters already typed is shown and not inserted. No cross-validation and no hybrid model. Those are outside the individual option. Thanmay Gopal COSC 329 · UBC Okanagan ← → 12 / 13

## Slide 13

status.py 4:15–4:45 Conclusion In place, and still open. Scored on 2 Dec 2026 10 documented repositories and a project split. All 20 n-gram settings scored on one token target. Highest exact match on this test set: word n=10, accuracy 0.3114. Still open AST is scored and loses to the word 10-gram. AST recovery left 64.91% of full-test positions unparsed; fallback still predicted. Report is due 13 December. Final code and report: 13 December 2026, 11:59 PM. Thanmay Gopal · COSC 329 · individual option Thanmay Gopal COSC 329 · UBC Okanagan ← → 13 / 13
