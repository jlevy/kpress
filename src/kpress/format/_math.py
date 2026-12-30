"""Markdown-it math delimiter rules shared by KPress document and grammar parsers.

Supports standard Markdown and LaTeX math syntax while keeping prose safe:

- Inline dollar math: ``$...$`` (currency-safe: no whitespace immediately inside the
  delimiters and no adjacent ASCII digits) and inline display math ``$$...$$``.
- Inline LaTeX parenthesis math: ``\\(...\\)``.
- Block display math: ``$$...$$`` and ``\\[...\\]`` (single-line or multi-line,
  interrupting paragraphs and list items, stripping blockquote/list container
  prefixes, never crossing blank lines, and never matching inline escaped brackets
  such as ``Nagamochi \\[7\\]``).

Fenced ```` ```math ```` blocks are dispatched alongside other fences in
:mod:`kpress.format.markdown`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from markdown_it import MarkdownIt
from markdown_it.common.utils import isWhiteSpace
from markdown_it.ruler import RuleOptionsType
from markdown_it.rules_block import StateBlock
from markdown_it.rules_inline import StateInline
from mdit_py_plugins.utils import is_code_block

_BLOCK_MATH_ALT: tuple[str, ...] = ("paragraph", "reference", "blockquote", "list")
_INLINE_CACHE_KEY = "_kpress_math_inline_cache"
_BLOCK_FAIL_CACHE_KEY = "_kpress_math_block_fail_cache"


def _is_ascii_digit(ch: str) -> bool:
    return "0" <= ch <= "9"


def _is_escaped(src: str, pos: int) -> bool:
    """Return True when *pos* is preceded by an odd number of backslashes."""

    backslashes = 0
    idx = pos - 1
    while idx >= 0 and src[idx] == "\\":
        backslashes += 1
        idx -= 1
    return backslashes % 2 == 1


def _find_unescaped(src: str, needle: str, start: int, end: int | None = None) -> int:
    """Locate the first unescaped *needle* in ``src[start:end]``, or ``-1``."""

    limit = len(src) if end is None else end
    pos = start
    while pos < limit:
        found = src.find(needle, pos, limit)
        if found == -1:
            return -1
        if not _is_escaped(src, found):
            return found
        pos = found + 1
    return -1


def _find_unescaped_cached(state: StateInline, needle: str, start: int, pos_max: int) -> int:
    """Monotonic cached wrapper around :func:`_find_unescaped` keeping inline scans O(N).

    Repeated unclosed delimiters (e.g. ``\\(`` repeated thousands of times) or openings
    whose candidate closer fails validation would otherwise rescan the tail quadratically.
    Keying by ``(needle, pos_max)`` and verifying string identity ensures every character
    is scanned at most once per inline state.
    """

    src = state.src
    cache = cast(
        dict[tuple[str, int], tuple[str, int, int]],
        state.env.setdefault(_INLINE_CACHE_KEY, {}),
    )
    key = (needle, pos_max)
    entry = cache.get(key)
    if entry is not None:
        cached_src, scanned_from, found_pos = entry
        if cached_src is src and start >= scanned_from and (found_pos == -1 or start <= found_pos):
            return found_pos

    found = _find_unescaped(src, needle, start, pos_max)
    cache[key] = (src, start, found)
    return found


def _math_inline_dollar(state: StateInline, silent: bool) -> bool:
    """Parse ``$...$`` inline math and ``$$...$$`` inline display math."""

    src = state.src
    pos = state.pos
    pos_max = state.posMax
    if pos >= pos_max or src[pos] != "$" or _is_escaped(src, pos):
        return False

    is_double = pos + 1 < pos_max and src[pos + 1] == "$"
    if is_double:
        end = _find_unescaped_cached(state, "$$", pos + 2, pos_max)
        if end == -1:
            return False
        content = src[pos + 2 : end]
        if not content.strip():
            return False
        if not silent:
            token = state.push("math_inline_double", "math", 0)
            token.content = content
            token.markup = "$$"
        state.pos = end + 2
        return True

    # Reject the second `$` of an unclosed `$$` opener so `$$x$` stays literal prose.
    if pos > 0 and src[pos - 1] == "$":
        return False
    # Single-dollar inline math: reject leading/trailing whitespace and adjacent ASCII
    # digits so prose currency ranges like "$5 to $10" or "$0.10-$0.20" stay literal text.
    if pos + 1 >= pos_max or isWhiteSpace(ord(src[pos + 1])):
        return False
    if pos > 0 and _is_ascii_digit(src[pos - 1]):
        return False

    end = _find_unescaped_cached(state, "$", pos + 1, pos_max)
    if end == -1:
        return False
    if isWhiteSpace(ord(src[end - 1])):
        return False
    if end + 1 < pos_max and (src[end + 1] == "$" or _is_ascii_digit(src[end + 1])):
        return False

    content = src[pos + 1 : end]
    if not content:
        return False

    if not silent:
        token = state.push("math_inline", "math", 0)
        token.content = content
        token.markup = "$"
    state.pos = end + 1
    return True


def _math_inline_paren(state: StateInline, silent: bool) -> bool:
    """Parse ``\\(...\\)`` inline LaTeX math."""

    src = state.src
    pos = state.pos
    pos_max = state.posMax
    if not src.startswith(r"\(", pos, pos_max) or _is_escaped(src, pos):
        return False

    end = _find_unescaped_cached(state, r"\)", pos + 2, pos_max)
    if end == -1:
        return False

    content = src[pos + 2 : end]
    if not content.strip():
        return False

    if not silent:
        token = state.push("math_inline", "math", 0)
        token.content = content
        token.markup = r"\("
    state.pos = end + 2
    return True


def _make_math_block_rule(
    open_delim: str,
    close_delim: str,
) -> Callable[[StateBlock, int, int, bool], bool]:
    """Build a block rule for ``$$...$$`` or ``\\[...\\]`` display math."""

    open_len = len(open_delim)
    close_len = len(close_delim)

    def _rule(state: StateBlock, start_line: int, end_line: int, silent: bool) -> bool:
        if is_code_block(state, start_line):
            return False

        start_pos = state.bMarks[start_line] + state.tShift[start_line]
        end = state.eMarks[start_line]
        if start_pos + open_len > end or state.src[start_pos : start_pos + open_len] != open_delim:
            return False

        after_open = state.src[start_pos + open_len : end]
        close_rel = _find_unescaped(after_open, close_delim, 0)
        if close_rel != -1:
            # Single-line block must end at the first closing delimiter (plus optional
            # whitespace) so escaped citations like `\[7\] proves...` or `\[7\] and \[8\]`
            # and multi-formula lines like `$$a$$ and $$b$$` stay out of the block rule.
            if after_open[close_rel + close_len :].strip():
                return False
            body = after_open[:close_rel].strip()
            if not body:
                return False
            next_line = start_line
        else:
            # When block math interrupts a list at column 0 (`sCount[start_line] < blkIndent`),
            # measure continuation indentation against the opener's own column rather than
            # the list's `blkIndent`, while indented math inside a list keeps `blkIndent`.
            min_indent = min(state.blkIndent, state.sCount[start_line])
            fail_cache = cast(
                dict[tuple[str, int, int], tuple[str, int, int]],
                state.env.setdefault(_BLOCK_FAIL_CACHE_KEY, {}),
            )
            fail_key = (open_delim, min_indent, end_line)
            cached_fail = fail_cache.get(fail_key)
            if cached_fail is not None:
                cached_src, fail_start, stop_line = cached_fail
                if cached_src is state.src and fail_start <= start_line < stop_line:
                    return False

            next_line = start_line
            found = False
            closing_prefix = ""
            while True:
                next_line += 1
                if next_line >= end_line:
                    break

                line_b = state.bMarks[next_line]
                line_t = state.tShift[next_line]
                line_e = state.eMarks[next_line]
                # Disallow blank lines inside display math so an unclosed delimiter cannot
                # swallow subsequent prose paragraphs.
                if line_b + line_t >= line_e:
                    break
                if state.sCount[next_line] < min_indent:
                    break

                strip_start = line_b + min(line_t, min_indent)
                line_rstripped = state.src[strip_start:line_e].rstrip()
                if line_rstripped.endswith(close_delim) and not _is_escaped(
                    line_rstripped, len(line_rstripped) - close_len
                ):
                    closing_prefix = line_rstripped[:-close_len]
                    found = True
                    break

            if not found:
                fail_cache[fail_key] = (state.src, start_line, next_line)
                return False

            parts: list[str] = [after_open]
            for line_no in range(start_line + 1, next_line):
                strip_start = state.bMarks[line_no] + min(state.tShift[line_no], min_indent)
                parts.append(state.src[strip_start : state.eMarks[line_no]])
            parts.append(closing_prefix)
            body = "\n".join(parts).strip()
            if not body:
                return False

        if silent:
            return True

        token = state.push("math_block", "math", 0)
        token.block = True
        token.content = body
        token.markup = open_delim
        token.map = [start_line, next_line + 1]
        state.line = next_line + 1
        return True

    return _rule


_math_block_dollar = _make_math_block_rule("$$", "$$")
_math_block_bracket = _make_math_block_rule(r"\[", r"\]")


def install_math_rules(md: MarkdownIt, *, block: bool = True) -> None:
    """Register KPress's inline (and optional block) math delimiter rules on *md*."""

    md.inline.ruler.before("escape", "kpress_math_inline_dollar", _math_inline_dollar)
    md.inline.ruler.before("escape", "kpress_math_inline_paren", _math_inline_paren)
    if block:
        alt: RuleOptionsType = {"alt": list(_BLOCK_MATH_ALT)}
        md.block.ruler.before("fence", "kpress_math_block_dollar", _math_block_dollar, alt)
        md.block.ruler.before("fence", "kpress_math_block_bracket", _math_block_bracket, alt)
