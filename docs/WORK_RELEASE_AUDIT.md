# Mini-Copilot release audit

Audit date: 2 December 2026. Baseline remote: `https://github.com/Thanmay30/COSC329-Mini-Copilot.git`. The release work began from remote `main` at `0734b593a27dfa907f1231b1bb279af6b3fcf9e2`, not the older `a398e33` commit mentioned in the handoff. The project was clean at baseline. Work is isolated on `work/mini-copilot-release-20261202`.

## Environment and baseline

- Linux x86_64 execution container; Python 3.12.16. The prior model manifest records 3.12.14. The shared `tokenize` counts reproduced exactly, but note the patch-level version difference.
- The fresh clone excluded `data/raw`, `data/processed` source files, and all model pickles. The initial full test command had 67 passes and one environment error because `rapidfuzz` was not installed. After `.venv/bin/python -m pip install -r requirements.txt`, the baseline suite passed all 68 tests.
- `scripts/restore_sources.py` fetched all ten exact commits listed in `data/sources.md`; rerunning it against those checkouts reported each source already at the expected commit and made no changes.
- `.venv/bin/python src/prepare_dataset.py` recreated 1,248 Python files: 884 train (70.83%) and 364 test (29.17%), with seven repositories in train and three in test.
- Independent recount using `src.examples.parse_source`: 412,231 train tokens; 468,931 test tokens; 0 skipped files; 128 and 10 zero-token files respectively. Independent SHA-256 comparison found one shared file hash, which is empty; no nonempty cross-split file hash overlap. Project directories do not overlap. These checks do not rule out near-duplicates.

## Experiments

Commands:

```bash
.venv/bin/python -m src.run_ngram_training
.venv/bin/python -m src.evaluate_ngrams
.venv/bin/python -u -m src.ast_model
```

The n-gram training and evaluation completed against the restored corpus. All 20 rows have 468,931 predictions. An independent arithmetic check confirmed every `correct / predictions` ratio matches the six-decimal CSV accuracy. The word n=10 accuracy and word n=5 mean edit distance regression checks passed at 0.3114 and 4.6619. The next-character diagnostic is separate from the token comparison.

The first AST run trained 412,231 tokens but failed when saving: `PicklingError: Can't pickle <class 'src.ast_model.AstPredictor'>: it's not the same object as src.ast_model.AstPredictor`. This is a command-line module identity issue, not a model-scoring result. The fix registers the running module under the stable `src.ast_model` pickle path. The corrected full command completed twice; the final run exited successfully and wrote the model, examples, and CSV. It scored 468,931 positions, 106,834 exact matches (0.227825 accuracy), mean edit distance 4.831043, coverage 1.0, backoff 0.253378, zero skipped files, and 304,370 unparsed positions (0.649072). The final AST CSV now includes both `unparsed` and `unparsed_rate`.

The tracked `results/phase3_sample.jsonl` has 11,897 systematic records (token indices divisible by 40 within each file). A separate reviewer independently recomputed the sample's exact-match flags and Levenshtein distances with no mismatches. It is a diagnostic sample, not a random sample or replacement for full test-set metrics. The phase-3 audit's word n=10 matched-order histogram includes early file positions where order 10 was impossible; its 94.45995% “below order 10” value is not the CSV's 94.1173% available-context backoff rate.

## Verified corrections

1. `continuation_status` could remove a proposed final identifier during recovery and then report that the prefix parsed. Reproduced before the fix: `continuation_status("x = foo ", "bar")` and `continuation_status("if x:", "else")` both returned `recovery_parse_succeeded`. The function now adds an explicit token boundary before recovery so the candidate remains present. Regression tests require both to fail recovery, and also check that `import` alone is not reported as a successful parse. Valid list/dict closers and a valid attribute candidate remain accepted; mismatched delimiters fail. This diagnostic change does not rerank predictions or alter accuracy.
2. Full AST model persistence failed when running `python -m src.ast_model` because pickle resolved the class through a second module object. The command now registers the active module as `src.ast_model` before saving. The focused round-trip test and corrected full command pass. The regenerated AST pickle is 2,371,795 bytes and has SHA-256 `f628182eb4b54a2df1b1853068a9fee6135c5f6f34362ba4a70857c19d5cbd93`, matching the tracked phase-3 model hash.
3. The n-gram CSV writer originally emitted CRLF lines that `git diff --check` flagged as trailing whitespace. It now writes LF; the existing evaluation values were normalized without changing any result field. Final `git diff --check` is clean.

## Editor and presentation checks

- A fresh `editor/server.py` process reported all three real saved models loaded: `word-ngram-n10`, `letter-ngram-n10`, and `ast-syntax`.
- Actual HTTP checks returned 200 for `GET /api/models`, `GET /presentation/index.html`, and both primary chart files. The model endpoint reported all three real saved models loaded. Real `POST /api/predict` calls for the word and letter models returned `value` and `values`. `POST /api/compare` returned `value` / `values` / `result` for `for item in `, and `0` / empty / quoted `__main__` for `if x ==`. For `def add(` all three predicted `)`. These hand-typed demos have no held-out label. AST lexical status and recovery status are separate; neither is correctness.
- The full unit suite after all changes passed 70 tests. API was tested with the actual trained model files, separately from fixture-based unit tests.
- A real browser session could not be completed in this environment. The remote browser could not reach the workspace's loopback server, the installed Chromium launcher had no browser binary, and the Playwright browser download was rejected by the network with HTTP 403. No browser screenshot or visual-layout pass is claimed. The HTML, all 13 slide sections, and chart files were inspected statically; the two primary chart PNGs were viewed and are readable.

## Reproducibility and remaining checks

Raw sources and model pickle files remain excluded from Git. A fresh Mac clone needs Python 3.12, `scripts/restore_sources.py`, dataset preparation, and model training before the live editor can predict. Do not stage the 100+ MB model files or downloaded repositories.

The full n-gram and AST evaluation, final 70-test suite, and API smoke test are complete. Independent algorithm, science, AST, application, and professor-style review passes have completed. Remaining release checks are final staged-diff inspection and GitHub branch push/verification. The student must perform a local browser rehearsal and actual recording, upload the public video link, submit it before 2:00 PM Pacific, complete 10 peer reviews by December 6, and write the report and personal editor reflection by December 13.
