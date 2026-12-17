"""Objects shared by the editor and the three models.

A prediction is the next token, together with the order that was used, the probability, and whether a shorter context had to be used. A suggestion is the part of that token that Tab inserts after the letters already typed.
"""

import time
from dataclasses import dataclass, replace
from typing import Protocol


@dataclass(frozen=True)
class TokenGuess:
    """one next-token or next-character decision from a count model."""

    text: str
    order_used: int
    probability: float | None
    used_backoff: bool


@dataclass(frozen=True)
class Prediction:
    """what a model returns for one editor prefix or one evaluation position."""

    text: str
    model_id: str
    context_size: int | None = None
    model_order: int | None = None
    probability: float | None = None
    used_backoff: bool = False
    backoff_order: int | None = None
    latency_ms: float = 0.0
    syntax_ok: bool | None = None
    grammar_status: str = ""
    covered: bool = True
    notes: str = ""


@dataclass(frozen=True)
class Suggestion:
    """editor-facing completion. insert_text is what tab should insert."""

    insert_text: str
    full_token: str
    matches_partial: bool
    partial: str
    prediction: Prediction


class Predictor(Protocol):
    model_id: str

    def predict(self, source_prefix: str) -> Prediction:
        """predict the next python token from source that ends at the cursor."""


def cursor_in_string_or_comment(source):
    """heuristic scan. true when the cursor sits inside an unfinished string or comment."""
    index = 0
    length = len(source)
    while index < length:
        char = source[index]
        if char == "#":
            newline = source.find("\n", index)
            if newline == -1:
                return True
            index = newline + 1
            continue
        if char in "\"'":
            triple = source.startswith(char * 3, index)
            delimiter = char * 3 if triple else char
            index += len(delimiter)
            closed = False
            while index < length:
                if source[index] == "\\":
                    index += 2
                    continue
                if source.startswith(delimiter, index):
                    index += len(delimiter)
                    closed = True
                    break
                index += 1
            if not closed:
                return True
            continue
        index += 1
    return False


def strip_partial(source_prefix):
    """
    split a typed prefix into (context before the current token, partial token).
    a partial is a trailing name or number with no whitespace after it.
    `for item in ` has an empty partial. `for item in ra` has partial `ra`.
    """
    if not source_prefix or source_prefix[-1].isspace():
        return source_prefix, ""
    index = len(source_prefix)
    while index > 0 and (source_prefix[index - 1].isalnum() or source_prefix[index - 1] == "_"):
        index -= 1
    partial = source_prefix[index:]
    if not partial:
        return source_prefix, ""
    if partial[0].isalpha() or partial[0] == "_" or partial[0].isdigit():
        return source_prefix[:index], partial
    return source_prefix, ""


def suggest(predictor, source_prefix):
    """
    live suggestion. the model sees only the code before the current partial token.
    if the predicted token doesn't continue what the user already typed, nothing is inserted.
    """
    model_id = getattr(predictor, "model_id", "unknown")
    if cursor_in_string_or_comment(source_prefix):
        prediction = Prediction(
            text="",
            model_id=model_id,
            covered=False,
            notes="cursor is inside a string or comment",
        )
        return Suggestion("", "", False, "", prediction)

    context, partial = strip_partial(source_prefix)
    started = time.perf_counter()
    prediction = predictor.predict(context)
    elapsed = (time.perf_counter() - started) * 1000.0
    if not prediction.latency_ms:
        prediction = replace(prediction, latency_ms=elapsed)

    full = prediction.text or ""
    if partial:
        if full.startswith(partial):
            return Suggestion(full[len(partial):], full, True, partial, prediction)
        return Suggestion("", full, False, partial, prediction)
    return Suggestion(full, full, bool(full), "", prediction)


def suggestion_to_dict(suggestion):
    prediction = suggestion.prediction
    return {
        "insert_text": suggestion.insert_text,
        "full_token": suggestion.full_token,
        "matches_partial": suggestion.matches_partial,
        "partial": suggestion.partial,
        "model_id": prediction.model_id,
        "context_size": prediction.context_size,
        "model_order": prediction.model_order,
        "probability": prediction.probability,
        "used_backoff": prediction.used_backoff,
        "backoff_order": prediction.backoff_order,
        "latency_ms": prediction.latency_ms,
        "syntax_ok": prediction.syntax_ok,
        "grammar_status": prediction.grammar_status,
        "covered": prediction.covered,
        "notes": prediction.notes,
    }
