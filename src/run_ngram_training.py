# trains letter and word models for n = 1..10 on data/processed/train only
# the n=10 tables already contain every shorter context, so each smaller n is that prefix
# this does not read the test set and does not score accuracy

from pathlib import Path

from src.letter_ngram import build_letter_model, context_count as letter_contexts
from src.letter_ngram import read_character_sequences
from src.model_store import MODELS_DIR, WORD_FILENAME, LETTER_FILENAME, save_compact
from src.word_ngram import (
    build_ngram_model,
    context_count,
    load_training_files,
    read_token_sequences,
)

ROOT = Path(__file__).resolve().parent.parent
TRAIN_DIR = ROOT / "data" / "processed" / "train"
OUT_PATH = ROOT / "results" / "week9-training.txt"


def log(lines, message):
    print(message)
    lines.append(message)


def main():
    lines = []
    paths = load_training_files(TRAIN_DIR)
    sequences, skipped_tokens = read_token_sequences(paths)
    texts, skipped_chars = read_character_sequences(paths)

    log(lines, "training folder: " + str(TRAIN_DIR))
    log(lines, "training Python files found: " + str(len(paths)))
    log(lines, "word sequences used: " + str(len(sequences)))
    log(lines, "word files skipped: " + str(len(skipped_tokens)))
    log(lines, "letter sequences used: " + str(len(texts)))
    log(lines, "letter files skipped: " + str(len(skipped_chars)))

    word_full = build_ngram_model(sequences, 10)
    for n in range(1, 11):
        word_model = {"n": n, "tables": word_full["tables"][:n]}
        log(lines, "Word n=" + str(n) + " trained")
        log(lines, "  contexts: " + str(context_count(word_model)))
        log(lines, "  training Python files used: " + str(len(sequences)))
    word_path = save_compact(word_full, MODELS_DIR / WORD_FILENAME, "word")
    del word_full

    letter_full = build_letter_model(texts, 10)
    for n in range(1, 11):
        letter_model = {"n": n, "tables": letter_full["tables"][:n]}
        log(lines, "Letter n=" + str(n) + " trained")
        log(lines, "  contexts: " + str(letter_contexts(letter_model)))
        log(lines, "  training Python files used: " + str(len(texts)))
    letter_path = save_compact(letter_full, MODELS_DIR / LETTER_FILENAME, "letter")
    del letter_full

    log(lines, "saved compact word model: " + word_path.name)
    log(lines, "saved compact letter model: " + letter_path.name)
    log(lines, "training completed successfully")
    OUT_PATH.write_text("\n".join(lines) + "\n")
    print("wrote", OUT_PATH)


if __name__ == "__main__":
    main()
