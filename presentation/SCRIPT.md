# Speaker script

Target: 4 minutes 45 seconds. This script has not been rehearsed out loud. Read the screen if a live suggestion differs.

## 0:00–0:25 Introduction

[Show slide 1, then slide 2.]

I'm Thanmay Gopal. This is Mini-Copilot, for COSC 329. The question is whether a small statistical model can suggest the next Python token without calling a large language model. The input is the code already typed. The output is one next token.

## 0:25–0:55 Dataset

[Slides 3 and 4.]

I collected ten public Python libraries: requests, Flask, Click, rich, Typer, httpx, attrs, schedule, python-dotenv, and alive-progress. There are 1,248 Python files. The split is by whole repository, so a project is never in both train and test. That gives 884 training files, 70.83 percent, and 364 test files. The token count is not 70/30. Rich is in the test set, and it is about half of the test tokens.

## 0:55–1:40 Methods

[Slides 5, 6, and 7.]

A word n-gram counts what token usually follows the previous tokens. Order n looks at up to n minus 1 tokens. If that exact history was never seen, backoff drops tokens from the left until a history that was counted, and the last step is the most common token overall.

A letter n-gram does the same thing with characters, then spells until it reaches a token boundary. Being right about the next character is a separate diagnostic. It is not the score I compare.

The AST model looks at the last 60 lines. It tries to recover a tree by closing brackets and adding pass after a colon. The features are the node type, the last keyword, the open bracket, whether we are after a dot, and the previous token. If the tree cannot be recovered, the slot is unparsed and it still guesses. The grammar check in the editor does not change that guess, and a guess can be grammatically possible and still be the wrong token.

## 1:40–2:30 Results

[Slides 8, 9, and 10.]

Every model was scored on the same 468,931 held-out tokens. Accuracy is an exact match. Edit distance is Levenshtein, and a wrong or empty guess stays in the average.

The word 10-gram is the best exact match, at 31.14 percent. The word 5-gram is almost as accurate, 30.58 percent, and it has the best edit distance, 4.66. From n equals 5 to n equals 10 the accuracy barely moves, and at n equals 10 about 94 percent of word predictions back off to a shorter context. Only about 5.5 percent actually matched nine previous tokens.

The best letter model, n equals 10, is 24.39 percent on whole tokens, and it leaves about 21 percent of positions empty. Letter n equals 1 is zero, because the most common character is a space, so it never starts a token. The 62.7 percent figure is next-character accuracy. I am not ranking it against these token scores.

The AST model is 22.78 percent, with edit distance 4.83. It loses to the word models from n equals 3 upward. On a sample, most cursors stayed unparsed, so the structural slot often was not there.

## 2:30–4:15 Editor

[Leave the slides. The editor is already open at http://127.0.0.1:8765. The picker is on word-ngram-n10. The buffer is empty.]

This is the local editor. It loads the saved models. It does not train, and it does not call a language model.

[Type `for item in ` including the trailing space. Wait until the ghost text settles.]

The input is this prefix. The ghost text is the output. On the check, the word model said value. The comparison strip shows values for the letter model and result for the AST model. These are not labeled correct or incorrect, because this line is not one of the held-out test positions.

[Point at the inspector.]

The probability is the count of that token divided by the counts at the matched context. For the letter model the label says first-character probability, because that number is only the first character. Backoff says whether a shorter context was used.

[Switch the picker to letter-ngram-n10. Wait. Press Tab.]

Tab inserts values, because that is what the letter model spelled and it continues the line.

[Select all, delete. Type `if x ==` with no space after the equals signs.]

Here the word model says 0 and backoff is on. The letter model often returns nothing. That empty result is a real miss, and in the experiment an empty guess counts as wrong.

[Switch to ast-syntax on that same line, or go back to `for item in ` if the AST request is slow.]

The AST row has two different checks. Lexical next token means the tokenizer accepts the guess as one token. Grammar recovery means the same repair used for the tree could parse the prefix plus that guess. On `for item in `, the check run said the guess was a lexical token and grammar recovery failed, and the slot was unparsed. Recovery failed does not mean the suggestion is forbidden. It means the fragment is still not a finished program. I do not treat syntax_ok as "this is the right token."

## 4:15–4:45 Close

[Slides 12 and 13.]

The models do not predict indentation or comments. The test set is heavier than the training set because rich is held out. The AST recovery does not save most incomplete lines. I would not call 31 percent a finished coding assistant. It is enough to see that a word n-gram with backoff beats both the letter speller and this AST baseline on exact match, and that extra context past n equals 5 adds very little.

The report is due December 13. I'm Thanmay Gopal.

[Stop at 4:45.]
