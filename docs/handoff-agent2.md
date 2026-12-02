# Agent 2 handoff

The AST model predicts the next kept Python token, the same target as the word n-grams. It does not parse the answer. The true token is never an input. `models/manifest.json` was not edited. The lead should register `models/ast_model.pkl`. The class is `src.ast_model.AstPredictor` and its `model_id` is `ast-syntax`.

## Context key

Training and `predict` see only `prefix_window(..., max_lines=60)`. The count tables back off in this order:

1. `(ast_slot, last_keyword, bracket, after_dot, previous_token)`
2. `(ast_slot, last_keyword, bracket, after_dot)`
3. `(previous_token,)`
4. the unigram of tokens seen in AST training

`used_backoff` is true when a shorter key was used. `probability` is the winning count divided by the total at the key that hit. Ties take the higher count, then the lexicographically greater token. `syntax_ok` asks whether `tokenize_prefix(prefix + prediction)` keeps the prefix tokens and then contains the prediction as the next token. A false flag does not replace the argmax.

`ast_slot` is the type name of the deepest recovered node that contains the cursor. If the cursor is past that node but still indented in a suite (`def`, `class`, `if`, `for`, `while`, and the other compound statements), the slot is that statement. A column-0 cursor after a finished statement is `Module`. If recovery fails, the slot is `unparsed`.

`last_keyword` is the last hard keyword in the window. `bracket` is the innermost unclosed `([{`, or `none`. `after_dot` is true when the window ends on a `.` token. `previous_token` is the last kept token.

## Recovery

Applied to that 60-line window only, with the standard-library `ast` module:

1. Drop a trailing partial name, so `foo(ba` is parsed as `foo(`.
2. Append closers for unclosed brackets.
3. If the window ends on a `:` token, append a newline and `pass`. A column-0 `pass` is an IndentationError under `def`, `if`, `for`, `while`, and `class`, so the inserted `pass` is indented one level past the header. Without that indent those headers would not parse.
4. Parse. If it fails, drop lines from the front and try again. A suffix whose first real line is indented cannot be a module, so that suffix is skipped. Dropping the trailing name can leave whitespace, and that empty module is still tried.
5. If nothing parses, the slot is `unparsed` and the model still predicts from the scanner features.

There is no tree-sitter parse and no gold AST of the rest of the file.

## Result

Full test set. 364 test files, 0 skipped, 468931 predictions. That is the same denominator as the Week 9 word models. Training was 884 files, 412231 tokens, 0 skipped.

| | |
| --- | --- |
| Accuracy | 0.227825 |
| Mean edit distance | 4.831043 |
| Coverage | 1.000000 |
| Backoff rate | 0.253378 |
| Mean latency | 2.026797 ms |
| Unparsed positions | 304370 (0.649072) |

The AST model loses to the word n-grams that matter. Week 9 word n=10 accuracy on this test set was 0.3114, and word n=3 was 0.2718. AST accuracy is 0.227825, above word n=2 (0.1849) and below n=3. Mean edit distance 4.831043 is worse than the Week 9 word n=5 figure of 4.6619 and about the same as word n=2 (4.8376).

About 65% of cursors never become a parse. The cursor is in the middle of an expression these recovery rules cannot finish. The key then has one previous token and the slot `unparsed`. That is a syntax-tagged bigram with backoff, not a 10-token history.

Parse failure does not drop the prediction. The slot is `unparsed`, the shorter keys and the unigram still fire, and coverage is 1 because the unigram is populated. Empty predictions are not how failure is represented. `predict("def add(")` and `predict("for item in ")` return a `Prediction` and do not raise.

`ast.parse` can warn about invalid escape sequences in corpus regex strings. Those warnings are ignored. They do not change the tree or the argmax. The table above is from the run that wrote `results/ast_evaluation.csv`.

## Commands

```bash
.venv/bin/python tests/test_ast.py
.venv/bin/python tests/test_shared.py
.venv/bin/python -u -m src.ast_model
```

Both test modules passed. The evaluation command wrote `results/ast_evaluation.csv`, `models/ast_model.pkl`, and the first copy of `results/ast_examples.md`. The examples file was regenerated from that same pickle so the five rows are distinct. One of them is the miss `self.` to `invoke` when the true token is `path`.
