"""Save the n-gram tables in a smaller form and load them for the editor.

Each context keeps the winning token, that token's count, and the bucket total. A shorter order is read from the order-10 tables, so the lower orders are not trained again. The word file also stores how many distinct training tokens were seen. The add-one probability uses that size.
"""

import json
import pickle
import re
from pathlib import Path

from src.examples import tokenize_prefix
from src.letter_ngram import predict_next_char_detail
from src.predictor import Prediction
from src.token_complete import complete_token
from src.word_ngram import most_common_item, predict_next_token_detail, vocabulary_from_model

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
WORD_FILENAME = "word_ngrams.pkl"
LETTER_FILENAME = "letter_ngrams.pkl"
MANIFEST_FILENAME = "manifest.json"

_MODEL_ID = re.compile(r"^(word|letter)-ngram-n([1-9]|10)$")
_LOADED = {}

LETTER_NOTE = (
    "probability, context_size, used_backoff, and backoff_order "
    "describe the first character only"
)


def compact_model(model, consume=False):
    """copy a counter model into (winner, winner_count, total) buckets."""
    tables = []
    source = model["tables"]
    best = model.get("best")
    for index, table in enumerate(source):
        compact = {}
        for context, counter in table.items():
            if isinstance(counter, tuple):
                winner, count, total = counter
                if winner is None or not total:
                    continue
                compact[context] = (winner, count, total)
                continue
            if not counter:
                continue
            winner = most_common_item(counter)
            compact[context] = (winner, counter[winner], sum(counter.values()))
        tables.append(compact)
        if consume:
            source[index] = {}
            if best is not None:
                best[index] = {}
    compacted = {
        "n": model["n"],
        "tables": tables,
        "compact": True,
    }
    if model.get("family"):
        compacted["family"] = model["family"]
    if isinstance(model.get("vocab_size"), int) and model["vocab_size"] >= 1:
        compacted["vocab_size"] = model["vocab_size"]
    return compacted


def slice_model(model, n):
    """smaller n is the prefix of the order-10 tables. counts aren't recomputed."""
    stored = model["n"]
    if not isinstance(n, int) or n < 1 or n > stored:
        raise ValueError("n must be an integer from 1 to " + str(stored))
    sliced = {
        "n": n,
        "tables": model["tables"][:n],
        "compact": bool(model.get("compact", False)),
    }
    if "best" in model:
        sliced["best"] = model["best"][:n]
    if model.get("family"):
        sliced["family"] = model["family"]
    if isinstance(model.get("vocab_size"), int) and model["vocab_size"] >= 1:
        sliced["vocab_size"] = model["vocab_size"]
    return sliced


def save_compact(model, path, family):
    prepared = dict(model)
    prepared["family"] = family
    if family == "word":
        observed = vocabulary_from_model(prepared)
        if not observed and not (isinstance(prepared.get("vocab_size"), int) and prepared["vocab_size"] >= 1):
            raise ValueError("word model has no training vocabulary to smooth over")
        if observed:
            prepared["vocab_size"] = len(observed)
    compact = compact_model(prepared, consume=True)
    compact["family"] = family
    if family == "word":
        compact["vocab_size"] = prepared["vocab_size"]
    _LOADED.pop(family, None)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        pickle.dump(compact, handle, protocol=pickle.HIGHEST_PROTOCOL)
    return path


def save_trained_models(word_model, letter_model):
    word_path = save_compact(word_model, MODELS_DIR / WORD_FILENAME, "word")
    letter_path = save_compact(letter_model, MODELS_DIR / LETTER_FILENAME, "letter")
    _LOADED.clear()
    return word_path, letter_path


def _filename(family):
    if family == "word":
        return WORD_FILENAME
    if family == "letter":
        return LETTER_FILENAME
    raise ValueError("unknown model family: " + str(family))


def load_compact(family):
    if family in _LOADED:
        return _LOADED[family]
    path = MODELS_DIR / _filename(family)
    if not path.is_file():
        raise FileNotFoundError("missing model file: " + path.name)
    with path.open("rb") as handle:
        model = pickle.load(handle)
    if not model.get("compact"):
        raise ValueError(path.name + " is not a compact n-gram model")
    _LOADED[family] = model
    return model


def parse_model_id(model_id):
    match = _MODEL_ID.fullmatch(model_id or "")
    if match is None:
        raise ValueError("model id must look like word-ngram-n10 or letter-ngram-n10")
    return match.group(1), int(match.group(2))


def _prediction(text, model_id, model_order, guess, notes):
    text = text or ""
    if guess is None or not guess.order_used:
        return Prediction(
            text=text,
            model_id=model_id,
            model_order=model_order,
            covered=bool(text),
            notes=notes,
        )
    return Prediction(
        text=text,
        model_id=model_id,
        context_size=guess.order_used - 1,
        model_order=model_order,
        probability=guess.probability,
        used_backoff=guess.used_backoff,
        backoff_order=guess.order_used,
        covered=bool(text),
        notes=notes,
    )


class WordPredictor:
    """next python token from the previous kept tokens in the editor prefix."""

    def __init__(self, model, model_id):
        self.model = model
        self.model_id = model_id

    def predict(self, source_prefix):
        tokens = tokenize_prefix(source_prefix or "")
        guess = predict_next_token_detail(self.model, tokens)
        notes = ""
        size = self.model.get("vocab_size")
        if self.model.get("family") == "word" and isinstance(size, int) and not isinstance(size, bool) and size >= 1:
            notes = "add-one probability of the selected token"
        return _prediction(guess.text, self.model_id, self.model["n"], guess, notes)


class LetterPredictor:
    """
    spell one python token with the character model.
    the reported probability is the first character's count over its bucket total.
    """

    def __init__(self, model, model_id):
        self.model = model
        self.model_id = model_id

    def predict(self, source_prefix):
        order = self.model["n"]
        first = [None]

        def next_char(context_tail):
            guess = predict_next_char_detail(self.model, context_tail)
            if first[0] is None:
                first[0] = guess
            return guess.text or None

        text = complete_token(
            next_char,
            source_prefix or "",
            max_context=order - 1,
        )
        return _prediction(text, self.model_id, order, first[0], LETTER_NOTE)


def load_predictor(model_id):
    """load a saved n-gram and return an object with model_id and predict()."""
    family, n = parse_model_id(model_id)
    model = slice_model(load_compact(family), n)
    if family == "word":
        return WordPredictor(model, model_id)
    return LetterPredictor(model, model_id)


def write_manifest(entries):
    path = MODELS_DIR / MANIFEST_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"models": entries}
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path
