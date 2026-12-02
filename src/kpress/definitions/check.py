"""Deterministic semantic and emphasis checks for a ``DefinitionSet``."""

from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from kpress.definitions.contract import ALTERNATE_KINDS, ID_PATTERN, SCHEMA_VERSION
from kpress.definitions.grammar import check_entry_emphasis
from kpress.definitions.records import (
    DefinitionDiagnostic,
    DefinitionEntry,
    DefinitionSet,
    KPressDefinitionsError,
    load_definitions,
    sort_diagnostics,
)

_ID = re.compile(ID_PATTERN)
_HTTP_SCHEMES = frozenset({"http", "https"})
# Control, format (zero-width and bidi marks), surrogate, and separator characters.
_UNSAFE_URL_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp", "Zs"})


def _url_problem(value: str, *, allow_relative: bool) -> str | None:
    """Why ``value`` is not an acceptable link target, or ``None`` when it is.

    Only http(s) URLs with a host pass, plus, when ``allow_relative`` is set, a
    fragment (``#x``) or a relative reference without a scheme. Every other scheme
    (``javascript:``, ``data:``, ``file:``, ``vbscript:``, ``mailto:``, ...) fails.
    """

    if not value:
        return "is empty"
    if any(ch.isspace() or unicodedata.category(ch) in _UNSAFE_URL_CATEGORIES for ch in value):
        return "contains whitespace or control characters"
    if "\\" in value:
        return "contains a backslash"
    try:
        parts = urlsplit(value)
        _ = parts.port  # Raises ValueError for a malformed port.
    except ValueError as exc:
        return f"is malformed ({exc})"
    if parts.scheme:
        if parts.scheme not in _HTTP_SCHEMES:
            return f"uses the unsupported scheme '{parts.scheme}:'; use http or https"
        if not parts.hostname:
            return "has no host"
        return None
    if not allow_relative:
        return "must be an absolute http or https URL"
    if value.startswith("//"):
        return "is protocol-relative; write an explicit https:// URL or a relative path"
    if value == "#":
        return "is an empty fragment"
    if ":" in re.split(r"[/?#]", value, maxsplit=1)[0]:
        return "has a colon before the first '/', '?', or '#', which reads as a URL scheme"
    return None


class _Checker:
    def __init__(self) -> None:
        self.diagnostics: list[DefinitionDiagnostic] = []

    def report(
        self,
        code: str,
        message: str,
        field: str,
        entry: DefinitionEntry | None = None,
    ) -> None:
        self.diagnostics.append(
            DefinitionDiagnostic(
                code=code,
                message=message,
                entry_id=(entry.id or None) if entry else None,
                field=field,
                location=entry.location if entry else None,
            )
        )

    def check_id(self, value: str, field: str, what: str, entry: DefinitionEntry | None) -> bool:
        if _ID.fullmatch(value):
            return True
        self.report(
            "invalid-id",
            f"{what} {value!r} is not a valid id; use lowercase letters and digits "
            "joined by single hyphens, like 'directed-acyclic-graph'",
            field,
            entry,
        )
        return False

    def check_text(
        self, value: str | None, field: str, what: str, entry: DefinitionEntry | None
    ) -> None:
        if value is not None and not value.strip():
            self.report("empty-text", f"{what} is blank", field, entry)

    def check_url(
        self, value: str | None, field: str, entry: DefinitionEntry, *, allow_relative: bool
    ) -> None:
        if value is None:
            return
        problem = _url_problem(value, allow_relative=allow_relative)
        if problem is not None:
            self.report("invalid-url", f"{field.rsplit('.', 1)[-1]} {problem}", field, entry)

    def check_groups(self, definitions: DefinitionSet) -> set[str]:
        seen: dict[str, int] = {}
        for index, group in enumerate(definitions.groups):
            path = f"groups[{index}]"
            self.check_id(group.id, f"{path}.id", "group id", None)
            self.check_text(group.title, f"{path}.title", "group title", None)
            if group.id in seen:
                self.report(
                    "duplicate-group",
                    f"group id {group.id!r} is already used by groups[{seen[group.id]}]",
                    f"{path}.id",
                )
            else:
                seen[group.id] = index
        return set(seen)

    def check_entry(
        self,
        entry: DefinitionEntry,
        path: str,
        first_index: dict[str, int],
        index: int,
        group_ids: set[str],
    ) -> None:
        if self.check_id(entry.id, f"{path}.id", "entry id", entry):
            first = first_index[entry.id]
            if first != index:
                self.report(
                    "duplicate-id",
                    f"entry id {entry.id!r} is already used by entries[{first}]",
                    f"{path}.id",
                    entry,
                )
        self.check_text(entry.term, f"{path}.term", "term", entry)
        self.check_text(
            entry.short_definition, f"{path}.short_definition", "short_definition", entry
        )
        self.check_text(entry.notation, f"{path}.notation", "notation", entry)
        self.check_text(entry.detail, f"{path}.detail", "detail", entry)

        for alt_index, alternate in enumerate(entry.alternates):
            alt_path = f"{path}.alternates[{alt_index}]"
            if alternate.kind not in ALTERNATE_KINDS:
                self.report(
                    "invalid-alternate",
                    f"unknown alternate kind {alternate.kind!r}; use 'abbreviation' or 'alias'",
                    f"{alt_path}.kind",
                    entry,
                )
            self.check_text(alternate.text, f"{alt_path}.text", "alternate text", entry)
            if "(" in alternate.text or ")" in alternate.text:
                self.report(
                    "invalid-alternate",
                    f"alternate text {alternate.text!r} contains parentheses; the defining "
                    "sentence already wraps alternates in a parenthetical",
                    f"{alt_path}.text",
                    entry,
                )

        if entry.teaching_label is not None:
            self.check_text(entry.teaching_label, f"{path}.teaching_label", "teaching label", entry)
        if entry.defined_form is not None:
            self.check_text(entry.defined_form, f"{path}.defined_form", "defined form", entry)

        for co_index, form in enumerate(entry.co_definitions):
            self.check_text(form, f"{path}.co_definitions[{co_index}]", "co_definition", entry)

        for source_index, source in enumerate(entry.sources):
            source_path = f"{path}.sources[{source_index}]"
            self.check_text(source.label, f"{source_path}.label", "source label", entry)
            self.check_text(source.locator, f"{source_path}.locator", "source locator", entry)
            self.check_url(source.url, f"{source_path}.url", entry, allow_relative=False)

        for related_index, related in enumerate(entry.related):
            field = f"{path}.related[{related_index}]"
            if not self.check_id(related, field, "related id", entry):
                continue
            if related == entry.id:
                self.report(
                    "self-related", f"entry {entry.id!r} lists itself as related", field, entry
                )
            elif related not in first_index:
                self.report(
                    "unknown-related", f"related id {related!r} matches no entry", field, entry
                )

        self.check_url(entry.teaching_href, f"{path}.teaching_href", entry, allow_relative=True)

        if entry.group is not None and entry.group not in group_ids:
            self.report(
                "unknown-group",
                f"group {entry.group!r} matches no group in groups",
                f"{path}.group",
                entry,
            )

        self.diagnostics.extend(check_entry_emphasis(entry, path))


def check_definitions(definitions: DefinitionSet) -> list[DefinitionDiagnostic]:
    """Run every semantic and emphasis check over a definition set.

    Returns diagnostics in a deterministic order: document-level findings first, then
    groups and entries by index, then field path, then code. An empty list means the
    set passed. The definitions are never modified.
    """

    checker = _Checker()
    if definitions.version != SCHEMA_VERSION:
        checker.report(
            "unsupported-version",
            f"unsupported definitions version {definitions.version}; "
            f"this KPress reads version {SCHEMA_VERSION}",
            "version",
        )
        return checker.diagnostics

    group_ids = checker.check_groups(definitions)
    first_index: dict[str, int] = {}
    for index, entry in enumerate(definitions.entries):
        first_index.setdefault(entry.id, index)
    for index, entry in enumerate(definitions.entries):
        checker.check_entry(entry, f"entries[{index}]", first_index, index, group_ids)
    return sort_diagnostics(checker.diagnostics)


def check_definitions_file(path: str | os.PathLike[str]) -> list[DefinitionDiagnostic]:
    """Load a JSON definition file and check it.

    Load failures (invalid JSON, duplicate keys, shape problems) come back as
    diagnostics instead of raising. ``OSError`` from reading the file propagates.
    """

    try:
        definitions = load_definitions(Path(path))
    except KPressDefinitionsError as exc:
        return list(exc.diagnostics)
    return check_definitions(definitions)
