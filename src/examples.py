# FROZEN SHARED CONTRACT. Lead architect owns this file.
# Shared prediction positions. Every model family is scored on these tokens.

import io
import tokenize
from dataclasses import dataclass
from pathlib import Path

# Must stay identical to src.word_ngram.SKIP_TYPES. tests/test_shared.py checks that.
SKIP_TYPES = {
    tokenize.ENCODING,
    tokenize.COMMENT,
    tokenize.NL,
    tokenize.NEWLINE,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENDMARKER,
}


@dataclass(frozen=True)
class ParsedFile:
    """Kept tokens from one complete file, with the character offset of each token."""

    text: str
    tokens: tuple
    starts: tuple


def _line_starts(text):
    starts = [0]
    for index, char in enumerate(text):
        if char == "\n":
            starts.append(index + 1)
    return starts


def _offset(line_starts, text, line, column):
    if line < 1:
        return 0
    if line - 1 >= len(line_starts):
        return len(text)
    return line_starts[line - 1] + column


def _iter_tokens(text):
    reader = io.StringIO(text).readline
    for tok in tokenize.generate_tokens(reader):
        yield tok


def parse_source(text):
    """
    Strict parse for evaluation of a complete file.
    Returns None if tokenization raises, so a broken file is skipped rather than
    partially scored. Positions are ground truth for where a prediction happens.
    The model must later be shown only text[:start], never the token itself.
    """
    if text is None:
        return None
    line_starts = _line_starts(text)
    tokens = []
    starts = []
    try:
        for tok in _iter_tokens(text):
            if tok.type in SKIP_TYPES or tok.string == "":
                continue
            tokens.append(tok.string)
            starts.append(_offset(line_starts, text, tok.start[0], tok.start[1]))
    except (tokenize.TokenError, IndentationError, SyntaxError, UnicodeError):
        return None
    return ParsedFile(text, tuple(tokens), tuple(starts))


def tokenize_prefix(text):
    """
    Best-effort tokens for a live editor prefix.
    Incomplete code often raises TokenError at EOF after the tokens that did
    fit have already been produced. Those tokens are kept.
    """
    if not text:
        return []
    tokens = []
    try:
        for tok in _iter_tokens(text):
            if tok.type in SKIP_TYPES or tok.string == "":
                continue
            tokens.append(tok.string)
    except (tokenize.TokenError, IndentationError, SyntaxError, UnicodeError):
        return tokens
    return tokens


def prefix_window(text, start, max_lines=60):
    """The source before `start`, limited to the last max_lines lines."""
    if start < 0:
        start = 0
    if start > len(text):
        start = len(text)
    if max_lines < 1:
        return ""
    line_count = 1
    index = start
    while index > 0 and line_count <= max_lines:
        index -= 1
        if text[index] == "\n":
            line_count += 1
    if line_count > max_lines:
        index += 1
    return text[index:start]


def load_sorted_python_files(folder):
    folder = Path(folder)
    if not folder.exists():
        return []
    return sorted(path for path in folder.rglob("*.py") if path.is_file())
