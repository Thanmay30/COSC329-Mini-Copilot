# Agent tasks

> **Archived implementation brief.** These assignments were written before the models, editor, and presentation were completed. They describe historical ownership and acceptance checks, not current missing work. Use `docs/IMPLEMENTATION_STATUS.md` and `docs/WORK_RELEASE_AUDIT.md` for current status and verification.

Read `AGENTS.md`, `docs/ARCHITECTURE.md`, and `docs/EXPERIMENT_METHODOLOGY.md` before editing.
Repository: `/Users/thanmaygopal/Documents/a1-329/COSC329-Mini-Copilot`.
Interpreter: `.venv/bin/python`.

Frozen files: `src/predictor.py`, `src/examples.py`, `src/metrics.py`, `src/token_complete.py`.

## Agent 1 — n-grams

Own the files listed in `AGENTS.md`. Keep the existing public functions working, because `tests/test_ngrams.py` and `tests/test_shared.py` import them.

Add:

- `predict_next_token_detail(model, context_tokens) -> TokenGuess`
- `predict_next_char_detail(model, context_text) -> TokenGuess`

`order_used` is the context length that hit, plus one. Unigram means 1. `used_backoff` is true when `order_used` is smaller than the order the available context could have supported. `probability` is winner count over total count at that context.

`run_ngram_training` trains order 10 once per family on `data/processed/train`, writes the Week 9 style log, and saves compact models through `src/model_store.py`. Compact storage keeps, for every context, the winning symbol, its count, and the total. That is enough to reproduce argmax, ties, backoff, and the reported probability. Saving every alternative count is unnecessary.

`evaluate_ngrams` scores n=1..10 for both families on `data/processed/test`.

- Word: `predict_next_token_detail` on the previous kept tokens.
- Letter token: `complete_token`, with `max_context=n-1`, fed by `predict_next_char_detail`.
- Letter character: separate diagnostic CSV.

Write `results/evaluation.csv` with these columns:

`family,n,target,predictions,correct,accuracy,mean_edit_distance,coverage,backoff_rate,mean_latency_ms,skipped_files`

Primary rows use `target=python-token`. Use `src.metrics.levenshtein`. Empty predictions stay in the denominator and lower the coverage.

Write `results/figures/accuracy_vs_n.png` and `results/figures/edit_distance_vs_n.png` with one line for letter tokens and one line for word tokens. Do not plot character accuracy on those axes.

If the word n=10 accuracy is not 0.3114 or the word n=5 edit distance is not 4.6619, stop and write the reason in the handoff. Do not change `SKIP_TYPES`.

Also write `results/ngram_interpretation.md` and `docs/handoff-agent1.md`. The handoff names the best letter n and the best word n by token accuracy, and the commands that were run.

## Agent 2 — AST

Implement `src/syntax_recovery.py` and `src/ast_model.py` as specified in `docs/ARCHITECTURE.md`. Use the standard-library `ast` module. Do not add tree-sitter to the running path.

Train on train-file prefixes only. Score the same test positions as Agent 1. Write `results/ast_evaluation.csv` with the same columns (`family=ast`, `n` blank, `target=python-token`). Save `models/ast_model.pkl` and a predictor class whose `predict` returns a `Prediction` with a real `syntax_ok` flag.

`tests/test_ast.py` must cover a function definition, a call, an if statement, a for loop, an assignment, an attribute, an unclosed parenthesis, a missing colon, an empty string, and a file that does not parse. The tests use small strings, not the full corpus.

`results/ast_examples.md` shows five prefixes, the recovered slot, the prediction, and the true next token. Include at least one miss.

`docs/handoff-agent2.md` explains the context key and the recovery rules in a few paragraphs.

## Agent 3 — editor

Build `editor/server.py` and the page under `editor/static/`. Standard library only, plus the project code. No new web framework and no CDN. The demo has to run offline.

Load models from `models/manifest.json`. If a file is missing, say so in the API error. Do not train, and do not invent a suggestion.

Tab accepts `insert_text`. Escape clears the ghost text. The picker lists every model in the manifest. The comparison strip calls `/api/compare`.

Debounce input by about 150 ms and ignore a response that is older than the latest keystroke.

`tests/test_editor.py` starts the handler without binding a public port if possible, or uses port 8765, and checks model listing, a prediction, a model switch, and an empty source. A tiny model built with `build_ngram_model` on a three-line fixture is allowed inside the test. The demo server must not load that fixture.

Write `docs/EDITOR_EXPERIENCE.md` after you have actually typed into the running page: one success, one disagreement between models, one failure, and one incomplete-code case. Quote the prefixes you typed and the tokens the server returned.

`docs/handoff-agent3.md` gives the exact start command.

## Agent 5 — presentation

Own `presentation/`. You may write the outline, script skeleton, and slide structure now.

Dataset numbers you may use, because they were recounted:

- 10 repositories
- 1,248 Python files
- 884 train (70.83%) and 364 test (29.17%)
- train about 2.99 MB, test about 3.32 MB
- project names and the split in `docs/EXPERIMENT_METHODOLOGY.md`

Do not invent accuracy, edit distance, or a best model. Leave those as blanks until `results/evaluation.csv` and `results/ast_evaluation.csv` exist. You may mention the Week 9 word figures only if you label them preliminary and say the letter figure from that file is not on the same scale.

The deck is 16:9, dark, and short enough to speak in 4 minutes 45 seconds. Student name on the first slide: Thanmay Gopal. Course: COSC 329.

Produce `presentation/index.html`, `presentation/SCRIPT.md`, `presentation/DEMO_PLAN.md`, and `presentation/RECORDING_CHECKLIST.md`.
