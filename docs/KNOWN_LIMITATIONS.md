# Known limitations

These are limits of the submitted project. They belong in the final report.

- The model does not predict indentation or comments. Those tokens are removed before counting.
- The split is about 70/30 by Python file count, not by tokens or bytes. Training has 412,231 kept tokens and testing has 468,931. `rich` is held out and contributes a large share of the test tokens.
- Backoff uses the longest seen context. It does not discount counts. The project does not use add-k or Laplace smoothing. Backoff lets a model fall back to a shorter context that was seen in training. It does not invent an unseen identifier that never appeared as a training token.
- Letter n=1 has no useful complete-token signal when the most common character is whitespace. The spelled token is then empty.
- Letter n=2 can generate long repeated character runs, which raises mean edit distance. On the systematic sample, 2,324 of 11,897 letter n=2 guesses reached the 80-character cap.
- Spelled tokens are capped at 80 characters. The cap is fixed. It is not the length of the true token.
- Python 3.12 splits f-strings into several tokens. The character model still sees raw characters.
- The editor does not suggest inside a string or a comment.
- A prediction that does not continue the characters already typed is shown in the inspector and is not inserted.
- The AST window is the last 60 lines, not the whole file.
- AST recovery is heuristic. Some incomplete calls and headers remain `unparsed`. On the full test set, 304,370 of 468,931 positions (64.9072%) were unparsed.
- `syntax_ok` is a lexical check. `grammar_status` is a recovery parse of the prefix plus the proposed token. A true lexical flag is not proof of valid Python grammar. Neither flag replaces the predicted token.
- `recovery_parse_succeeded` means recovery produced a tree. It does not mean the predicted token is the correct next token.
- No separate validation split was used to choose n. The highest observed exact-match model on this test set is word n=10.
- No cross-validation and no hybrid model. Those belong to the two-person option.
- Week 9 letter "word accuracy" is not comparable to word-model accuracy. It is kept in `results/week9-evaluation.txt` as a record of the earlier measurement.
- Downloaded dataset trees and trained pickle files are excluded from Git. A fresh clone must restore the pinned sources and rebuild the models before the editor can make real predictions.
- Latency numbers in the result tables depend on the machine that ran evaluation. Accuracy, edit distance, coverage, and backoff are the comparison metrics.
- The personal coding reflection in the report is incomplete until Thanmay records his own editor session. Automated checks and browser checks are labeled separately.
