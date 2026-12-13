# scores compact models that were trained only on data/processed/train
# every family is scored on the same parse_source positions from data/processed/test
#
# Word model: previous kept tokens, then predict_next_token_detail.
# Letter model: complete_token on the source before that token.
# Empty predictions stay in the denominator.
# Character accuracy is written to its own file and is not a comparison metric.

import csv
import time
from pathlib import Path

from src.examples import load_sorted_python_files, parse_source
from src.letter_ngram import predict_next_char, predict_next_char_detail
from src.metrics import levenshtein
from src.model_store import (
    LETTER_FILENAME,
    WORD_FILENAME,
    load_compact,
    slice_model,
    write_manifest,
)
from src.token_complete import complete_token
from src.word_ngram import predict_next_token_detail

ROOT = Path(__file__).resolve().parent.parent
TEST_DIR = ROOT / "data" / "processed" / "test"
EVAL_PATH = ROOT / "results" / "evaluation.csv"
CHAR_PATH = ROOT / "results" / "letter_character_accuracy.csv"
FIGURE_DIR = ROOT / "results" / "figures"

COLUMNS = [
    "family",
    "n",
    "target",
    "predictions",
    "correct",
    "accuracy",
    "mean_edit_distance",
    "coverage",
    "backoff_rate",
    "mean_latency_ms",
    "skipped_files",
]

# Week 9 word-token figures. Same tokenizer, so a mismatch is a bug, not a new score.
WEEK9_WORD_N10_ACCURACY = "0.3114"
WEEK9_WORD_N5_EDIT = "4.6619"


def ratio(part, total):
    if total == 0:
        return 0.0
    return part / total


def load_test_files():
    parsed = []
    skipped = 0
    for path in load_sorted_python_files(TEST_DIR):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            skipped += 1
            continue
        file = parse_source(text)
        if file is None:
            skipped += 1
            continue
        parsed.append(file)
    return parsed, skipped


def _progress(label, index, total):
    if index % 50 == 0:
        print("  " + label + " file " + str(index) + "/" + str(total), flush=True)


def score_word(model, files):
    correct = 0
    total = 0
    distance_sum = 0
    nonempty = 0
    backoff = 0
    latency_ms = 0.0
    width = model["n"] - 1
    label = "word n=" + str(model["n"])
    file_count = len(files)
    for file_index, file in enumerate(files):
        _progress(label, file_index, file_count)
        tokens = file.tokens
        for index, expected in enumerate(tokens):
            context = tokens[max(0, index - width):index]
            started = time.perf_counter()
            guess = predict_next_token_detail(model, context)
            latency_ms += (time.perf_counter() - started) * 1000.0
            predicted = guess.text or ""
            total += 1
            if predicted == expected:
                correct += 1
            distance_sum += levenshtein(predicted, expected)
            if predicted:
                nonempty += 1
            if guess.used_backoff:
                backoff += 1
    return {
        "predictions": total,
        "correct": correct,
        "distance_sum": distance_sum,
        "nonempty": nonempty,
        "backoff": backoff,
        "latency_ms": latency_ms,
    }


def score_letter_tokens(model, files):
    correct = 0
    total = 0
    distance_sum = 0
    nonempty = 0
    backoff = 0
    latency_ms = 0.0
    width = model["n"] - 1
    first = [None]
    label = "letter n=" + str(model["n"])
    file_count = len(files)

    def next_char(context_tail):
        guess = predict_next_char_detail(model, context_tail)
        if first[0] is None:
            first[0] = guess
        return guess.text or None

    for file_index, file in enumerate(files):
        _progress(label, file_index, file_count)
        text = file.text
        for index, expected in enumerate(file.tokens):
            start = file.starts[index]
            if width == 0:
                prefix = ""
            else:
                prefix = text[max(0, start - width):start]
            first[0] = None
            started = time.perf_counter()
            predicted = complete_token(next_char, prefix, max_context=width) or ""
            latency_ms += (time.perf_counter() - started) * 1000.0
            guess = first[0]
            total += 1
            if predicted == expected:
                correct += 1
            distance_sum += levenshtein(predicted, expected)
            if predicted:
                nonempty += 1
            if guess is not None and guess.used_backoff:
                backoff += 1
    return {
        "predictions": total,
        "correct": correct,
        "distance_sum": distance_sum,
        "nonempty": nonempty,
        "backoff": backoff,
        "latency_ms": latency_ms,
    }


def score_letter_characters(model, files):
    correct = 0
    total = 0
    width = model["n"] - 1
    label = "chars n=" + str(model["n"])
    file_count = len(files)
    for file_index, file in enumerate(files):
        _progress(label, file_index, file_count)
        text = file.text
        for index, expected in enumerate(text):
            if width == 0:
                context = ""
            else:
                context = text[max(0, index - width):index]
            predicted = predict_next_char(model, context) or ""
            total += 1
            if predicted == expected:
                correct += 1
    return correct, total


def finish_row(family, n, skipped, stats):
    total = stats["predictions"]
    return {
        "family": family,
        "n": n,
        "target": "python-token",
        "predictions": total,
        "correct": stats["correct"],
        "accuracy": ratio(stats["correct"], total),
        "mean_edit_distance": ratio(stats["distance_sum"], total),
        "coverage": ratio(stats["nonempty"], total),
        "backoff_rate": ratio(stats["backoff"], total),
        "mean_latency_ms": ratio(stats["latency_ms"], total),
        "skipped_files": skipped,
    }


def write_evaluation(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "family": row["family"],
                "n": row["n"],
                "target": row["target"],
                "predictions": row["predictions"],
                "correct": row["correct"],
                "accuracy": format(row["accuracy"], ".6f"),
                "mean_edit_distance": format(row["mean_edit_distance"], ".6f"),
                "coverage": format(row["coverage"], ".6f"),
                "backoff_rate": format(row["backoff_rate"], ".6f"),
                "mean_latency_ms": format(row["mean_latency_ms"], ".6f"),
                "skipped_files": row["skipped_files"],
            })


def write_character_accuracy(path, rows):
    fields = ["family", "n", "target", "predictions", "correct", "accuracy", "role", "note"]
    note = "diagnostic next-character accuracy; not comparable to python-token accuracy"
    with path.open("w", newline="") as handle:
        handle.write("# diagnostic only. Do not compare these rows with evaluation.csv.\n")
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for n, correct, total in rows:
            writer.writerow({
                "family": "letter",
                "n": n,
                "target": "next-character",
                "predictions": total,
                "correct": correct,
                "accuracy": format(ratio(correct, total), ".6f"),
                "role": "diagnostic",
                "note": note,
            })


def write_figures(rows):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    word = [row for row in rows if row["family"] == "word"]
    letter = [row for row in rows if row["family"] == "letter"]
    word_n = [row["n"] for row in word]
    letter_n = [row["n"] for row in letter]

    figure, axis = plt.subplots(figsize=(8, 4.8))
    axis.plot(word_n, [row["accuracy"] for row in word], marker="o", label="word token")
    axis.plot(letter_n, [row["accuracy"] for row in letter], marker="o", label="letter token")
    axis.set_xlabel("n")
    axis.set_ylabel("accuracy")
    axis.set_xticks(range(1, 11))
    axis.set_title("Token prediction accuracy on the held-out repositories")
    axis.legend()
    axis.grid(True, alpha=0.3)
    figure.tight_layout()
    accuracy_path = FIGURE_DIR / "accuracy_vs_n.png"
    figure.savefig(accuracy_path, dpi=140)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(8, 4.8))
    axis.plot(word_n, [row["mean_edit_distance"] for row in word], marker="o", label="word token")
    axis.plot(letter_n, [row["mean_edit_distance"] for row in letter], marker="o", label="letter token")
    axis.set_xlabel("n")
    axis.set_ylabel("mean edit distance")
    axis.set_xticks(range(1, 11))
    axis.set_title("Token prediction edit distance on the held-out repositories")
    axis.legend()
    axis.grid(True, alpha=0.3)
    figure.tight_layout()
    distance_path = FIGURE_DIR / "edit_distance_vs_n.png"
    figure.savefig(distance_path, dpi=140)
    plt.close(figure)
    return accuracy_path, distance_path


def _manifest_entry(row, filename, best):
    return {
        "model_id": row["family"] + "-ngram-n" + str(row["n"]),
        "family": row["family"],
        "n": row["n"],
        "path": filename,
        "target": "python-token",
        "accuracy": float(format(row["accuracy"], ".6f")),
        "mean_edit_distance": float(format(row["mean_edit_distance"], ".6f")),
        "best": best,
    }


def manifest_entries(rows):
    """Best token accuracy in each family, then n=10 when that is not already the best."""
    entries = []
    for family, filename in (("word", WORD_FILENAME), ("letter", LETTER_FILENAME)):
        family_rows = [row for row in rows if row["family"] == family]
        best = family_rows[0]
        for row in family_rows[1:]:
            if row["correct"] > best["correct"]:
                best = row
        entries.append(_manifest_entry(best, filename, True))
        longest = family_rows[-1]
        if longest["n"] != best["n"]:
            entries.append(_manifest_entry(longest, filename, False))
    return entries


def check_word_regression(rows):
    by_n = {row["n"]: row for row in rows if row["family"] == "word"}
    accuracy = format(by_n[10]["accuracy"], ".4f")
    distance = format(by_n[5]["mean_edit_distance"], ".4f")
    accuracy_ok = accuracy == WEEK9_WORD_N10_ACCURACY
    distance_ok = distance == WEEK9_WORD_N5_EDIT
    print(
        "regression word n=10 accuracy "
        + accuracy
        + " expected "
        + WEEK9_WORD_N10_ACCURACY
        + (" PASS" if accuracy_ok else " FAIL")
    )
    print(
        "regression word n=5 mean edit distance "
        + distance
        + " expected "
        + WEEK9_WORD_N5_EDIT
        + (" PASS" if distance_ok else " FAIL")
    )
    return accuracy_ok and distance_ok


def main():
    word_full = load_compact("word")
    letter_full = load_compact("letter")
    files, skipped = load_test_files()
    positions = sum(len(file.tokens) for file in files)
    print("evaluated on: " + str(TEST_DIR))
    print("test files scored: " + str(len(files)))
    print("test files skipped: " + str(skipped))
    print("token positions: " + str(positions))

    rows = []
    print("Word models, python-token:")
    for n in range(1, 11):
        stats = score_word(slice_model(word_full, n), files)
        row = finish_row("word", n, skipped, stats)
        rows.append(row)
        print(
            "n="
            + str(n)
            + " accuracy "
            + format(row["accuracy"], ".4f")
            + " edit "
            + format(row["mean_edit_distance"], ".4f")
            + " predictions "
            + str(row["predictions"])
        )

    regression_ok = check_word_regression(rows)
    if not regression_ok:
        print("word regression did not match Week 9; letter scoring will still run")

    print("Letter models, python-token via complete_token:")
    for n in range(1, 11):
        stats = score_letter_tokens(slice_model(letter_full, n), files)
        row = finish_row("letter", n, skipped, stats)
        rows.append(row)
        print(
            "n="
            + str(n)
            + " accuracy "
            + format(row["accuracy"], ".4f")
            + " edit "
            + format(row["mean_edit_distance"], ".4f")
            + " coverage "
            + format(row["coverage"], ".4f")
            + " backoff "
            + format(row["backoff_rate"], ".4f")
            + " predictions "
            + str(row["predictions"])
        )
        if row["predictions"] != positions:
            raise RuntimeError("letter and word positions diverged")

    print("Letter models, next-character diagnostic:")
    character_rows = []
    for n in range(1, 11):
        correct, total = score_letter_characters(slice_model(letter_full, n), files)
        character_rows.append((n, correct, total))
        print("n=" + str(n) + " character accuracy " + format(ratio(correct, total), ".4f") + " predictions " + str(total))

    write_evaluation(EVAL_PATH, rows)
    write_character_accuracy(CHAR_PATH, character_rows)
    accuracy_path, distance_path = write_figures(rows)
    manifest_path = write_manifest(manifest_entries(rows))
    print("wrote", EVAL_PATH)
    print("wrote", CHAR_PATH)
    print("wrote", accuracy_path)
    print("wrote", distance_path)
    print("wrote", manifest_path)
    if not regression_ok:
        print("WARNING: Week 9 word regression failed. Do not treat the curves as confirmed.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
