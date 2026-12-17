"""regenerate the compact comparison figure from the full-token csv rows."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def main():
    with (RESULTS / "evaluation.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with (RESULTS / "ast_evaluation.csv").open(newline="", encoding="utf-8") as handle:
        rows.extend(csv.DictReader(handle))
    selected = [
        next(row for row in rows if row["family"] == "letter" and row["n"] == "10"),
        next(row for row in rows if row["family"] == "word" and row["n"] == "5"),
        next(row for row in rows if row["family"] == "word" and row["n"] == "10"),
        next(row for row in rows if row["family"] == "ast"),
    ]
    labels = ["letter n=10", "word n=5", "word n=10", "AST"]
    accuracy = [float(row["accuracy"]) for row in selected]
    edit = [float(row["mean_edit_distance"]) for row in selected]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(labels, accuracy)
    axes[0].set_title("Exact-match accuracy")
    axes[0].set_ylabel("accuracy")
    axes[1].bar(labels, edit)
    axes[1].set_title("Mean edit distance")
    axes[1].set_ylabel("Levenshtein distance")
    for axis in axes:
        axis.tick_params(axis="x", rotation=20)
        axis.grid(axis="y", alpha=0.25)
        axis.set_axisbelow(True)
    fig.suptitle("468,931 held-out Python-token targets · full evaluation")
    fig.tight_layout()
    destination = RESULTS / "figures" / "model_comparison.png"
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=160, bbox_inches="tight")
    print("wrote", destination)

    ngram_rows = [row for row in rows if row["family"] in ("word", "letter")]
    fig, axis = plt.subplots(figsize=(8, 4.5))
    for family, label in (("word", "word token"), ("letter", "letter token")):
        series = sorted((row for row in ngram_rows if row["family"] == family), key=lambda row: int(row["n"]))
        axis.plot(
            [int(row["n"]) for row in series],
            [float(row["coverage"]) for row in series],
            marker="o",
            label=label,
        )
    axis.set_title("Token coverage · 468,931 held-out targets")
    axis.set_xlabel("n")
    axis.set_ylabel("nonempty predictions / targets")
    axis.set_xticks(range(1, 11))
    axis.set_ylim(-0.02, 1.02)
    axis.grid(alpha=0.25)
    axis.legend()
    destination = RESULTS / "figures" / "coverage_vs_n.png"
    fig.tight_layout()
    fig.savefig(destination, dpi=160, bbox_inches="tight")
    print("wrote", destination)

    fig, axis = plt.subplots(figsize=(8, 4.5))
    for family, label in (("word", "word token"), ("letter", "letter token")):
        series = sorted((row for row in ngram_rows if row["family"] == family), key=lambda row: int(row["n"]))
        axis.plot(
            [int(row["n"]) for row in series],
            [float(row["backoff_rate"]) for row in series],
            marker="o",
            label=label,
        )
    axis.set_title("Backoff rate · 468,931 held-out targets")
    axis.set_xlabel("n")
    axis.set_ylabel("backed-off predictions / targets")
    axis.set_xticks(range(1, 11))
    axis.set_ylim(-0.02, 1.02)
    axis.grid(alpha=0.25)
    axis.legend()
    destination = RESULTS / "figures" / "backoff_vs_n.png"
    fig.tight_layout()
    fig.savefig(destination, dpi=160, bbox_inches="tight")
    print("wrote", destination)

    ast_row = next(row for row in rows if row["family"] == "ast")
    unparsed = int(float(ast_row.get("unparsed", 0)))
    total = int(float(ast_row["predictions"]))
    recovered = max(total - unparsed, 0)
    fig, axis = plt.subplots(figsize=(7, 4))
    axis.bar(["recovered slot", "unparsed"], [recovered, unparsed])
    axis.set_title("AST recovery on the full test set")
    axis.set_ylabel("held-out positions")
    axis.grid(axis="y", alpha=0.25)
    axis.set_axisbelow(True)
    destination = RESULTS / "figures" / "ast_recovery.png"
    fig.tight_layout()
    fig.savefig(destination, dpi=160, bbox_inches="tight")
    print("wrote", destination)


if __name__ == "__main__":
    main()
