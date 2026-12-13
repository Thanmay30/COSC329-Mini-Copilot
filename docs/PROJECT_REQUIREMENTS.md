# Individual project requirements

Course: COSC 329 Learning Analytics, UBC Okanagan. Option: individual. Language: Python. Student: Thanmay Gopal.

The individual option requires ten documented code projects, an approximately 70/30 split, letter and word n-grams with n=1–10, an AST-based predictor for incomplete code, accuracy and edit distance, results for each model, an evidence-based best-model choice, an editor comparison using two models, and an account of the experience and limitations. Five-fold cross-validation, a hybrid, and five suggestions at once belong to the two-person option and are not required here.

| Requirement | Evidence in this repository | Status / caveat |
|---|---|---|
| Ten Python projects and sources | `data/sources.md`, pinned commits; `scripts/restore_sources.py` | Complete; downloaded trees are ignored by Git. |
| 70/30 train/test | `src/prepare_dataset.py`, `data/processed/split-info.txt` | 884/364 files (70.83/29.17), separated by project. Token counts are 412,231/468,931, so this is not 70/30 by tokens. |
| Unseen context handling | `src/word_ngram.py`, `src/letter_ngram.py` | Longest-seen-context backoff; no add-k smoothing. |
| Letter and word n=1–10 | `src/letter_ngram.py`, `src/word_ngram.py`, `results/evaluation.csv` | Twenty comparable full-token result rows. |
| AST prediction and recovery | `src/ast_model.py`, `src/syntax_recovery.py` | Implemented; standard-library parser and recovery heuristics. Some prefixes remain unparsed. |
| Accuracy and edit distance | `src/metrics.py`, `results/evaluation.csv`, `results/ast_evaluation.csv` | Exact-token accuracy and mean Levenshtein on the same target positions. |
| Best model and interpretation | `results/README.md`, `presentation/index.html` | Word n=10 has the highest observed exact-match accuracy; word n=5 has lowest mean edit distance. No separate validation split was used to choose n. |
| Interactive editor with two or more models | `editor/`, `presentation/DEMO_PLAN.md` | Implemented. Fresh clone needs model artifacts rebuilt; browser verification status is in the release audit. |
| Editor experience | `docs/EDITOR_EXPERIENCE.md` | Records developer-observed outputs. It is not a user study or Thanmay's personal reflection. The student should add their own hands-on observations to the report. |

Presentation deadline: December 2, 2026 at 2:00 PM Pacific. Code and report deadline: December 13, 2026 at 11:59 PM Pacific. See the course brief supplied with the handoff for the visible rubric and lecture instructions.
