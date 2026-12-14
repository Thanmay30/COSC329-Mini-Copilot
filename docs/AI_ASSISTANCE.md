# Development assistance

Work in this repository after the Week 9 n-gram commit was done with AI coding tools on 1 Dec 2026.

Thanmay Gopal directed the academic requirements, the repository location, and the decision to coordinate separate helpers instead of letting them edit the same files independently.

The main pass audited the existing code, recounted the dataset, and added the shared prediction interface (`src/predictor.py`, `src/examples.py`, `src/metrics.py`, `src/token_complete.py`) plus the documents in `docs/`. Helpers were then assigned the n-gram evaluation, the AST model, the editor, and the presentation, with the work divided across those parts.

Numbers in `results/` are produced by the project scripts. Week 9 figures remain labeled as the earlier run. They are not replaced by estimates.

On 2 Dec 2026, Thanmay Gopal asked an external review tool to independently inspect the public repository, rerun tests and evaluations, correct verified defects, and prepare the presentation and release. an external review tool used separate read-only review passes for n-gram algorithms, AST recovery, experiment provenance, application QA, presentation review, and a course-style audit. The lead made a small AST continuation-status correction with regression tests, added a pinned-source restore script, and updated documentation and presentation materials. The full-corpus reruns and their environment are recorded in `docs/WORK_RELEASE_AUDIT.md`.

On 12 Dec 2026, Thanmay Gopal used AI coding tools to finish the final project submission: audit the current implementation, rerun tests, verify the editor in a browser, and write the missing documentation and report. That session recounted the split, rechecked the 21 result rows against `correct / predictions`, reran the unit suite, exercised the live editor, and wrote `README.md`, `docs/TESTING.md`, and `report/`. It did not retrain the models or change the prediction algorithms. The personal editor comparison of word n=10 and letter n=10 is recorded in report section 8 and in `docs/EDITOR_EXPERIENCE.md`.

Later on 12 Dec 2026, the final release pass rechecked the unit suite, live predictions, report numbers, and PDF layout. Development handoff notes were moved to `docs/archive/` so the main documentation stays easier to follow. Prediction algorithms and trained models were not changed.

On 13 Dec 2026, the personal reflection was written into the report, and the editor gained extra choices from names already used in the current source. The held-out model predictions and the recorded accuracy tables were not retrained.
