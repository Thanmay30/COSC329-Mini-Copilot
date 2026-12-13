# Development assistance

Work in this repository after the Week 9 n-gram commit was done with Cursor agents on 1 Dec 2026.

Thanmay Gopal directed the academic requirements, the repository location, and the decision to coordinate specialized agents instead of letting them edit the same files independently.

The lead session audited the existing code, recounted the dataset, and added the shared prediction interface (`src/predictor.py`, `src/examples.py`, `src/metrics.py`, `src/token_complete.py`) plus the documents in `docs/`. Separate agents were then assigned the n-gram evaluation, the AST model, the editor, and the presentation, with file ownership recorded in `docs/archive/AGENTS.md`.

Numbers in `results/` are produced by the project scripts. Week 9 figures remain labeled as the earlier run. They are not replaced by estimates.

On 2 Dec 2026, Thanmay Gopal asked ChatGPT Work to independently inspect the public repository, rerun tests and evaluations, correct verified defects, and prepare the presentation and release. ChatGPT Work used separate read-only review agents for n-gram algorithms, AST recovery, experiment provenance, application QA, presentation review, and a professor-style audit. The lead made a small AST continuation-status correction with regression tests, added a pinned-source restore script, and updated documentation and presentation materials. The full-corpus reruns and their environment are recorded in `docs/WORK_RELEASE_AUDIT.md`.

On 12 Dec 2026, Thanmay Gopal asked Cursor to finish the final project submission: audit the current implementation, rerun tests, verify the editor in a browser, and write the missing documentation and report. That session recounted the split, rechecked the 21 result rows against `correct / predictions`, reran the unit suite, exercised the live editor, and wrote `README.md`, `docs/TESTING.md`, and `report/`. It did not retrain the models or change the prediction algorithms. The student should review the report and add his own editor-experience notes before submission.

Later on 12 Dec 2026, the final release pass rechecked the unit suite, live predictions, report numbers, and PDF layout. Development handoff notes were moved to `docs/archive/` so the main documentation stays easier to follow. Prediction algorithms and trained models were not changed.
