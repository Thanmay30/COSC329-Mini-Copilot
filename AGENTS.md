# Mini-Copilot agent coordination

This file is the contract for every Cursor agent working on the COSC 329 project.
The repository is `/Users/thanmaygopal/Documents/a1-329/COSC329-Mini-Copilot`.
Use `.venv/bin/python`. Do not create a second virtual environment.

## Ownership

One working tree is in use. Do not create commits unless the student asks.
Do not edit a file owned by another agent. If a frozen file is wrong, describe the bug in your handoff and work around it inside your own files.

| Path | Owner |
| --- | --- |
| `src/predictor.py`, `src/examples.py`, `src/metrics.py`, `src/token_complete.py` | Lead. Frozen. |
| `src/word_ngram.py`, `src/letter_ngram.py`, `src/evaluate_ngrams.py`, `src/run_ngram_training.py`, `src/model_store.py` | Agent 1 |
| `tests/test_ngrams.py`, `results/evaluation.csv`, `results/letter_character_accuracy.csv`, `results/figures/`, `results/ngram_interpretation.md`, `docs/handoff-agent1.md`, `models/word_ngrams.pkl`, `models/letter_ngrams.pkl`, `models/manifest.json` | Agent 1 |
| `src/ast_model.py`, `src/syntax_recovery.py`, `tests/test_ast.py`, `results/ast_evaluation.csv`, `results/ast_examples.md`, `docs/handoff-agent2.md`, `models/ast_model.pkl` | Agent 2 |
| `editor/`, `tests/test_editor.py`, `docs/handoff-agent3.md`, `docs/EDITOR_EXPERIENCE.md` | Agent 3 |
| `tests/test_audit.py`, `docs/AUDIT.md` | Agent 4, after integration |
| `presentation/` | Agent 5 |
| `README.md`, `docs/ARCHITECTURE.md`, `docs/EXPERIMENT_METHODOLOGY.md`, `docs/AGENT_TASKS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/PROJECT_REQUIREMENTS.md`, `docs/KNOWN_LIMITATIONS.md` | Lead. Do not rewrite. |

## Prediction interface

- A model implements `predict(source_prefix) -> Prediction` from `src/predictor.py`.
- `source_prefix` is only the code at and before the cursor. It must not contain the answer.
- Evaluation positions come from `parse_source`. The expected string is `tokens[i]`. The model sees `text[:starts[i]]`.
- Letter models turn characters into one token with `complete_token`. They do not score raw character accuracy as the primary metric.
- The editor calls `suggest(predictor, source_prefix)` and inserts `insert_text` on Tab.
- Probabilities must come from counts. Leave `probability` as `None` when the model has no counts.
- Do not hardcode demonstration predictions. Do not call an external LLM.

## Integrity

- Do not invent metrics. Write only numbers produced by a command you ran.
- The Week 9 table in `results/week9-evaluation.txt` is preliminary. Word-token numbers may be cited as a regression check. Letter character accuracy is a diagnostic, not the comparison metric.
- Word n=10 accuracy on the current test set was 0.3114 and word n=5 mean edit distance was 4.6619. A new word-token run that uses the same tokenizer should land on those figures. If it does not, stop and explain the difference. Do not silently change the tokenizer to chase a higher score.
