# AST next-token model.
# The same kept Python token as the word n-grams, counted under a syntactic key.
# Counts come only from prefixes. The argmax is never replaced when syntax_ok is false.

import os
import pickle
import sys
import time
from collections import Counter
from multiprocessing import get_context
from pathlib import Path

from src.examples import load_sorted_python_files, parse_source, prefix_window, tokenize_prefix
from src.metrics import levenshtein
from src.predictor import Prediction
from src.syntax_recovery import analyze_prefix, continuation_status

ROOT = Path(__file__).resolve().parent.parent
TRAIN_DIR = ROOT / "data" / "processed" / "train"
TEST_DIR = ROOT / "data" / "processed" / "test"
MODEL_PATH = ROOT / "models" / "ast_model.pkl"
CSV_PATH = ROOT / "results" / "ast_evaluation.csv"
EXAMPLES_PATH = ROOT / "results" / "ast_examples.md"

# Four stored contexts, longest first. context_size is what Prediction reports.
_CONTEXT_SIZE = (4, 3, 1, 0)
_LEVEL_NAME = ("full", "without_previous", "previous", "unigram")
_BLOCK_SLOTS = {
    "FunctionDef",
    "AsyncFunctionDef",
    "ClassDef",
    "For",
    "AsyncFor",
    "While",
    "If",
    "With",
    "AsyncWith",
    "Try",
    "TryStar",
    "ExceptHandler",
    "Match",
    "match_case",
}


def _winner(counter):
    """Higher count wins. Ties go to the lexicographically greater token."""
    best_token = None
    best_count = -1
    for token, count in counter.items():
        if count > best_count or (count == best_count and (best_token is None or token > best_token)):
            best_token = token
            best_count = count
    return best_token, best_count


def _compact(tables):
    compact = []
    for table in tables:
        level = {}
        for key, counter in table.items():
            if not counter:
                continue
            token, count = _winner(counter)
            total = sum(counter.values())
            level[key] = (token, count, total)
        compact.append(level)
    return compact


def _observe(tables, state, token):
    for table, key in zip(tables, state.keys()):
        counter = table.get(key)
        if counter is None:
            counter = Counter()
            table[key] = counter
        counter[token] += 1


def _consume_file(tables, text):
    parsed = parse_source(text)
    if parsed is None:
        return 0, True
    seen = 0
    for token, start in zip(parsed.tokens, parsed.starts):
        window = prefix_window(text, start, max_lines=60)
        _observe(tables, analyze_prefix(window), token)
        seen += 1
    return seen, False


def _train_batch(paths):
    tables = [{} for _ in range(4)]
    tokens = 0
    skipped = 0
    for path in paths:
        path = Path(path)
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            skipped += 1
            continue
        seen, failed = _consume_file(tables, text)
        if failed:
            skipped += 1
            continue
        tokens += seen
    return tables, tokens, skipped


def _merge_tables(base, extra):
    for level in range(4):
        dest = base[level]
        for key, counter in extra[level].items():
            found = dest.get(key)
            if found is None:
                dest[key] = counter
            else:
                found.update(counter)


def _batches(paths, workers):
    batches = [[] for _ in range(workers)]
    for index, path in enumerate(paths):
        batches[index % workers].append(str(path))
    return [batch for batch in batches if batch]


def _map_batches(fn, batches, initializer=None, initargs=()):
    # Set worker state in the parent first. fork copies it, so the model is not pickled per batch.
    if initializer is not None:
        initializer(*initargs)
    if len(batches) <= 1:
        return [fn(batch) for batch in batches]
    context = get_context("fork")
    with context.Pool(processes=len(batches)) as pool:
        return pool.map(fn, batches)


class AstPredictor:
    """Count model. model_id is ast-syntax, which is what the editor loads from the pickle."""

    model_id = "ast-syntax"

    def __init__(self, levels):
        self.model_id = "ast-syntax"
        self.levels = levels

    def predict(self, source_prefix):
        started = time.perf_counter()
        source_prefix = source_prefix or ""
        window = prefix_window(source_prefix, len(source_prefix), max_lines=60)
        state = analyze_prefix(window)
        text = ""
        probability = None
        level = None
        for index, key in enumerate(state.keys()):
            row = self.levels[index].get(key)
            if not row:
                continue
            token, count, total = row
            if total <= 0 or token is None:
                continue
            text = token
            probability = count / total
            level = index
            break
        elapsed = (time.perf_counter() - started) * 1000.0
        used_backoff = level is None or level > 0
        context_size = _CONTEXT_SIZE[level] if level is not None else 0
        level_name = _LEVEL_NAME[level] if level is not None else "empty"
        grammar = continuation_status(window, text)
        return Prediction(
            text=text,
            model_id=self.model_id,
            context_size=context_size,
            model_order=4,
            probability=probability,
            used_backoff=used_backoff,
            backoff_order=context_size if level is not None else None,
            latency_ms=elapsed,
            syntax_ok=_syntax_ok(window, text),
            grammar_status=grammar,
            covered=bool(text),
            notes="ast_slot=" + state.slot + "; context=" + level_name + "; grammar=" + grammar,
        )


def _syntax_ok(prefix, text):
    """True when the tokenizer sees `text` as the next token. Not a rerank."""
    if not text:
        return False
    base = tokenize_prefix(prefix)
    combined = tokenize_prefix(prefix + text)
    if combined[: len(base)] != base:
        return False
    if len(combined) < len(base) + 1:
        return False
    return combined[len(base)] == text


def train_on_sources(sources):
    """Train from complete source strings. Used by the unit tests, not the corpus."""
    tables = [{} for _ in range(4)]
    for source in sources:
        _consume_file(tables, source)
    return AstPredictor(_compact(tables))


def train_directory(folder, workers=None):
    folder = Path(folder)
    if folder.name != "train":
        raise ValueError("training can only read a folder named train, not " + folder.name)
    paths = load_sorted_python_files(folder)
    if workers is None:
        workers = min(8, os.cpu_count() or 1)
    workers = max(1, min(workers, len(paths) or 1))
    batches = _batches(paths, workers)
    print("training files", len(paths), "workers", len(batches), flush=True)
    parts = _map_batches(_train_batch, batches)
    tables = [{} for _ in range(4)]
    tokens = 0
    skipped = 0
    for part_tables, part_tokens, part_skipped in parts:
        _merge_tables(tables, part_tables)
        tokens += part_tokens
        skipped += part_skipped
    print("training tokens", tokens, "skipped files", skipped, flush=True)
    return AstPredictor(_compact(tables)), {"tokens": tokens, "skipped": skipped, "files": len(paths)}


def save_model(model, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # `python -m src.ast_model` would otherwise pickle the class as __main__.AstPredictor.
    model.__class__.__module__ = "src.ast_model"
    with path.open("wb") as handle:
        pickle.dump(model, handle, protocol=pickle.HIGHEST_PROTOCOL)


def load_model(path):
    with Path(path).open("rb") as handle:
        return pickle.load(handle)


def _register_pickle_module():
    """Make the module-run class resolve under its stable import path for pickle."""
    current = sys.modules[__name__]
    imported = sys.modules.get("src.ast_model")
    if imported is not None and imported is not current:
        if getattr(imported, "AstPredictor", None) is not AstPredictor:
            raise RuntimeError("src.ast_model is already loaded as a different AstPredictor class")
    else:
        sys.modules["src.ast_model"] = current


_WORKER_MODEL = None


def _init_eval(model):
    global _WORKER_MODEL
    _WORKER_MODEL = model


def _slot_from_notes(notes):
    for part in notes.split(";"):
        part = part.strip()
        if part.startswith("ast_slot="):
            return part.split("=", 1)[1]
    return ""


def _eval_batch(paths):
    model = _WORKER_MODEL
    predictions = 0
    correct = 0
    distance_sum = 0
    nonempty = 0
    backoff = 0
    latency_sum = 0.0
    skipped = 0
    unparsed = 0
    for path in paths:
        path = Path(path)
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            skipped += 1
            continue
        parsed = parse_source(text)
        if parsed is None:
            skipped += 1
            continue
        for token, start in zip(parsed.tokens, parsed.starts):
            window = prefix_window(text, start, max_lines=60)
            prediction = model.predict(window)
            predicted = prediction.text or ""
            predictions += 1
            if predicted == token:
                correct += 1
            if predicted:
                nonempty += 1
            if prediction.used_backoff:
                backoff += 1
            if _slot_from_notes(prediction.notes) == "unparsed":
                unparsed += 1
            distance_sum += levenshtein(predicted, token)
            latency_sum += prediction.latency_ms
    return predictions, correct, distance_sum, nonempty, backoff, latency_sum, skipped, unparsed


def evaluate(model, folder, workers=None):
    folder = Path(folder)
    paths = load_sorted_python_files(folder)
    if workers is None:
        workers = min(8, os.cpu_count() or 1)
    workers = max(1, min(workers, len(paths) or 1))
    batches = _batches(paths, workers)
    print("evaluating files", len(paths), "workers", len(batches), flush=True)
    parts = _map_batches(_eval_batch, batches, initializer=_init_eval, initargs=(model,))
    totals = [0, 0, 0, 0, 0, 0.0, 0, 0]
    for part in parts:
        for index, value in enumerate(part):
            totals[index] += value
    keys = (
        "predictions",
        "correct",
        "distance_sum",
        "nonempty",
        "backoff",
        "latency_sum",
        "skipped",
        "unparsed",
    )
    return dict(zip(keys, totals))


def _ratio(part, total):
    if total == 0:
        return 0.0
    return part / total


def write_evaluation_csv(stats, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    predictions = stats["predictions"]
    fields = [
        "ast",
        "",
        "python-token",
        str(predictions),
        str(stats["correct"]),
        f"{_ratio(stats['correct'], predictions):.6f}",
        f"{_ratio(stats['distance_sum'], predictions):.6f}",
        f"{_ratio(stats['nonempty'], predictions):.6f}",
        f"{_ratio(stats['backoff'], predictions):.6f}",
        f"{_ratio(stats['latency_sum'], predictions):.6f}",
        str(stats["skipped"]),
        str(stats["unparsed"]),
        f"{_ratio(stats['unparsed'], predictions):.6f}",
    ]
    text = "family,n,target,predictions,correct,accuracy,mean_edit_distance,coverage,backoff_rate,mean_latency_ms,skipped_files,unparsed,unparsed_rate\n"
    text += ",".join(fields) + "\n"
    path.write_text(text, encoding="utf-8")
    return path


def _tail(window, lines=8):
    parts = window.split("\n")
    chosen = parts[-lines:]
    clipped = []
    for line in chosen:
        if len(line) > 120:
            clipped.append(line[:117] + "...")
        else:
            clipped.append(line)
    return "\n".join(clipped)


def collect_examples(model, folder, limit_tokens=40000):
    """First matching cursor in sorted test order for each example bucket."""
    buckets = {"wrong": None, "call": None, "block": None, "dot": None, "unparsed": None}
    seen = 0
    stop = False
    for path in load_sorted_python_files(folder):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        parsed = parse_source(text)
        if parsed is None:
            continue
        relative = str(path.relative_to(folder))
        for token, start in zip(parsed.tokens, parsed.starts):
            window = prefix_window(text, start, max_lines=60)
            state = analyze_prefix(window)
            prediction = model.predict(window)
            seen += 1
            record = {
                "path": relative,
                "slot": state.slot,
                "keyword": state.keyword,
                "bracket": state.bracket,
                "after_dot": state.after_dot,
                "previous": state.previous,
                "prediction": prediction.text,
                "truth": token,
                "probability": prediction.probability,
                "used_backoff": prediction.used_backoff,
                "syntax_ok": prediction.syntax_ok,
                "context": prediction.notes,
                "tail": _tail(window),
            }
            correct = prediction.text == token
            record["correct"] = correct
            # A blank cursor predicting `import` is a real miss, but a later miss with code is easier to read.
            # Keep each bucket's own dict. A parsed-slot miss is separate from the unparsed miss.
            if (
                buckets["wrong"] is None
                and prediction.text
                and not correct
                and state.slot != "unparsed"
                and not state.after_dot
                and state.previous
                and record["tail"].strip()
            ):
                buckets["wrong"] = dict(record)
            if buckets["call"] is None and correct and state.slot == "Call":
                buckets["call"] = dict(record)
            if buckets["block"] is None and correct and state.slot in _BLOCK_SLOTS:
                buckets["block"] = dict(record)
            if buckets["dot"] is None and state.after_dot and prediction.text:
                buckets["dot"] = dict(record)
            if buckets["unparsed"] is None and state.slot == "unparsed" and prediction.text and not state.after_dot:
                buckets["unparsed"] = dict(record)
            if all(buckets.values()):
                chosen = []
                for name in ("block", "call", "dot", "unparsed", "wrong"):
                    buckets[name]["role"] = name
                    chosen.append(buckets[name])
                return chosen, seen
            if seen >= limit_tokens:
                stop = True
                break
        if stop:
            break
    found = []
    for name in ("block", "call", "dot", "unparsed", "wrong"):
        record = buckets[name]
        if record is not None:
            record["role"] = name
            found.append(record)
    return found, seen


def write_examples(records, path):
    path = Path(path)
    titles = {
        "FunctionDef": "Inside a function",
        "AsyncFunctionDef": "Inside an async function",
        "ClassDef": "Inside a class",
        "Call": "Inside a call",
        "If": "Inside an if",
        "For": "Inside a for",
        "While": "Inside a while",
        "unparsed": "Recovery failed",
    }
    lines = [
        "# AST prediction examples",
        "",
        "Each prefix is a real cursor from `data/processed/test`.",
        "The model saw only the last 60 lines of that prefix.",
        "The prediction is the argmax of the count table.",
        "It is not rewritten when `syntax_ok` is false, and a wrong row is included on purpose.",
        "The model does not parse the answer. The true token is known only because evaluation has the file.",
        "",
    ]
    for index, record in enumerate(records, start=1):
        correct = record["prediction"] == record["truth"]
        role = record.get("role", "")
        if role == "wrong":
            heading = "Wrong prediction"
        elif role == "dot":
            heading = "After a dot"
        elif role == "unparsed":
            heading = "Unparsed prefix"
        elif role == "call":
            heading = "Inside a call"
        elif role == "block":
            heading = titles.get(record["slot"], "Inside a block")
        else:
            heading = titles.get(record["slot"], record["slot"])
        probability = "none" if record["probability"] is None else f"{record['probability']:.6f}"
        lines.extend(
            [
                f"## {index}. {heading}",
                "",
                f"- File: `{record['path']}`",
                f"- Recovered slot: `{record['slot']}`",
                f"- Last keyword: `{record['keyword']}`",
                f"- Bracket: `{record['bracket']}`",
                f"- After dot: `{record['after_dot']}`",
                f"- Previous token: `{record['previous']}`",
                f"- Prediction: `{record['prediction']}`",
                f"- True token: `{record['truth']}`",
                f"- Correct: `{correct}`",
                f"- Probability: `{probability}`",
                f"- Used backoff: `{record['used_backoff']}`",
                f"- syntax_ok: `{record['syntax_ok']}`",
                "",
                "Prefix tail:",
                "",
                "```python",
                record["tail"],
                "```",
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main():
    model, train_info = train_directory(TRAIN_DIR)
    save_model(model, MODEL_PATH)
    print("wrote", MODEL_PATH, flush=True)
    stats = evaluate(model, TEST_DIR)
    csv_path = write_evaluation_csv(stats, CSV_PATH)
    print("wrote", csv_path, flush=True)
    records, examined = collect_examples(model, TEST_DIR)
    write_examples(records, EXAMPLES_PATH)
    print("wrote", EXAMPLES_PATH, "from", examined, "cursors", flush=True)
    predictions = stats["predictions"]
    print("train_files", train_info["files"], flush=True)
    print("train_tokens", train_info["tokens"], flush=True)
    print("train_skipped", train_info["skipped"], flush=True)
    print("predictions", predictions, flush=True)
    print("correct", stats["correct"], flush=True)
    print("accuracy", f"{_ratio(stats['correct'], predictions):.6f}", flush=True)
    print("mean_edit_distance", f"{_ratio(stats['distance_sum'], predictions):.6f}", flush=True)
    print("coverage", f"{_ratio(stats['nonempty'], predictions):.6f}", flush=True)
    print("backoff_rate", f"{_ratio(stats['backoff'], predictions):.6f}", flush=True)
    print("mean_latency_ms", f"{_ratio(stats['latency_sum'], predictions):.6f}", flush=True)
    print("skipped_files", stats["skipped"], flush=True)
    print("unparsed", stats["unparsed"], flush=True)
    print("unparsed_rate", f"{_ratio(stats['unparsed'], predictions):.6f}", flush=True)


if __name__ == "__main__":
    _register_pickle_module()
    main()
