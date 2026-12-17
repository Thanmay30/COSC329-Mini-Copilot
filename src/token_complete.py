"""Turn next-character predictions into one Python token.

The true length of the token is not an input. Generation stops at whitespace outside a string, at a tokenizer boundary, or at 80 characters.
"""

import io
import tokenize

MAX_TOKEN_CHARS = 80
DEFAULT_MAX_CONTEXT = 9

_SKIP = {
    tokenize.ENCODING,
    tokenize.ENDMARKER,
    tokenize.NEWLINE,
    tokenize.NL,
    tokenize.COMMENT,
    tokenize.INDENT,
    tokenize.DEDENT,
}


def _kept_tokens(source):
    tokens = []
    error = None
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type in _SKIP or tok.string == "":
                continue
            tokens.append(tok)
    except tokenize.TokenError as exc:
        error = exc
    return tokens, error


def _covers_exactly_one_token(source):
    tokens, _error = _kept_tokens(source)
    return len(tokens) == 1 and tokens[0].string == source


def is_number_prefix(source):
    """true when source is a number or a proper prefix of one, such as '1e+' or '0x'."""
    if not source or not source[0].isdigit():
        return False
    if _covers_exactly_one_token(source) and _kept_tokens(source)[0][0].type == tokenize.NUMBER:
        return True
    return _is_exact_number(source + "0") or _is_exact_number(source + "1")


def _is_exact_number(source):
    tokens, _error = _kept_tokens(source)
    return (
        len(tokens) == 1
        and tokens[0].type == tokenize.NUMBER
        and tokens[0].string == source
    )


def _plain_string_shape(source):
    if not source or source[0] in "fF":
        return False
    rest = source
    if len(source) >= 2 and source[:2].lower() in {"br", "rb"}:
        rest = source[2:]
    elif source[0] in "rRuUbB":
        rest = source[1:]
    return bool(rest) and rest[0] in "\"'"


def is_unclosed_plain_string(source):
    """a regular string that has not closed yet. f-strings are excluded on purpose."""
    if not _plain_string_shape(source):
        return False
    _tokens, error = _kept_tokens(source)
    if error is None:
        return False
    message = str(error).lower()
    if "f-string" in message:
        return False
    return "string" in message


def _could_extend(candidate):
    """true when some next character would collapse candidate into one token."""
    if candidate == "..":
        return True
    for extra in "\"'=<>.+-*/&|@":
        longer = candidate + extra
        if longer == "...":
            return True
        if _covers_exactly_one_token(longer):
            return True
        if is_unclosed_plain_string(longer):
            return True
        if longer[0].isdigit() and is_number_prefix(longer):
            return True
    return False


def _should_append(built, char):
    candidate = built + char
    if _covers_exactly_one_token(candidate):
        return True
    if is_number_prefix(candidate):
        return True
    if candidate == "..":
        return True
    if is_unclosed_plain_string(candidate):
        return True
    tokens, _error = _kept_tokens(candidate)
    if tokens and candidate.startswith(tokens[0].string) and tokens[0].string != candidate:
        return _could_extend(candidate)
    return False


def _finalize(built):
    """if generation stepped one character past a real token, keep the first token."""
    if not built or built == "..":
        return built
    if is_number_prefix(built) and not _covers_exactly_one_token(built):
        return built
    tokens, _error = _kept_tokens(built)
    if tokens and built.startswith(tokens[0].string) and tokens[0].string != built:
        return tokens[0].string
    return built


def complete_token(next_char, prefix, max_context=DEFAULT_MAX_CONTEXT, max_chars=MAX_TOKEN_CHARS):
    """
    spell one token from a next-character callback.

    next_char(context_tail) -> one character, or "" / none to stop.
    only the last max_context characters are passed to the callback, which is
    enough for a letter n-gram of order max_context + 1.

    the true token length is never an input. generation stops at whitespace
    outside a string, at a tokenizer boundary, or at max_chars.
    """
    if max_context < 0:
        raise ValueError("max_context must be >= 0")
    if max_chars < 1:
        raise ValueError("max_chars must be >= 1")

    ctx = prefix[-max_context:] if max_context else ""
    built = ""

    def push(char):
        nonlocal ctx, built
        built += char
        if max_context:
            ctx = (ctx + char)[-max_context:]
        else:
            ctx = ""

    for _ in range(max_chars):
        char = next_char(ctx)
        if not char or not isinstance(char, str):
            break
        if len(char) != 1:
            char = char[0]
        if built == "":
            if char.isspace():
                break
            push(char)
            continue
        if char.isspace() and not is_unclosed_plain_string(built + char):
            break
        if not _should_append(built, char):
            break
        push(char)

    return _finalize(built)
