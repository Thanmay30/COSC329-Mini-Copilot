# AST prediction examples

Each prefix is a real cursor from `data/processed/test`.
The model saw only the last 60 lines of that prefix.
The prediction is the argmax of the count table.
It is not rewritten when `syntax_ok` is false, and a wrong row is included on purpose.
The model does not parse the answer. The true token is known only because evaluation has the file.

## 1. Inside a function

- File: `project-03/examples/aliases/aliases.py`
- Recovered slot: `FunctionDef`
- Last keyword: `def`
- Bracket: `none`
- After dot: `False`
- Previous token: `self`
- Prediction: `.`
- True token: `.`
- Correct: `True`
- Probability: `1.000000`
- Used backoff: `False`
- syntax_ok: `True`

Prefix tail:

```python
import click


class Config:
    """The config in this example only holds aliases."""

    def __init__(self):
        self
```

## 2. Inside a call

- File: `project-03/docs/conf.py`
- Recovered slot: `Call`
- Last keyword: `import`
- Bracket: `(`
- After dot: `False`
- Previous token: `"Click"`
- Prediction: `)`
- True token: `)`
- Correct: `True`
- Probability: `0.465531`
- Used backoff: `True`
- syntax_ok: `True`

Prefix tail:

```python
from pallets_sphinx_themes import ProjectLink

# Project --------------------------------------------------------------

project = "Click"
copyright = "2014 Pallets"
author = "Pallets"
release, version = get_version("Click"
```

## 3. After a dot

- File: `project-03/examples/aliases/aliases.py`
- Recovered slot: `unparsed`
- Last keyword: `def`
- Bracket: `none`
- After dot: `True`
- Previous token: `.`
- Prediction: `invoke`
- True token: `path`
- Correct: `False`
- Probability: `0.171531`
- Used backoff: `False`
- syntax_ok: `True`

Prefix tail:

```python
import click


class Config:
    """The config in this example only holds aliases."""

    def __init__(self):
        self.
```

## 4. Unparsed prefix

- File: `project-03/docs/conf.py`
- Recovered slot: `unparsed`
- Last keyword: `from`
- Bracket: `none`
- After dot: `False`
- Previous token: `from`
- Prediction: `.`
- True token: `pallets_sphinx_themes`
- Correct: `False`
- Probability: `0.276709`
- Used backoff: `False`
- syntax_ok: `True`

Prefix tail:

```python
from 
```

## 5. Wrong prediction

- File: `project-03/docs/conf.py`
- Recovered slot: `Module`
- Last keyword: `import`
- Bracket: `none`
- After dot: `False`
- Previous token: `"Click"`
- Prediction: `from`
- True token: `copyright`
- Correct: `False`
- Probability: `0.268853`
- Used backoff: `True`
- syntax_ok: `True`

Prefix tail:

```python
from pallets_sphinx_themes import get_version
from pallets_sphinx_themes import ProjectLink

# Project --------------------------------------------------------------

project = "Click"

```
