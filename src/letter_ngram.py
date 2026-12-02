# letter n-gram model
# each character is a token, including spaces and newlines, because those are part of the source
# the counting idea matches the word model: a context maps to a Counter of next characters
# backoff drops characters from the left until a context that was actually counted is found

from collections import Counter
from pathlib import Path

from src.word_ngram import (
    detail_from_model,
    load_python_files,
    load_training_files,
    most_common_item,
)


def read_character_sequences(paths):
    sequences = []
    skipped = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            skipped.append(path)
            continue
        if text:
            sequences.append(text)
    return sequences, skipped


def build_letter_model(texts, n):
    if not isinstance(n, int) or n < 1 or n > 10:
        raise ValueError("n must be an integer from 1 to 10")
    tables = [{} for _ in range(n)]
    for text in texts:
        for index, char in enumerate(text):
            longest = min(n - 1, index)
            for length in range(longest + 1):
                context = "" if length == 0 else text[index - length:index]
                bucket = tables[length].get(context)
                if bucket is None:
                    bucket = Counter()
                    tables[length][context] = bucket
                bucket[char] += 1
    best = [{context: most_common_item(counter) for context, counter in table.items()} for table in tables]
    return {"n": n, "tables": tables, "best": best}


def predict_next_char_detail(model, context_text):
    if not context_text:
        context_text = ""
    return detail_from_model(model, context_text, "")


def predict_next_char(model, context_text):
    text = predict_next_char_detail(model, context_text).text
    return text if text else None


def predict_word(model, context_text, max_chars=40):
    """
    Keep predicting characters until whitespace or max_chars.
    One character of edit distance is only 0 or 1, so a word-sized guess is what we compare later.
    The true word length is not used here.
    """
    built = []
    context = context_text
    for _ in range(max_chars):
        char = predict_next_char(model, context)
        if char is None or char.isspace():
            break
        built.append(char)
        context += char
    return "".join(built)


def context_count(model):
    return len(model["tables"][model["n"] - 1])


def training_texts(folder):
    paths = load_training_files(folder)
    texts, skipped = read_character_sequences(paths)
    return paths, texts, skipped


def test_texts(folder):
    folder = Path(folder)
    if folder.name == "train":
        raise ValueError("evaluation text should be read from the test folder")
    paths = load_python_files(folder)
    texts, skipped = read_character_sequences(paths)
    return paths, texts, skipped
