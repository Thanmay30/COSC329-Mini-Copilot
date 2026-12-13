# Recover a syntactic slot from an incomplete Python prefix.
# The standard-library ast module is the only parser. Recovery never sees
# tokens past the cursor, and it never builds an AST of the whole file.

import ast
import keyword
import warnings
from dataclasses import dataclass

from src.examples import prefix_window, tokenize_prefix

MAX_LINES = 60

# Compound statements that can still own an indented cursor after their last
# child has ended. The cursor in `def f():\n    return 1\n    ` sits past the
# Return node but still in the function.
_COMPOUND = tuple(
    cls
    for name in (
        "FunctionDef",
        "AsyncFunctionDef",
        "ClassDef",
        "For",
        "AsyncFor",
        "While",
        "If",
        "With",
        "AsyncWith",
        "Try",
        "TryStar",
        "ExceptHandler",
        "Match",
        "match_case",
    )
    if (cls := getattr(ast, name, None)) is not None
)

_OPEN_TO_CLOSE = {"(": ")", "[": "]", "{": "}"}
_CLOSE_TO_OPEN = {")": "(", "]": "[", "}": "{"}


@dataclass(frozen=True)
class PrefixState:
    """Scanner features plus the recovered AST slot. All of them come from the prefix."""

    slot: str
    keyword: str
    bracket: str
    after_dot: bool
    previous: str

    def keys(self):
        """Backoff order from the architecture: full, drop previous, previous, unigram."""
        return (
            (self.slot, self.keyword, self.bracket, self.after_dot, self.previous),
            (self.slot, self.keyword, self.bracket, self.after_dot),
            (self.previous,),
            (),
        )


def analyze_prefix(source, max_lines=MAX_LINES):
    """Features of the last `max_lines` lines. `source` must end at the cursor."""
    window = prefix_window(source or "", len(source or ""), max_lines=max_lines)
    return _analyze_window(window)


def _analyze_window(window):
    tokens = tokenize_prefix(window)
    slot = _slot_for_window(window, tokens)
    previous = tokens[-1] if tokens else ""
    last_keyword = ""
    for token in tokens:
        if keyword.iskeyword(token):
            last_keyword = token
    after_dot = bool(previous == "." and window and not window[-1].isspace())
    return PrefixState(
        slot=slot,
        keyword=last_keyword,
        bracket=_innermost_bracket(tokens),
        after_dot=after_dot,
        previous=previous,
    )


def _innermost_bracket(tokens):
    stack = []
    for token in tokens:
        if token in _OPEN_TO_CLOSE:
            stack.append(token)
        elif token in _CLOSE_TO_OPEN and stack and stack[-1] == _CLOSE_TO_OPEN[token]:
            stack.pop()
    if not stack:
        return "none"
    return stack[-1]


def _drop_trailing_partial_name(source):
    """`foo(ba` becomes `foo(`. A finished token followed by whitespace stays."""
    if not source or source[-1].isspace():
        return source
    index = len(source)
    while index > 0 and (source[index - 1].isalnum() or source[index - 1] == "_"):
        index -= 1
    partial = source[index:]
    if partial and (partial[0].isalpha() or partial[0] == "_"):
        # a completed keyword is already a full token, not a name still being typed
        if keyword.iskeyword(partial):
            return source
        return source[:index]
    return source


def _trimmed_tokens(window, tokens):
    trimmed = _drop_trailing_partial_name(window)
    if trimmed == window:
        return trimmed, tokens
    if tokens and window.endswith(tokens[-1]) and trimmed == window[: -len(tokens[-1])]:
        return trimmed, tokens[:-1]
    return trimmed, tokenize_prefix(trimmed)


def _closing_suffix(tokens):
    stack = []
    for token in tokens:
        if token in _OPEN_TO_CLOSE:
            stack.append(token)
        elif token in _CLOSE_TO_OPEN and stack and stack[-1] == _CLOSE_TO_OPEN[token]:
            stack.pop()
    return "".join(_OPEN_TO_CLOSE[item] for item in reversed(stack))


def _indent_of_colon_line(source):
    index = len(source)
    while index > 0 and source[index - 1].isspace():
        index -= 1
    line_start = source.rfind("\n", 0, index) + 1
    width = 0
    while line_start + width < index and source[line_start + width] in " \t":
        width += 1
    return source[line_start : line_start + width]


def _pass_suffix(source):
    """A bare `\\npass` is an IndentationError under `def` / `if` / `for`. Indent one level."""
    header = _indent_of_colon_line(source)
    extra = "\t" if header and set(header) <= {"\t"} else "    "
    return "\n" + header + extra + "pass"


def _prepare(source, tokens=None):
    """Apply the recovery edits. The cursor is the end of the real code, before closers and `pass`."""
    # No bracket and no colon means recovery cannot insert closers or `pass`.
    # Skipping the tokenizer here does not change the recovered text.
    if tokens is None and "(" not in source and "[" not in source and "{" not in source and ":" not in source:
        trimmed = _drop_trailing_partial_name(source)
        return trimmed, len(trimmed)
    if tokens is None:
        tokens = tokenize_prefix(source)
    trimmed, trimmed_tokens = _trimmed_tokens(source, tokens)
    closers = _closing_suffix(trimmed_tokens)
    closed = trimmed + closers
    # Closers sit at the end, so a trailing colon only survives when none were added.
    if not closers and trimmed_tokens and trimmed_tokens[-1] == ":":
        recovered = closed + _pass_suffix(closed)
    else:
        recovered = closed
    return recovered, len(trimmed)


def _try_parse(source):
    try:
        # Corpus strings contain regexes like `\s`. Those warnings are not our syntax errors.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            return ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


def _window_lines(window):
    if window == "":
        return []
    parts = window.split("\n")
    lines = []
    for index, part in enumerate(parts):
        if index < len(parts) - 1:
            lines.append(part + "\n")
        elif part:
            lines.append(part)
    return lines


def _suffix_might_parse(suffix):
    """
    A module cannot start with indented code. Blank lines and comments can.
    Dropping a trailing name can leave only whitespace, and that empty module parses.
    """
    trimmed = _drop_trailing_partial_name(suffix)
    if trimmed.strip() == "":
        return True
    for line in trimmed.split("\n"):
        if line.strip() == "":
            continue
        stripped = line.lstrip(" \t")
        if stripped.startswith("#"):
            continue
        if line[:1] in " \t":
            return False
        return True
    return True


def _slot_for_window(window, tokens):
    recovered, cursor = _prepare(window, tokens)
    tree = _try_parse(recovered)
    if tree is not None:
        return _slot_from_tree(tree, recovered, cursor)
    lines = _window_lines(window)
    for drop in range(1, len(lines)):
        suffix = "".join(lines[drop:])
        if not _suffix_might_parse(suffix):
            continue
        recovered, cursor = _prepare(suffix)
        tree = _try_parse(recovered)
        if tree is not None:
            return _slot_from_tree(tree, recovered, cursor)
    return "unparsed"


def _line_col(source, cursor):
    line = source.count("\n", 0, cursor) + 1
    last_nl = source.rfind("\n", 0, cursor)
    return line, cursor - (last_nl + 1)


def _span(node):
    if getattr(node, "lineno", None) is None or getattr(node, "end_lineno", None) is None:
        return None
    if node.col_offset is None or node.end_col_offset is None:
        return None
    return (node.lineno, node.col_offset), (node.end_lineno, node.end_col_offset)


def _slot_from_tree(tree, source, cursor):
    """
    Type name of the recovered node that contains the cursor.
    Synthetic closers and the inserted `pass` begin at `cursor`, so they do not
    become the slot. Between statements, an indented cursor still belongs to the
    open compound statement; a column-0 cursor belongs to the module.
    """
    pos = _line_col(source, cursor)
    best = None
    best_key = None

    def walk(node, depth):
        nonlocal best, best_key
        span = _span(node)
        if span is not None and span[0] <= pos < span[1]:
            key = (depth, span[0])
            if best_key is None or key >= best_key:
                best = node
                best_key = key
        for child in ast.iter_child_nodes(node):
            walk(child, depth + 1)

    walk(tree, 0)
    if best is not None:
        return type(best).__name__
    owner = _open_compound(tree, source, pos)
    if owner is not None:
        return type(owner).__name__
    return type(tree).__name__


def _cursor_indent(lines, line, col):
    if line - 1 >= len(lines):
        return col
    current = lines[line - 1][:col]
    if current.strip() == "":
        return len(current)
    raw = lines[line - 1]
    return len(raw) - len(raw.lstrip(" \t"))


def _still_open(node, lines, line, col, header_indent):
    last = min(line, len(lines))
    for lineno in range(node.end_lineno + 1, last + 1):
        text = lines[lineno - 1]
        if lineno == line:
            text = text[:col]
        stripped = text.lstrip(" \t")
        if stripped == "" or stripped.startswith("#"):
            continue
        indent = len(text) - len(stripped)
        if indent <= header_indent:
            return False
    return True


def _open_compound(tree, source, pos):
    line, col = pos
    lines = source.split("\n")
    cursor_indent = _cursor_indent(lines, line, col)
    best = None
    best_key = None
    for node in ast.walk(tree):
        if not isinstance(node, _COMPOUND) or getattr(node, "lineno", None) is None:
            continue
        if (node.lineno, node.col_offset) > pos:
            continue
        header_indent = node.col_offset
        if cursor_indent <= header_indent:
            continue
        if not _still_open(node, lines, line, col, header_indent):
            continue
        key = (header_indent, node.lineno, node.col_offset)
        if best_key is None or key >= best_key:
            best = node
            best_key = key
    return best


def continuation_status(prefix, prediction):
    """
    Status of one proposed token. This does not choose or replace the token.

    no_prediction: nothing was proposed.
    not_a_lexical_token: the tokenizer does not see it as the next token.
    recovery_parse_failed: it is the next token, and the same recovery used for
    the AST slot still cannot parse the prefix plus that token.
    recovery_parse_succeeded: that recovery produced a tree. The program can
    still be the wrong program. Success is not correctness. A trailing space is
    added before recovery so the proposed token cannot be mistaken for a
    partial identifier and silently removed by `_prepare`.
    """
    if not prediction:
        return "no_prediction"
    base = tokenize_prefix(prefix or "")
    combined = tokenize_prefix((prefix or "") + prediction)
    lexical = (
        combined[: len(base)] == base
        and len(combined) >= len(base) + 1
        and combined[len(base)] == prediction
    )
    if not lexical:
        return "not_a_lexical_token"
    source = (prefix or "") + prediction
    # `_prepare` intentionally strips a trailing identifier while recovering
    # an unfinished editor prefix. Here that identifier is the proposed token,
    # so preserve it by making the token boundary explicit before parsing.
    source_for_check = source if source.endswith((" ", "\t", "\n", "\r")) else source + " "
    window = prefix_window(source_for_check, len(source_for_check), max_lines=MAX_LINES)
    slot = _slot_for_window(window, tokenize_prefix(window))
    if slot == "unparsed":
        return "recovery_parse_failed"
    return "recovery_parse_succeeded"
