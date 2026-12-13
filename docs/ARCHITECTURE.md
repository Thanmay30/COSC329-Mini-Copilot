# Architecture

Mini-Copilot predicts the next Python token with three local model families. Nothing in the prediction path calls a large language model.

## Data flow

1. `data/raw/project-01` through `project-10` are the cloned repositories.
2. `src/prepare_dataset.py` copies `.py` files into `data/processed/train` and `data/processed/test`. A project is entirely on one side.
3. Training reads only the train directory. Evaluation reads only the test directory.
4. `parse_source` in `src/examples.py` lists the tokens that every model is scored on.
5. Trained models are saved under `models/` and loaded by the editor. The editor does not train on startup.

## Shared types

`Prediction` and `Suggestion` live in `src/predictor.py`.

A predictor is any object with `model_id` and `predict(source_prefix) -> Prediction`.

`suggest()` strips a half-typed name or number, calls `predict` on the code before that fragment, and returns the suffix that Tab should insert. If the prediction does not continue what was already typed, `insert_text` is empty and the inspector can still show `full_token`.

## Token definition

Kept tokens are the strings produced by `tokenize.generate_tokens`, excluding encoding markers, comments, newlines, indentation, and the end marker. That is the same filter as `src/word_ngram.py`.

Consequences that are easy to miss:

- Indentation is not a prediction target.
- In Python 3.12 an f-string is several tokens. `f"hi"` becomes `f"`, `hi`, and `"`.
- Ordinary strings, including `r"..."` and `b"..."`, stay one token.
- The letter completer in `src/token_complete.py` stops on those same boundaries. It is not given the true length.

`tokenize_prefix` keeps tokens that were produced before a `TokenError`. Editor prefixes such as `def add(` still yield `def`, `add`, `(`.

## Letter and word models

Both are count tables. For an order-n model, the table at length k stores the next token or character after each seen context of length k, for k from 0 through n-1.

Prediction uses the longest context that was actually seen. If none was seen, the unigram is used. This is backoff. Ties go to the higher count, then to the lexicographically greater string, which is what `most_common_item` already does.

The order-10 tables contain every shorter context. Smaller n is the prefix of those tables. Do not train twenty separate models.

The probability reported for a prediction is the winning count divided by the total count at the context that was used. It is an empirical frequency, not a calibrated confidence.

Letter primary evaluation spells a whole token with `complete_token`. Character accuracy is recorded in a separate file and is not compared with word accuracy.

## AST model

The AST model predicts the same next token. Its context is syntactic state computed only from the prefix.

Context key, from most specific to least:

1. `(ast_slot, last_keyword, bracket, after_dot, previous_token)`
2. `(ast_slot, last_keyword, bracket, after_dot)`
3. `(previous_token,)`
4. unigram of tokens seen in AST training

`ast_slot` is the type name of the recovered parse, or `unparsed` when recovery fails. `last_keyword` is the last keyword in the prefix. `bracket` is the innermost unclosed bracket, or `none`. `after_dot` is true when the last kept token is `.` and the prefix does not end in whitespace. `previous_token` is the last kept token. A completed keyword at the end of the prefix is kept. An unfinished name such as `foo(ba` is still dropped before recovery.

Recovery, applied to the last 60 lines of the prefix only:

1. Drop a trailing partial name so `foo(ba` is parsed as `foo(`.
2. Close unclosed `([{`.
3. If a line ends with `:`, append a newline and `pass`.
4. Parse with the standard-library `ast` module.
5. If that fails, drop lines from the front of the window and try again.
6. If it still fails, use `unparsed` and the scanner features. Do not drop the prediction.

The full test file may be parsed only to locate ground-truth token positions. The model itself parses the prefix window. A result that used the gold AST of the whole file would be an oracle diagnostic and must be labeled as one. The required model is not that oracle.

`syntax_ok` is true when `tokenize_prefix(prefix + prediction)` succeeds far enough to contain the prediction as the next token, and false otherwise. Do not replace the argmax with a different token in the reported experiment. The flag is a measurement, not a hidden rerank.

`tree-sitter` is listed in `requirements.txt` but is not the parser for this project. The standard library is enough, it is already available on this machine, and the recovery rules are easy to explain. Do not add a second parser.

## Editor

`editor/server.py` is a local static server plus a prediction API. It loads `models/manifest.json` once.

- `GET /api/models`
- `POST /api/predict` with `source`, `cursor`, and `model`
- `POST /api/compare` with `source` and `cursor`, returning one suggestion per loaded model

Responses use `suggestion_to_dict`. The server may add `context_preview`, the last 80 characters before the cursor.

The page is a dark editor: Python highlighting, ghost text, Tab to accept, Escape to dismiss, a model picker, and a side panel with the model id, matched context, probability, backoff, syntax flag, and measured latency. A comparison strip shows the word model, the letter model, and the AST model on the same prefix.

Suggestions that are still in flight when the user types again are ignored.

## What is deliberately out of scope

Five-fold cross-validation, a hybrid model, and five simultaneous suggestions are not part of the individual project. Do not build them before the required models, the comparable evaluation, and the editor are working.
