"""The defining-sentence emphasis grammar.

An entry's ``short_definition`` is its defining sentence, and it bolds exactly the
forms being defined, in order: the primary form (the term, with any alternates in a
parenthetical) and then each co-definition. Bold anywhere else in the entry is
reserved, so a reader can tell at a glance what a sentence defines.

The sentence is parsed the way KPress parses document prose (CommonMark with raw
HTML and dollar math), so escaped asterisks, code spans, and math never count as
bold. The checker reports what to fix; it never rewrites author prose.
"""

from __future__ import annotations

import functools
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from markdown_it import MarkdownIt
from markdown_it.token import Token
from mdit_py_plugins.dollarmath import dollarmath_plugin

from kpress.definitions.contract import ALTERNATE_KINDS
from kpress.definitions.records import Alternate, DefinitionDiagnostic, DefinitionEntry


def normalize_form(text: str) -> str:
    """NFC-normalize and collapse whitespace, the form bold text is compared in."""

    return " ".join(unicodedata.normalize("NFC", text).split())


def _alternate_label(alternates: Sequence[Alternate]) -> str:
    abbreviations = [normalize_form(alt.text) for alt in alternates if alt.kind == "abbreviation"]
    aliases = [normalize_form(alt.text) for alt in alternates if alt.kind != "abbreviation"]
    label = " or ".join([*abbreviations, *aliases])
    return label if abbreviations else f"or {label}"


def expected_defined_forms(entry: DefinitionEntry) -> tuple[str, ...]:
    """The bold forms an entry's defining sentence must contain, in order.

    The primary form is the term alone when it has no alternates. Otherwise the
    alternates follow in a parenthetical joined by ``or``: abbreviations first, then
    aliases, each in declared order, with ``or`` leading a parenthetical that holds
    only aliases. So ``directed acyclic graph (DAG)``, ``vertex (or node)``, and
    ``term (ABC or other name)``. The primary form starts from ``defined_form`` when an
    entry sets it, else from ``term``. Each co-definition follows the primary form.
    Forms are NFC-normalized with whitespace collapsed.
    """

    primary = normalize_form(entry.defined_form or entry.term)
    if entry.alternates:
        primary = f"{primary} ({_alternate_label(entry.alternates)})"
    return (primary, *(normalize_form(form) for form in entry.co_definitions))


# ---- Inline parsing ----


@functools.cache
def _parser() -> MarkdownIt:
    # Mirrors the inline syntax of KPress document rendering
    # (kpress.format.markdown._markdown_it) without importing the render stack.
    md = MarkdownIt("js-default", {"html": True})
    md.use(dollarmath_plugin, allow_space=False, allow_digits=False)
    return md


def _inline_tokens(text: str) -> list[Token]:
    tokens: list[Token] = []
    for block in _parser().parseInline(text):
        tokens.extend(block.children or ())
    return tokens


# What a bold span may not contain, named for messages. Closing tokens are skipped so
# each construct is named once.
_FORMAT_NAMES = {
    "code_inline": "inline code",
    "math_inline": "math",
    "math_inline_double": "math",
    "link_open": "a link",
    "em_open": "italics",
    "s_open": "strikethrough",
    "strong_open": "nested bold",
    "html_inline": "raw HTML",
    "image": "an image",
    "hardbreak": "a hard line break",
}
# Disallowed tokens whose content still reads as part of the span's text.
_TEXT_BEARING = frozenset({"code_inline", "math_inline", "math_inline_double", "image"})
_RAW_BOLD_TAG = re.compile(r"<(?:b|strong)(?=[\s/>])", re.IGNORECASE)


@dataclass(frozen=True)
class _StrongSpan:
    text: str
    disallowed: tuple[str, ...]


def _strong_spans(tokens: Sequence[Token]) -> list[_StrongSpan]:
    """Each outermost bold span, with its plain text and any non-text content."""

    spans: list[_StrongSpan] = []
    depth = 0
    parts: list[str] = []
    disallowed: list[str] = []
    for token in tokens:
        if token.type == "strong_open":
            if depth and _FORMAT_NAMES["strong_open"] not in disallowed:
                disallowed.append(_FORMAT_NAMES["strong_open"])
            depth += 1
        elif token.type == "strong_close":
            depth = max(depth - 1, 0)
            if not depth:
                spans.append(_StrongSpan(normalize_form("".join(parts)), tuple(disallowed)))
                parts, disallowed = [], []
        elif not depth:
            continue
        elif token.type == "text":
            parts.append(token.content)
        elif token.type == "softbreak":
            parts.append(" ")
        elif not token.type.endswith("_close"):
            name = _FORMAT_NAMES.get(token.type, token.type)
            if name not in disallowed:
                disallowed.append(name)
            if token.type in _TEXT_BEARING:
                parts.append(token.content)
            elif token.type == "hardbreak":
                parts.append(" ")
    return spans


def _raw_bold_tags(tokens: Sequence[Token]) -> list[str]:
    return [
        normalize_form(token.content)
        for token in tokens
        if token.type == "html_inline" and _RAW_BOLD_TAG.match(token.content)
    ]


# ---- Comparison ----


def _bold_list(forms: Sequence[str]) -> str:
    return ", ".join(f"**{form}**" for form in forms) if forms else "no bold text"


def _unmatched(items: Sequence[str], against: Sequence[str]) -> list[str]:
    """Items left over after matching each one, case-insensitively, against ``against``."""

    available = Counter(form.casefold() for form in against)
    leftover: list[str] = []
    for item in items:
        key = item.casefold()
        if available[key]:
            available[key] -= 1
        else:
            leftover.append(item)
    return leftover


def _parenthetical_hint(expected: Sequence[str], actual: Sequence[str]) -> str:
    """Point at a parenthetical left outside the bold, as in ``**vertex** (or node)``."""

    found = {form.casefold() for form in actual}
    for form in expected:
        start = form.rfind(" (")
        if start < 0 or not form.endswith(")"):
            continue
        inner = form[start + 2 : -1]
        pieces = (form[:start], inner, inner.removeprefix("or "))
        if any(piece.casefold() in found for piece in pieces):
            return f" Bold the whole form, parenthetical included: **{form}**."
    return ""


def compare_defined_forms(expected: Sequence[str], actual: Sequence[str]) -> tuple[str, str] | None:
    """Compare bold span texts with the expected forms; return ``(code, message)``."""

    if [form.casefold() for form in expected] == [form.casefold() for form in actual]:
        return None
    wanted = _bold_list(expected)
    found = _bold_list(actual)
    hint = _parenthetical_hint(expected, actual)
    if len(actual) < len(expected):
        missing = f" Missing: {_bold_list(_unmatched(expected, actual))}." if actual else ""
        return (
            "emphasis-missing",
            f"short_definition must bold {wanted}; found {found}.{missing}{hint}",
        )
    if len(actual) > len(expected):
        extra = _bold_list(_unmatched(actual, expected))
        return (
            "emphasis-extra",
            f"short_definition must bold only {wanted}; found {found}. "
            f"Remove the bold from {extra}: bold is reserved for the defined forms.{hint}",
        )
    if not _unmatched(expected, actual):
        return (
            "emphasis-mismatch",
            f"short_definition bolds the defined forms out of order: expected {wanted} "
            f"in that order; found {found}.",
        )
    return (
        "emphasis-mismatch",
        f"short_definition bold text does not match the defined forms: expected exactly "
        f"{wanted}; found {found}.{hint}",
    )


def _forms_are_checkable(entry: DefinitionEntry) -> bool:
    """False when other diagnostics already make the expected forms meaningless."""

    if not entry.term.strip():
        return False
    if entry.defined_form is not None and not entry.defined_form.strip():
        return False
    for alternate in entry.alternates:
        if alternate.kind not in ALTERNATE_KINDS or not alternate.text.strip():
            return False
        if "(" in alternate.text or ")" in alternate.text:
            return False
    return all(form.strip() for form in entry.co_definitions)


def check_entry_emphasis(entry: DefinitionEntry, path: str) -> list[DefinitionDiagnostic]:
    """Emphasis diagnostics for one entry; ``path`` is its field path (``entries[3]``)."""

    diagnostics: list[DefinitionDiagnostic] = []

    def report(code: str, message: str, field: str) -> None:
        diagnostics.append(
            DefinitionDiagnostic(
                code=code,
                message=message,
                entry_id=entry.id or None,
                field=f"{path}.{field}",
                location=entry.location,
            )
        )

    if entry.short_definition.strip():
        tokens = _inline_tokens(entry.short_definition)
        tags = _raw_bold_tags(tokens)
        if tags:
            report(
                "raw-html-emphasis",
                f"short_definition uses raw HTML bold ({', '.join(tags)}); "
                "bold the defined forms with Markdown ** markers instead",
                "short_definition",
            )
        spans = _strong_spans(tokens)
        for span in spans:
            if span.disallowed:
                report(
                    "emphasis-format",
                    f"bold span **{span.text}** in short_definition contains "
                    f"{', '.join(span.disallowed)}; a defined form must be plain text "
                    "inside ** markers",
                    "short_definition",
                )
        if _forms_are_checkable(entry):
            finding = compare_defined_forms(
                expected_defined_forms(entry), [span.text for span in spans]
            )
            if finding is not None:
                report(*finding, "short_definition")

    for field, value in (("notation", entry.notation), ("detail", entry.detail)):
        if value is None or not value.strip():
            continue
        tokens = _inline_tokens(value)
        tags = _raw_bold_tags(tokens)
        if tags:
            report(
                "raw-html-emphasis",
                f"{field} uses raw HTML bold ({', '.join(tags)}); remove it, since bold "
                "is reserved for the defined forms in short_definition",
                field,
            )
        spans = _strong_spans(tokens)
        if spans:
            report(
                "emphasis-extra",
                f"{field} must not use bold; found {_bold_list([span.text for span in spans])}. "
                "Reserve bold for the defining sentence in short_definition.",
                field,
            )
    return diagnostics
