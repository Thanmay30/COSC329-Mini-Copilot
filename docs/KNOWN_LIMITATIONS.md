# Known limitations

These are limits of the project as audited on 2 Dec 2026. They belong in the presentation and final report.

- The model does not predict indentation or comments. Those tokens are removed before counting.
- The test set is heavier in bytes than the training set, because rich is held out. A file-count split was chosen so that no repository sits on both sides.
- Backoff uses the longest seen context. It does not discount counts. Add-k smoothing would not change the argmax whenever the winning token has a positive count, so it is not used as a second system.
- Letter n=1 has almost no token signal. If the most common character is whitespace, the spelled token is empty.
- Spelled tokens are capped at 80 characters. A longer string is truncated, and the edit distance shows that miss. The cap is fixed. It is not the length of the true token.
- Python 3.12 splits f-strings into several tokens. Some escaped braces in f-strings do not appear as their own token. The letter and word models both use that tokenizer, but the character model still sees the raw characters.
- The editor does not suggest inside a string or a comment.
- A prediction that does not continue the characters already typed is shown in the inspector and is not inserted.
- The AST window is the last 60 lines, not the whole file. That is the same window the editor uses. It is a limit, and it is also what keeps prediction fast enough to type against.
- No cross-validation and no hybrid model. Those are outside the individual option.
- Week 9 letter "word accuracy" is not comparable to word-model accuracy. It is kept in `results/week9-evaluation.txt` as a record of the earlier measurement.
- The AST recovery is heuristic. Its sampled unparsed rate is not a full-test estimate, and the result CSV does not include a full-test recovery rate.
- A continuation-diagnostic bug that could discard a proposed trailing identifier before parsing was corrected and regression-tested. Candidate recovery still does not establish semantic correctness.
- The GitHub repository excludes downloaded dataset trees and trained pickle files. Fresh clones must restore pinned sources and rebuild before real-model predictions can be demonstrated.
