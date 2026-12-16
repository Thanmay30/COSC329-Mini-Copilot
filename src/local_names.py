"""Suggestions drawn from names already used in the current source."""

import re

from src.predictor import cursor_in_string_or_comment

KEYWORDS = {
    "False", "None", "True", "and", "as", "assert", "async", "await", "break",
    "class", "continue", "def", "del", "elif", "else", "except", "finally",
    "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal",
    "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
}

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def names_already_used(source_prefix):
    """Return identifiers from the prefix, most recently used first."""
    found = []
    seen = set()
    for match in reversed(list(_NAME.finditer(source_prefix or ""))):
        name = match.group(0)
        if name in KEYWORDS or name in seen:
            continue
        seen.add(name)
        found.append(name)
    return found


def local_name_choices(source_prefix, partial, limit=3):
    """
    Names already used in this source that can continue the current partial.

    A name is offered only when it is longer than the partial and starts with it.
    An empty partial offers the most recently used names.
    """
    partial = partial or ""
    choices = []
    for name in names_already_used(source_prefix):
        if partial:
            if name == partial or not name.startswith(partial):
                continue
            insert = name[len(partial):]
        else:
            insert = name
        if not insert:
            continue
        choices.append({
            "full_token": name,
            "insert_text": insert,
            "source": "local-name",
        })
        if len(choices) >= limit:
            break
    return choices


def editor_choices(source_prefix, suggestion, limit=4):
    """Model suggestion first, then names already used in this source."""
    if cursor_in_string_or_comment(source_prefix or ""):
        return []
    choices = []
    seen = set()
    full = suggestion.full_token or ""
    if full and suggestion.insert_text:
        choices.append({
            "full_token": full,
            "insert_text": suggestion.insert_text,
            "source": "model",
        })
        seen.add(full)
    for item in local_name_choices(source_prefix, suggestion.partial, limit=limit):
        if item["full_token"] in seen:
            continue
        choices.append(item)
        seen.add(item["full_token"])
        if len(choices) >= limit:
            break
    return choices
