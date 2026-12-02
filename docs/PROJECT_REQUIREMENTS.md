# Project requirements

Course: COSC 329 Learning Analytics, UBC Okanagan.
Option: individual.
Language predicted: Python.
Student: Thanmay Gopal.
Presentation: 2 Dec 2026, 2:00 PM. About 4 minutes 45 seconds.
Final code and report: 13 Dec 2026, 11:59 PM.

The individual option does not require five-fold cross-validation, a hybrid model, or five suggestions at once.

## Traceability

Status was assigned by reading the repository on 1 Dec 2026. "Verified" means the files were counted or the tests were executed in that audit.

| Requirement | Where it will live | Status |
| --- | --- | --- |
| At least 10 Python projects, with source and license | `data/sources.md`, `data/raw/` | Verified |
| About 70% train and 30% test, no leakage | `src/prepare_dataset.py`, `data/processed/split-info.txt` | Verified for files and projects |
| Smoothing or backoff | `src/word_ngram.py`, `src/letter_ngram.py` | Implemented, backoff tested |
| Letter n-grams for every n from 1 to 10 | `src/letter_ngram.py` | Implemented |
| Word n-grams for every n from 1 to 10 | `src/word_ngram.py` | Implemented |
| AST model that can face incomplete code | `src/ast_model.py`, `src/syntax_recovery.py` | Missing |
| Accuracy | `results/evaluation.csv` | Partial, targets differ today |
| Edit distance | `src/metrics.py`, `results/evaluation.csv` | Partial |
| Best model, with a reason | `results/ngram_interpretation.md`, presentation | Blocked |
| Editor, best model plus one other | `editor/` | Missing |
| Notes on the coding experience | `docs/EDITOR_EXPERIENCE.md` | Missing |

## Presentation rubric

The video needs the student's name, the purpose, the steps, visible progress, one working feature, a clear input and output, and an honest account of what fails. The editor demonstration is that feature. Charts must be drawn from `results/evaluation.csv` after it exists.
