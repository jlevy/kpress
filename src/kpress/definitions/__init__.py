"""KPress definitions: glossary records and a deterministic checker (alpha, opt-in).

This package normalizes definition data into frozen records, loads the version 1
JSON interchange, and checks it: ids and references, link safety, and the
defining-sentence emphasis grammar. It needs only the core KPress dependencies (no
Node, browser, network, publisher, PDF, or optimizer), and ``import kpress`` does
not load it.

The whole surface is alpha: it may change in a minor KPress release and is not
part of the stable surface pinned in ``kpress.contract``. See
``kpress.definitions.contract`` for the pinned alpha names and diagnostic codes.

``DefinitionsModule`` renders glossary entries, term links, and previews when passed to
``RenderOptions(modules=...)``. It is imported on first use, so the checker alone never
loads the renderer. See ``src/kpress/definitions/design-definitions-module.md``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from kpress.definitions.check import check_definitions, check_definitions_file
from kpress.definitions.contract import (
    DIAGNOSTIC_CODES,
    MODULE_ID,
    SCHEMA_VERSION,
    STABILITY,
)
from kpress.definitions.grammar import expected_defined_forms
from kpress.definitions.records import (
    Alternate,
    DefinitionDiagnostic,
    DefinitionEntry,
    DefinitionGroup,
    DefinitionSet,
    KPressDefinitionsError,
    SourceRef,
    load_definitions,
    parse_definitions,
)

if TYPE_CHECKING:
    from kpress.definitions.render import DefinitionsModule


def __getattr__(name: str) -> object:
    if name == "DefinitionsModule":
        from kpress.definitions.render import DefinitionsModule

        return DefinitionsModule
    msg = f"module {__name__!r} has no attribute {name!r}"
    raise AttributeError(msg)


__all__ = [
    "DIAGNOSTIC_CODES",
    "MODULE_ID",
    "SCHEMA_VERSION",
    "STABILITY",
    "Alternate",
    "DefinitionDiagnostic",
    "DefinitionEntry",
    "DefinitionGroup",
    "DefinitionSet",
    "DefinitionsModule",
    "KPressDefinitionsError",
    "SourceRef",
    "check_definitions",
    "check_definitions_file",
    "expected_defined_forms",
    "load_definitions",
    "parse_definitions",
]
