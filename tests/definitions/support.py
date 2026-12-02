"""Shared builders for the ``kpress.definitions`` tests."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import Any

from kpress.definitions import (
    DIAGNOSTIC_CODES,
    DefinitionDiagnostic,
    DefinitionEntry,
    DefinitionSet,
    check_definitions,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "definitions"
VALID_FIXTURE = FIXTURES / "graphs.json"
INVALID_FIXTURE = FIXTURES / "graphs-invalid.json"


def codes(diagnostics: Iterable[DefinitionDiagnostic]) -> list[str]:
    """The codes of ``diagnostics``, asserting each one is a declared code."""

    found = [diagnostic.code for diagnostic in diagnostics]
    undeclared = sorted(set(found) - set(DIAGNOSTIC_CODES))
    assert not undeclared, f"undeclared diagnostic codes: {undeclared}"
    return found


def entry_data(**fields: object) -> dict[str, object]:
    """A valid entry in JSON interchange form, with ``fields`` overriding it."""

    data: dict[str, object] = {
        "id": "edge",
        "term": "edge",
        "short_definition": "An **edge** joins two vertices.",
    }
    data.update(fields)
    return data


def document(
    *entries: dict[str, object], groups: list[dict[str, object]] | None = None
) -> dict[str, object]:
    """A version 1 definition document holding ``entries`` (one valid entry if none)."""

    data: dict[str, object] = {"version": 1}
    if groups is not None:
        data["groups"] = groups
    data["entries"] = list(entries) if entries else [entry_data()]
    return data


def make_entry(
    entry_id: str = "edge",
    term: str = "edge",
    short_definition: str = "An **edge** joins two vertices.",
    **fields: Any,
) -> DefinitionEntry:
    """A ``DefinitionEntry`` built directly, bypassing the JSON shape checks."""

    base = DefinitionEntry(id=entry_id, term=term, short_definition=short_definition)
    return replace(base, **fields)


def check_entries(*entries: DefinitionEntry) -> list[DefinitionDiagnostic]:
    return check_definitions(DefinitionSet(version=1, entries=entries))
