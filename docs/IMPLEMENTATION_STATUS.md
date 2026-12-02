# Implementation and release status

This status replaces the early project-planning notes. It reflects the source at the release branch plus the reproducible checks recorded in `docs/WORK_RELEASE_AUDIT.md`.

## Implemented

- Python tokenization, repository-level train/test preparation, and documented pinned sources for ten open-source projects.
- Word and character n-gram models for orders 1–10 with longest-seen-context backoff.
- A standard-library `ast` syntax-feature model and recovery logic for incomplete prefixes.
- Shared metrics, full-token evaluation for all 21 configurations, saved model serialization, and result figures.
- Local editor with model selection, side-by-side comparison, Tab acceptance, Escape dismissal, and error reporting.
- Unit tests and a 13-slide presentation with a timed speaker script and live demo plan.

## Reproducibility caveat

Raw repository checkouts and trained pickle files are excluded from Git. A fresh clone must run `scripts/restore_sources.py`, `src/prepare_dataset.py`, `src/run_ngram_training.py`, and `src/ast_model.py` before it can reproduce the full evaluation or provide real-model editor predictions. The tracked CSVs and figures are prior full-run outputs; their provenance and verification status are described in `results/README.md` and the release audit.

## Individual-option scope

The individual project requires both n-gram families across orders 1–10, an AST model, common accuracy and edit-distance measures, interpretation, and comparison in an editor. Five-fold cross-validation, a hybrid, and five simultaneous suggestions are part of the two-person option and are not required here.
