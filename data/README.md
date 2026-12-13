# Dataset

This folder holds the Mini-Copilot dataset.

- `sources.md` lists the ten public Python repositories, licenses, and pinned commits.
- `raw/project-01` through `raw/project-10` are the restored checkouts. Git ignores these trees.
- `processed/train` and `processed/test` are the prepared split. Git ignores the copied source files and keeps `split-info.txt`.

Restore and prepare the data with:

```bash
.venv/bin/python scripts/restore_sources.py
.venv/bin/python src/prepare_dataset.py
```

The split keeps whole projects on one side. The recorded file counts are 1,248 Python files, 884 training files (70.83%), and 364 testing files (29.17%). Training repositories are requests, flask, typer, attrs, schedule, python-dotenv, and alive-progress. Testing repositories are click, rich, and httpx.

Only `.py` files are copied. The tokenizer later drops comments, encoding markers, newlines, indentation, and the end marker. Empty files stay in the file count and contribute no tokens.
