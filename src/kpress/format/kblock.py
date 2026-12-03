"""Recognize the paired KPress module language within ordinary Markdown tokens."""

from __future__ import annotations

import re
from collections.abc import Mapping
from html import escape, unescape
from typing import TYPE_CHECKING

from kpress.format.model import Diagnostic
from kpress.format.modules import record_module_diagnostic

if TYPE_CHECKING:
    from markdown_it import MarkdownIt
    from markdown_it.rules_core import StateCore
    from markdown_it.token import Token

_TAG_START = re.compile(r"<k-block(?=[ \t>])")
_TAG_END = re.compile(r"</k-block[ \t]*>")
_ATTR_NAME = re.compile(r"[a-z][a-z0-9-]*")
_ATTRIBUTE = re.compile(r"""[ \t]+([a-z][a-z0-9-]*)[ \t]*=[ \t]*("([^"\n\r]*)"|'([^'\n\r]*)')""")
_MAX_NESTING = 32


def serialize_kblock_attrs(attributes: Mapping[str, str]) -> str:
    """Encode attribute data for a single-line opening tag, including line breaks."""
    parts: list[str] = []
    for name, value in attributes.items():
        if not _ATTR_NAME.fullmatch(name) or "\x00" in value:
            msg = f"Invalid k-block attribute {name!r}."
            raise ValueError(msg)
        encoded = escape(value, quote=True).replace("\r", "&#13;").replace("\n", "&#10;")
        parts.append(f' {name}="{encoded}"')
    return "".join(parts)


def _parse_attrs(tag: str, start: int) -> dict[str, str] | None:
    attrs: dict[str, str] = {}
    while match := _ATTRIBUTE.match(tag, start):
        name = match[1]
        if name in attrs:
            return None
        attrs[name] = unescape(match[3] if match[3] is not None else match[4])
        start = match.end()
    if tag[start:].lstrip(" \t") != ">":
        return None
    return attrs


def _pair_tags(
    state: StateCore,
    tokens: list[Token],
    *,
    raw_type: str,
    token_prefix: str,
    line_map: list[int] | None = None,
) -> None:
    # Every Markdown container gets its own delimiter stack. Equal depth alone would
    # let separate list items or blockquotes share delimiters. Non-HTML tokens keep
    # their usual parse, so a delimiter inside a code block or an HTML comment is inert.
    scopes: list[list[tuple[int, Token, dict[str, str] | None]]] = [[]]
    for index, token in enumerate(tokens):
        if token.nesting == 1:
            scopes.append([])
        elif token.nesting == -1 and len(scopes) > 1:
            scopes.pop()
        if token.type != raw_type:
            continue

        source = token.content.strip(" \t\r\n")
        if match := _TAG_START.match(source):
            # An invalid opening tag still consumes its matching delimiter. It must
            # not accidentally close an enclosing valid device.
            attrs = _parse_attrs(source, match.end())
            depth = sum(len(scope) for scope in scopes)
            if depth >= _MAX_NESTING:
                if depth == _MAX_NESTING and attrs is not None:
                    location = token.map or line_map
                    record_module_diagnostic(
                        state.env,
                        Diagnostic(
                            type="kblock_nesting_limit",
                            message=f"KPress blocks support {_MAX_NESTING} nested levels.",
                            location=f"line {location[0] + 1}" if location else None,
                        ),
                    )
                attrs = None
            scopes[-1].append((index, token, attrs))
        elif _TAG_END.fullmatch(source) and scopes[-1]:
            opening_index, opening, attrs = scopes[-1].pop()
            if attrs is None:
                continue
            opening.type, token.type = f"{token_prefix}_open", f"{token_prefix}_close"
            opening.tag = token.tag = "k-block"
            opening.nesting, token.nesting = 1, -1
            opening.attrs.update(attrs)
            opening.meta["kblock_id"] = token.meta["kblock_id"] = opening_index
            if opening.map is not None and token.map is not None:
                opening.map = [opening.map[0], token.map[1]]


def _blocks(state: StateCore) -> None:
    _pair_tags(state, state.tokens, raw_type="html_block", token_prefix="kblock")


def _inlines(state: StateCore) -> None:
    for token in state.tokens:
        if token.type == "inline" and token.children:
            _pair_tags(
                state,
                token.children,
                raw_type="html_inline",
                token_prefix="kblock_inline",
                line_map=token.map,
            )


def _render_raw(
    _renderer: object, tokens: list[Token], index: int, _options: object, _env: object
) -> str:
    # An unclaimed pair has the same fallback as it had before module normalization.
    return tokens[index].content


def configure_kblocks(md: MarkdownIt) -> None:
    """Install the common grammar before any module claims its kinds."""
    if "kpress_kblock_blocks" in md.core.ruler.get_all_rules():
        return
    md.core.ruler.after("block", "kpress_kblock_blocks", _blocks)
    md.core.ruler.after("inline", "kpress_kblock_inline", _inlines)
    for prefix in ("kblock", "kblock_inline"):
        md.add_render_rule(f"{prefix}_open", _render_raw)
        md.add_render_rule(f"{prefix}_close", _render_raw)
