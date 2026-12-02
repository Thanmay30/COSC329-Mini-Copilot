# Speaker script

Target: about 4 minutes 45 seconds. This script has not been rehearsed by Thanmay; leave time to pause and move between windows. Read the screen if a live output differs.

## 0:00–0:25 · Introduction (slides 1–2)

[Show the title. Say your name clearly.]

I'm Thanmay Gopal, and this is Mini-Copilot for COSC 329. I built a small Python autocomplete system that predicts one next token from the code already typed. It compares three statistical approaches, without a hosted language model.

## 0:25–0:55 · Dataset (slides 3–4)

I used ten public Python projects. The split holds out whole repositories: 884 training files and 364 test files, or 70.83 and 29.17 percent by file count. It is not balanced by tokens: the held-out rich project contributes about 52.6 percent of test tokens. That matters when interpreting the score.

## 0:55–1:40 · Models (slides 5–7)

A word n-gram counts which token follows earlier tokens. Order ten can use up to nine previous tokens. If that context was not seen, it backs off to a shorter one, then the unigram.

The letter model uses recent characters and spells until a token boundary. Its next-character score is a separate diagnostic; our main comparison scores complete tokens.

The AST model extracts a recovered syntax slot and scanner features from the last 60 lines. It tries closing open brackets and adding a `pass` after a colon. When recovery fails, it still predicts from fallback features. The editor's lexical check only checks token boundaries; it does not prove the guess is correct or that the program is valid.

## 1:40–2:30 · Evaluation (slides 8–10)

All 21 configurations were scored on the same 468,931 held-out token positions. Accuracy means an exact token match. Mean edit distance uses Levenshtein distance, with empty guesses included.

On this test set, word order ten has the highest exact-match accuracy: 31.14 percent. Word order five is close at 30.58 percent and has the lowest mean edit distance, 4.662. Moving from five to ten adds only about 0.56 percentage points. The best letter model reaches 24.39 percent token accuracy and has empty predictions at some positions. The AST model reaches 22.78 percent. I did not choose the order using a separate validation set, so these are the highest observed test-set results.

## 2:30–4:15 · Editor demonstration (slide 11, then editor)

[Open the editor already running with the three saved models loaded. Reset the buffer. Type `for item in `, including the final space.]

This is the same input for all three models. The word suggestion is `value`; the letter model spells `values`; the AST model says `result`. This is a hand-typed example, so there is no held-out answer label.

[Select `letter-ngram-n10`. Press Tab once.]

Tab accepts the letter model's suggestion. The side panel shows which model produced it. The letter probability is for its first character, not the whole word.

[Select all, delete, and type `if x ==` with no space after the equals signs.]

Here the word model backs off and suggests `0`. The letter model has no suggestion. That is useful to show too: autocomplete can be absent or unhelpful. The AST row suggests `__main__`. Its lexical flag is true, but recovery fails and the slot is unparsed. A tokenizer accepting one token does not make the unfinished comparison valid.

## 4:15–4:45 · Limitations and close (slides 12–13)

The models do not predict indentation or comments, and the repository split leaves a token imbalance. This is a small baseline, not a finished coding assistant. Word n-grams did best on exact token matches, while order five had the best edit distance. The final code and report are due December 13 at 11:59 PM. Thank you.
