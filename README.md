# COSC 329 Mini-Copilot

This is my COSC 329 term project. I am building a small code prediction system for Python. The idea is that it looks at code I have already typed and tries to guess what comes next.

I am working on this by myself, and I am writing the project in Python. I also picked Python as the language the predictor will work on, so the dataset will be open-source Python projects.

I will eventually compare three kinds of models:

- letter n-grams
- word n-grams
- an AST-based model

Letter and word n-grams will be built for n = 1 through 10. I will use smoothing so a model can still handle a word or sequence it did not see in training. The AST model needs an error-tolerant parser, because real code in an editor is often incomplete and will not parse cleanly.

I will score the models with accuracy and edit distance, then compare them and pick the best one. After that, the best model and one other model will go into a simple text editor so I can compare what they feel like while coding.

The AST model and the editor are not built yet.

An audit on 1 Dec 2026 re-counted the split: 1,248 Python files, 884 training and 364 testing. The Week 9 table is still the latest scored run. Letter and word scores in that table are not on the same kind of target, so they are not the final comparison. Shared prediction code now lives in `src/predictor.py`, `src/examples.py`, `src/metrics.py`, and `src/token_complete.py`. The coordination notes are in `the project notes` and `docs/`.

## Current Progress

- repository created
- Python chosen as the programming language
- project structure created
- collected and documented 10 open-source Python projects
- created a project-level split that stays near 70/30 by Python file count
- verified that no project appears in both training and testing

## Week 9 Progress

- corrected the dataset to a project-disjoint split close to 70/30 by Python file count
- implemented letter n-gram models for n=1 through 10
- implemented word n-gram models for n=1 through 10
- added backoff for unseen contexts
- added sanity tests
- ran accuracy and edit distance on the test set for every n

The numbers are in `results/week9-evaluation.txt`. Graphs are not made yet.

## Project Structure

- `data/` is for the code I collect. `raw/` will hold the downloaded projects. `processed/` will hold cleaned files and the train/test split. `sources.md` is where I write down where each project came from.
- `src/` is the project code. `prepare_dataset.py` makes the split. `word_ngram.py` and `letter_ngram.py` are the n-gram models. Training reads only `data/processed/train/`.
- `results/` has the Week 9 training log and the accuracy / edit-distance table. Graphs are still later.
- `docs/` has my weekly plan.

## Running

There is no full Mini-Copilot to run yet. For now I only set up a virtual environment and install the libraries I expect to use later:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

When `data/raw/` has at least 10 real project folders and each one contains `.py` files, this copies them into `data/processed/train/` and `data/processed/test/`. A project goes to one side only. If the code is not there yet, the script stops.

```bash
python src/prepare_dataset.py
python tests/test_ngrams.py
python -m src.run_ngram_training
python -m src.evaluate_ngrams
```
