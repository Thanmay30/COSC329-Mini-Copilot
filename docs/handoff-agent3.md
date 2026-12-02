# Agent 3 handoff

The local editor is in `editor/`. It does not train, and it does not invent suggestion text. Predictions go through `src.predictor.suggest`.

## Start

From the repository root:

```sh
cd /Users/thanmaygopal/Documents/a1-329/COSC329-Mini-Copilot
.venv/bin/python editor/server.py
```

The page is `http://127.0.0.1:8765`. Standard library only. No Flask and no CDN.

On 1 Dec 2026 that process was already listening with two models loaded: `word-ngram-n10` and `letter-ngram-n10`. `models/ast_model.pkl` was not present, so `ast-syntax` was not loaded. Restarting the command picks up a manifest or an AST file that appears later.

## What the page does

Dark editor. The textarea is the input. A local Python highlighter colors keywords, strings, and comments. Ghost text is `insert_text`. Tab inserts that text when it is non-empty. Escape clears the ghost text. Input is debounced by 150 ms, and a response whose serial is older than the latest keystroke is ignored. A model error clears the ghost text.

The toolbar shows the project name, the active model id, and the model order. The picker lists every manifest entry. The inspector shows model id, context size, backoff, probability, `syntax_ok`, `latency_ms`, full token, insert text, notes, and the last 80 characters of the prefix. The comparison strip calls `POST /api/compare` and shows each loaded model’s `full_token`.

Reset demo loads `editor/demo_reset.json`. The server returns only the `source` string. It does not treat that file as a suggestion.

## API

- `GET /api/models` reads `models/manifest.json`. Entries may use `id` or `model_id`, plus `family`, `n`, and `path`. A missing manifest, a missing file, or a loader failure is returned in `errors` and as `loaded: false`. Models that did load stay in the list.
- N-gram rows call `src.model_store.load_predictor(model_id)` when that function imports. The current signature takes an id such as `word-ngram-n10`. The editor also accepts a path argument, a manifest dict, or `model_id` plus `path`, if the signature changes.
- `models/ast_model.pkl` is unpickled as `ast-syntax` when the file exists, even if the manifest omits it. The object needs `predict()`.
- `POST /api/predict` with `{source, cursor, model}` returns `suggestion_to_dict(suggest(...))` plus `context_preview`.
- `POST /api/compare` with `{source, cursor}` returns one suggestion per loaded model.

## Tests

```sh
.venv/bin/python -m unittest tests.test_editor
```

24 tests, OK. They drive `EditorHandler` in-process with a fixture predictor. They do not require the saved pickle files. The stale-response guard is the `isCurrentResponse` check in `editor/static/app.js`. The browser pass was also done against the saved models: ghost text, model switch, comparison strip, and Tab accept. See `docs/EDITOR_EXPERIENCE.md` for the returned tokens.
