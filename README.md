# COSC 329 Mini-Copilot

**Thanmay Gopal · COSC 329 Learning Analytics · UBC Okanagan · individual project**

Mini-Copilot predicts the next kept Python token from the code before the cursor. It compares letter n-grams and word n-grams (orders 1–10) with a syntax-conditioned AST model. The editor uses these locally trained statistical models; it does not call a hosted language model.

## Project status

- The repository contains the implementation, tests, result tables, charts, editor, and 13-slide presentation.
- The recorded full evaluation contains 21 configurations and 468,931 held-out token positions. See `results/evaluation.csv`, `results/ast_evaluation.csv`, and `results/README.md` for provenance and interpretation.
- The public Git repository intentionally excludes downloaded source trees and trained pickle files. A fresh clone must restore the pinned sources, prepare the split, and train the models before full-corpus evaluation or model-backed editor predictions will work.
- `data/sources.md` lists the ten repositories, licenses, and pinned commits. `docs/KNOWN_LIMITATIONS.md` describes the model’s limits.

## Setup and reproduce

Use Python 3.12. From the repository root on macOS or Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Restore each source at the pinned commit in `data/sources.md`:

```bash
.venv/bin/python scripts/restore_sources.py
```

The script refuses to overwrite local edits or a folder configured for a different remote. Then prepare the split and rebuild:

```bash
.venv/bin/python src/prepare_dataset.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.run_ngram_training
.venv/bin/python -m src.evaluate_ngrams
.venv/bin/python -u -m src.ast_model
.venv/bin/python scripts/plot_model_comparison.py
```

The split script writes only `data/processed/`; training reads `data/processed/train/` and evaluation reads `data/processed/test/`. The full models and source data remain ignored by Git. Evaluation takes several minutes, especially for letter token completion and AST recovery.

## Run the editor and presentation

Train the n-gram and AST models first. In separate terminals from the repository root:

```bash
.venv/bin/python editor/server.py
```

```bash
python3 -m http.server 8766 --bind 127.0.0.1
```

Open `http://127.0.0.1:8765` for the editor and `http://127.0.0.1:8766/presentation/index.html` for the slides. The server reports missing model files rather than inventing predictions. The editor can switch among loaded models, compare their output, accept a continuing suggestion with Tab, and dismiss it with Escape. Exact demonstration inputs and caveats are in `presentation/DEMO_PLAN.md`.

## Evaluation

The primary target is the next kept Python lexical token. Accuracy is exact matches divided by all target positions; mean Levenshtein distance includes exact, wrong, and empty predictions. All 21 rows use the same held-out positions. Next-character accuracy is a separate letter-model diagnostic and is not comparable with token accuracy. Results and dataset caveats are described in `results/README.md` and `docs/EXPERIMENT_METHODOLOGY.md`.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The unit suite does not substitute for full-corpus evaluation or live browser testing. See the release audit for the exact checks completed in the release branch.
