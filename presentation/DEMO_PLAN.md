# Live editor demonstration

Target 90-105 seconds. The outputs below must be checked against a fresh editor process immediately before recording. They come from trained repository models, not a scripted preview.

## Start and check

From the project root:

```bash
.venv/bin/python editor/server.py
```

Confirm the terminal lists `word-ngram-n10`, `letter-ngram-n10`, and `ast-syntax` as loaded. Open the local URL printed by the server. If any model is missing, do not narrate or fake its prediction; restore the data and retrain using `README.md`, or use the honest backup below.

## Main sequence

1. Click **Reset**. Click in the editor and type `for item in `, including the trailing space. Wait for the prediction. Read the ghost text and comparison rows.
 - Checked through the real API: word / letter / AST outputs are `value` / `values` / `result`. AST slot is `unparsed`; lexical tokenization accepts `result`, but recovery does not parse the candidate.
 - This hand-typed prefix has no ground-truth label.
2. Open the model picker, choose `letter-ngram-n10`, and point to the model name and first-character probability label. Press **Tab** once to accept `values` if that is the current insert text. If the UI does not show an insertable continuation, do not press Tab.
3. Focus the editor, press **Command+A**, then **Delete**. Type `if x ==` with no space after `==`. Checked through the real API: word n=10 suggests `0` after backoff, letter n=10 returns no token, and AST predicts a quoted `__main__` token. AST shows `syntax_ok: true` only because lexical tokenization accepts the token; its recovered slot is `unparsed` and grammar recovery fails. Describe `0` and `__main__` as weak guesses.
4. Optional if time remains: press **Command+A**, **Delete**, and type `def add(`. All three models suggest `)`. Say that this is an observed completion, not a correctness guarantee; the recovered slot remains `unparsed`.

## What to explain

- The typed prefix is the input; ghost text is the model output.
- The side panel identifies the model and its context/backoff information.
- The letter probability refers to the first generated character, not the whole token.
- AST recovery status is distinct from exact-match accuracy and from lexical boundary validity.
- Tab inserts the current valid suffix. Escape dismisses the ghost suggestion. A mismatch or empty output is a real limitation.

## If a trained model or the editor fails

If the page fails but the server is running with all three models loaded, show actual API input/output in a terminal using:

```bash
curl -s -X POST http://127.0.0.1:8765/api/compare \
 -H 'Content-Type: application/json' \
 -d '{"source":"for item in "}' | python3 -m json.tool
```

This calls the live trained models; it is not a scripted display. Read only the suggestions the command returns. If the server or its models are unavailable, do not show a unit-test fixture or type expected outputs into the editor. Say plainly that the live model is unavailable in this take. Return to the slides and explain the recorded results with their provenance. Before recording, try the pinned restore/rebuild commands in `README.md`. The trained model files are tracked under `models/` so the editor can start without retraining.

## Rehearsal observations

The examples above are developer-observed behavior. They are not Thanmay's personal editor study. For the course report, perform the hands-on exercise described in `presentation/REPORT_OUTLINE.md` and record your own observations.
