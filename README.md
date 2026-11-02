# COSC 329 Mini-Copilot

This is my COSC 329 term project. I am building a small code prediction system for Python. The idea is that it looks at code I have already typed and tries to guess what comes next.

I am working on this by myself, and I am writing the project in Python. I also picked Python as the language the predictor will work on, so the dataset will be open-source Python projects.

I will eventually compare three kinds of models:

- letter n-grams
- word n-grams
- an AST-based model

Letter and word n-grams will be built for n = 1 through 10. I will use smoothing so a model can still handle a word or sequence it did not see in training. The AST model needs an error-tolerant parser, because real code in an editor is often incomplete and will not parse cleanly.

I will score the models with accuracy and edit distance, then compare them and pick the best one. After that, the best model and one other model will go into a simple text editor so I can compare what they feel like while coding.

None of that is built yet. This repository is just the Week 8 setup.

## Current Progress

- repository created
- Python chosen as the programming language
- project structure created
- currently collecting and documenting open-source Python projects
- next step is preparing the dataset and the 70/30 train/test split

## Project Structure

- `data/` is for the code I collect. `raw/` will hold the downloaded projects. `processed/` will hold cleaned files and the train/test split. `sources.md` is where I write down where each project came from.
- `src/` is the project code. Right now it only has a small script that counts `.py` files under `data/raw/`.
- `results/` is empty on purpose. Accuracy, edit distance, tables, and graphs will go here after I run experiments.
- `docs/` has my weekly plan.

## Running

There is no full Mini-Copilot to run yet. For now I only set up a virtual environment and install the libraries I expect to use later:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Once there are projects in `data/raw/`, this prints how many Python files it finds. It does not make the train/test split yet:

```bash
python src/prepare_dataset.py
```
