# Requirement checklist

| Requirement | Evidence | Status |
| --- | --- | --- |
| At least 10 Python projects and documented sources | `data/sources.md`, `scripts/restore_sources.py` | Complete |
| About 70/30 train/test split | `data/processed/split-info.txt`, `src/prepare_dataset.py` | Complete by file count; token share is 46.78/53.22 |
| Letter n-grams n=1..10 | `src/letter_ngram.py`, `results/evaluation.csv` | Complete |
| Word n-grams n=1..10 | `src/word_ngram.py`, `results/evaluation.csv` | Complete |
| Handling of unseen contexts | Backoff in both n-gram families and the AST model | Complete; add-k smoothing is not used |
| AST prediction | `src/ast_model.py` | Complete |
| Incomplete-code recovery | `src/syntax_recovery.py` | Complete, with a high unparsed rate |
| Syntax-compliance check | `continuation_status`, editor grammar field | Complete as a diagnostic; it does not rerank predictions |
| Accuracy and edit distance | `src/metrics.py`, result CSVs | Complete |
| Individual results for every n and the AST | `results/evaluation.csv`, `results/ast_evaluation.csv` | Complete |
| Best-model choice | Word n=10 has the highest observed exact-match accuracy | Complete, with the edit-distance tradeoff noted |
| Editor with the best model and another model | `editor/` | Complete |
| Editor experience for two models | `docs/EDITOR_EXPERIENCE.md`, report section 8 | Automated and browser observations are recorded; personal notes remain for the student |
| README, tests, and report | `README.md`, `docs/TESTING.md`, `report/` | Complete for submission review |
