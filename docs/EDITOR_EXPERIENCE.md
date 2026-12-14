# Editor experience

Checked on 1 Dec 2026 against the running editor at `http://127.0.0.1:8765`.

`models/manifest.json` listed two saved models, and both pickle files loaded:

- `word-ngram-n10` from `word_ngrams.pkl` (best word model in the manifest)
- `letter-ngram-n10` from `letter_ngrams.pkl` (best letter model in the manifest)

`models/ast_model.pkl` was not on disk, so the page had no AST column. `syntax_ok` is null on both n-gram responses. The letter model’s `notes` field says that `probability`, `context_size`, `used_backoff`, and `backoff_order` describe the first character only.

The prefixes below were sent with `POST /api/predict` and `POST /api/compare`. The tokens are the JSON the server returned. `latency_ms` is measured on that call, so a repeat will not match the same fraction.

The page was then opened in the browser. With the word model selected and an empty buffer, the ghost text was `)`. After the buffer was set to `for item in `, the ghost text was `value`, and the comparison strip showed `value` for the word model and `values` for the letter model. Switching the picker to `letter-ngram-n10` changed the ghost text to `values`. Tab inserted that text, so the buffer became `for item in values`.

## Success: `for item in `

Both models continued the prefix. They did not agree.

Word `word-ngram-n10`:

```json
{"insert_text": "value", "full_token": "value", "matches_partial": true, "partial": "", "model_id": "word-ngram-n10", "context_size": 3, "model_order": 10, "probability": 0.18181818181818182, "used_backoff": false, "backoff_order": 4, "latency_ms": 0.12820800475310534, "syntax_ok": null, "covered": true, "notes": "", "context_preview": "for item in "}
```

Letter `letter-ngram-n10`:

```json
{"insert_text": "values", "full_token": "values", "matches_partial": true, "partial": "", "model_id": "letter-ngram-n10", "context_size": 9, "model_order": 10, "probability": 0.14285714285714285, "used_backoff": false, "backoff_order": 10, "latency_ms": 0.11816699407063425, "syntax_ok": null, "covered": true, "notes": "probability, context_size, used_backoff, and backoff_order describe the first character only", "context_preview": "for item in "}
```

## Disagreement: `def `

Word `full_token` was `main`. Letter `full_token` was `test_script`.

Word:

```json
{"insert_text": "main", "full_token": "main", "matches_partial": true, "partial": "", "model_id": "word-ngram-n10", "context_size": 1, "model_order": 10, "probability": 0.04328593996840442, "used_backoff": false, "backoff_order": 2, "latency_ms": 0.03408400516491383, "syntax_ok": null, "covered": true, "notes": "", "context_preview": "def "}
```

Letter:

```json
{"insert_text": "test_script", "full_token": "test_script", "matches_partial": true, "partial": "", "model_id": "letter-ngram-n10", "context_size": 4, "model_order": 10, "probability": 0.4252625077208153, "used_backoff": false, "backoff_order": 5, "latency_ms": 0.357083001290448, "syntax_ok": null, "covered": true, "notes": "probability, context_size, used_backoff, and backoff_order describe the first character only", "context_preview": "def "}
```

`for item in ` is a second disagreement: word `value`, letter `values`.

## Failure: `if x ==`

The letter model returned an empty token (`covered` false), so the editor showed no ghost text for it. The word model backed off and returned `0`.

Word:

```json
{"insert_text": "0", "full_token": "0", "matches_partial": true, "partial": "", "model_id": "word-ngram-n10", "context_size": 2, "model_order": 10, "probability": 0.3333333333333333, "used_backoff": true, "backoff_order": 3, "latency_ms": 0.034541008062660694, "syntax_ok": null, "covered": true, "notes": "", "context_preview": "if x =="}
```

Letter:

```json
{"insert_text": "", "full_token": "", "matches_partial": false, "partial": "", "model_id": "letter-ngram-n10", "context_size": 4, "model_order": 10, "probability": 1.0, "used_backoff": true, "backoff_order": 5, "latency_ms": 0.024208988179452717, "syntax_ok": null, "covered": false, "notes": "probability, context_size, used_backoff, and backoff_order describe the first character only", "context_preview": "if x =="}
```

On an empty buffer the letter model also returned an empty token. The word model’s unigram was `)`.

Word, prefix `""`:

```json
{"insert_text": ")", "full_token": ")", "matches_partial": true, "partial": "", "model_id": "word-ngram-n10", "context_size": 0, "model_order": 10, "probability": 0.07950639326008961, "used_backoff": false, "backoff_order": 1, "latency_ms": 0.007458002073690295, "syntax_ok": null, "covered": true, "notes": "", "context_preview": ""}
```

Letter, prefix `""`:

```json
{"insert_text": "", "full_token": "", "matches_partial": false, "partial": "", "model_id": "letter-ngram-n10", "context_size": 0, "model_order": 10, "probability": 0.2453507624980538, "used_backoff": false, "backoff_order": 1, "latency_ms": 0.009334005881100893, "syntax_ok": null, "covered": false, "notes": "probability, context_size, used_backoff, and backoff_order describe the first character only", "context_preview": ""}
```

## Incomplete code: `def add(`

Both models returned `)`.

Word:

```json
{"insert_text": ")", "full_token": ")", "matches_partial": true, "partial": "", "model_id": "word-ngram-n10", "context_size": 3, "model_order": 10, "probability": 0.5, "used_backoff": false, "backoff_order": 4, "latency_ms": 0.05225000495556742, "syntax_ok": null, "covered": true, "notes": "", "context_preview": "def add("}
```

Letter:

```json
{"insert_text": ")", "full_token": ")", "matches_partial": true, "partial": "", "model_id": "letter-ngram-n10", "context_size": 8, "model_order": 10, "probability": 0.5, "used_backoff": false, "backoff_order": 9, "latency_ms": 0.0830000062705949, "syntax_ok": null, "covered": true, "notes": "probability, context_size, used_backoff, and backoff_order describe the first character only", "context_preview": "def add("}
```

## What the unit test uses instead

`tests/test_editor.py` does not open these pickle files. It builds a word model with `build_ngram_model` on this three-line corpus:

```text
for item in range:
def add(a, b):
if x == y:
```

That fixture’s handler responses are not the corpus numbers above. On that tiny model, `for item in ` returned `range`, `def ` returned `add`, `if x ==` returned `y`, `def add(` returned `a`, and an empty prefix returned `:`.

## Later check, after the AST file was saved

The section above was written when `models/ast_model.pkl` was not on disk, so that page had no AST column and `syntax_ok` was null. A later session loaded `word-ngram-n10`, `letter-ngram-n10`, and `ast-syntax` together.

On an empty buffer the AST model returned `import`, with slot `Module` and lexical next token true. That earlier session recorded grammar recovery as succeeded. The later 12 Dec 2026 check records the current empty-buffer status as `recovery_parse_failed`. The word model’s comparison value was `)`. On `for item in ` the three tokens were `value`, `values`, and `result`. The AST guess was a lexical token, grammar recovery failed, and the slot was `unparsed`. Those are editor observations, not held-out labels.

## Browser check on 12 Dec 2026

This section records an automated browser session against the trained models at `http://127.0.0.1:8765`. It is not Thanmay Gopal's personal coding reflection.

The page loaded `word-ngram-n10`, `letter-ngram-n10`, and `ast-syntax`. On an empty buffer the word model showed ghost text `)`, the letter comparison cell was empty, and the AST comparison cell was `import`. The current empty-buffer AST grammar status is `recovery_parse_failed`. That differs from the earlier note that recovery succeeded, because the later continuation check keeps the proposed token instead of treating a trailing identifier as a partial name.

After `for item in ` was typed, the word model showed ghost text `value`. The comparison strip showed `value`, `values`, and `result`. Switching to the letter model changed the ghost text to `values`. Tab inserted `values`, producing `for item in values` with the caret at the end. Escape then hid a later `values` suggestion and left `for item in ` unchanged.

On `if x ==`, the word model showed ghost text `0` and backoff `yes, order 3`. The letter model showed an empty suggestion, and the comparison cell read `(empty)`. Switching to the AST model on `for item in ` showed ghost text `result`, lexical next token `true`, grammar recovery `recovery_parse_failed`, and slot `unparsed`.

A short function ending in `return total` updated the word suggestion to `=`. Reset restored the demo source `def greet(name):`. After typing `def add(` and switching models while requests were pending, the settled inspector matched `word-ngram-n10` and showed `)`.

## Personal coding notes

These notes are Thanmay Gopal's own comparison of word n=10 and letter n=10. The sections above are earlier editor checks and are kept separate.

I wanted to see how useful the two models would actually be when writing a normal Python function. I compared word n=10 and letter n=10 on the same function.

The word model gave suggestions more often. It usually had a prediction while I was typing. Both models were good at some common parts of the code. Both suggested `in` after `for item`, and they could finish that word after I typed just the letter `i`. Some word suggestions still did not fit the function I was writing.

The letter model builds a token one character at a time. It was better in one case, because it suggested `=` after `total +`. There were several points where it gave no suggestion at all. Tab was useful because it only added the missing letters. Both models were fast enough in the recorded tests that speed did not seem to be a major issue.

Neither model was good at recognizing variable names. Both suggested `self` after `return` even though the variable needed was `total`. A common part such as `in` was useful while typing. A wrong name was less useful, because I still had to ignore it and type `total` myself. More suggestions did not always make coding easier.

I would choose the word model because it gives suggestions more consistently and it had better overall accuracy. Higher accuracy did not mean every suggestion helped while I was writing. Some word suggestions were still not useful. The letter model sometimes gave no suggestion, so the editor stayed quiet until I typed the next part myself.

I would like the editor to recognize variables that are already being used in the code. Having a few suggestions to choose from would also make the editor more useful.

Overall, the models helped with some common parts of the function. They still missed names that depended on the code I had already written. Predicting from earlier patterns helped with short common tokens, and it was weaker when the next word depended on this function.
