"""Word n-gram counts for the next kept Python token.

Each context length up to n has its own table. Prediction starts at the longest context that was seen and walks down to the unigram. The chosen token is the one with the highest count, and an equal count goes to the later string. When the saved word model stores a vocabulary size, the probability shown for that token is add-one, with one extra category for a word that never appeared in training. That extra count does not change which token is chosen.
"""

import io
import tokenize
from collections import Counter
from pathlib import Path

from src.predictor import TokenGuess

SKIP_TYPES = {
    tokenize.ENCODING,
    tokenize.COMMENT,
    tokenize.NL,
    tokenize.NEWLINE,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENDMARKER,
}


def load_python_files(folder):
    folder = Path(folder)
    if not folder.exists():
        return []
    return sorted(path for path in folder.rglob("*.py") if path.is_file())


def load_training_files(folder):
    folder = Path(folder)
    if folder.name != "train":
        raise ValueError("training can only read a folder named train, not " + folder.name)
    return load_python_files(folder)


def tokenize_python(source):
    tokens = []
    try:
        reader = io.StringIO(source).readline
        for tok in tokenize.generate_tokens(reader):
            if tok.type in SKIP_TYPES:
                continue
            if tok.string == "":
                continue
            tokens.append(tok.string)
    except (tokenize.TokenError, IndentationError, SyntaxError, UnicodeError):
        return None
    return tokens


def read_token_sequences(paths):
    sequences = []
    skipped = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            skipped.append(path)
            continue
        tokens = tokenize_python(text)
        if tokens is None:
            skipped.append(path)
            continue
        if tokens:
            sequences.append(tokens)
    return sequences, skipped


def build_ngram_model(sequences, n):
    if not isinstance(n, int) or n < 1 or n > 10:
        raise ValueError("n must be an integer from 1 to 10")
    tables = [{} for _ in range(n)]
    for sequence in sequences:
        for index, token in enumerate(sequence):
            longest = min(n - 1, index)
            for length in range(longest + 1):
                context = () if length == 0 else tuple(sequence[index - length:index])
                bucket = tables[length].get(context)
                if bucket is None:
                    bucket = Counter()
                    tables[length][context] = bucket
                bucket[token] += 1
    best = [{context: most_common_item(counter) for context, counter in table.items()} for table in tables]
    return {"n": n, "tables": tables, "best": best}


def most_common_item(counter):
    """Highest count wins. An equal count goes to the later string."""
    return max(counter.items(), key=lambda item: (item[1], item[0]))[0]


def _winner_count_total(bucket, cached_winner=None):
    """winner, its count, and the bucket total. a compact bucket is that triple."""
    if isinstance(bucket, tuple):
        winner, count, total = bucket
        return winner, count, total
    winner = cached_winner if cached_winner is not None else most_common_item(bucket)
    return winner, bucket[winner], sum(bucket.values())


def detail_from_model(model, context, empty_key):
    """
    longest stored context, then shorter ones, then the unigram.
    order_used is the matched context length plus one.
    used_backoff is true when that order is shorter than min(n, len(context)+1).
    the selected token is the winning count. a word model that stores vocab_size
    reports that token's add-one probability, including one unseen-word category.
    every other model reports the winning count divided by the bucket total.
    """
    order = model["n"]
    available = len(context)
    supportable = order if available + 1 > order else available + 1
    tables = model["tables"]
    best = model.get("best")
    for length in range(order - 1, -1, -1):
        if length == 0:
            key = empty_key
        else:
            if available < length:
                continue
            tail = context[-length:]
            key = tuple(tail) if isinstance(empty_key, tuple) else tail
        bucket = tables[length].get(key)
        if not bucket:
            continue
        cached = None
        if best is not None:
            cached = best[length].get(key)
        winner, count, total = _winner_count_total(bucket, cached)
        if not total or winner is None:
            continue
        order_used = length + 1
        return TokenGuess(
            text=winner,
            order_used=order_used,
            probability=outcome_probability(model, count, total),
            used_backoff=order_used < supportable,
        )
    return TokenGuess(text="", order_used=0, probability=None, used_backoff=False)


def predict_next_token_detail(model, context_tokens):
    if context_tokens is None:
        context_tokens = ()
    return detail_from_model(model, context_tokens, ())


def predict_next_token(model, context_tokens):
    text = predict_next_token_detail(model, context_tokens).text
    return text if text else None


def vocabulary_from_model(model):
    """distinct tokens seen as unigram outcomes during training."""
    unigram = model["tables"][0].get(())
    if not unigram:
        return set()
    if isinstance(unigram, tuple):
        return set()
    return set(unigram.keys())


def stored_vocab_size(model):
    """training vocabulary size already stored on the model. never guessed."""
    size = model.get("vocab_size")
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        return None
    return size


def word_add_one_support(model):
    """|V|+1 for a word model that recorded how many distinct tokens it saw."""
    if model.get("family") != "word":
        return None
    size = stored_vocab_size(model)
    if size is None:
        return None
    return size + 1


def outcome_probability(model, count, total):
    """add-one for a prepared word model; otherwise the observed share."""
    support = word_add_one_support(model)
    if support is None:
        return count / total
    return add_k_probability(count, total, support, k=1.0)


def add_k_probability(count, total, vocab_size, k=1.0):
    """
    laplace / add-k probability for one outcome.

    an unseen token uses count=0 and still receives mass k / (total + k * vocab_size).
    adding the same k to every outcome does not change which observed token wins.
    """
    if k < 0:
        raise ValueError("k must be non-negative")
    if total < 0 or count < 0:
        raise ValueError("count and total must be non-negative")
    if vocab_size < 1:
        raise ValueError("vocab_size must be at least 1")
    return (count + k) / (total + k * vocab_size)


def smoothing_support(model):
    """
    number of add-one outcomes, including one category for a word never seen.

    a compact word model must carry vocab_size. a full counter can supply the
    same count from its unigram. a missing vocabulary is not replaced with a guess.
    """
    prepared = word_add_one_support(model)
    if prepared is not None:
        return prepared
    observed = vocabulary_from_model(model)
    if not observed:
        return None
    return len(observed) + 1


def unseen_token_add_k_probability(model, context_tokens, k=1.0):
    """
    probability mass assigned to a token that never appeared in training.

    uses the same backoff context that the count winner would match, then applies
    add-k with vocabulary size |V|+1 so the reserved unseen outcome is included.
    this is one extra category. it is not the spelling of a particular new name.
    """
    support = smoothing_support(model)
    if support is None:
        return None
    guess = predict_next_token_detail(model, context_tokens)
    if guess.order_used <= 0:
        return None
    length = guess.order_used - 1
    if length == 0:
        key = ()
    else:
        key = tuple(context_tokens[-length:])
    bucket = model["tables"][length].get(key)
    if not bucket:
        return None
    _, _, total = _winner_count_total(bucket)
    return add_k_probability(0, total, support, k=k)


def context_count(model):
    return len(model["tables"][model["n"] - 1])
