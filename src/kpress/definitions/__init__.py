"""KPress definitions: glossary records and a deterministic checker (alpha, opt-in).

This module normalizes definition data into frozen records, loads the version 1
JSON interchange, and checks it: ids and references, link safety, and the
defining-sentence emphasis grammar. It needs only the core KPress dependencies (no
Node, browser, network, publisher, PDF, or optimizer), and ``import kpress`` does
not load it.

The whole surface is alpha: it may change in a minor KPress release and is not
part of the stable surface pinned in ``kpress.contract``. See
``kpress.definitions.contract`` for the pinned alpha names and diagnostic codes.
"""

from __future__ import annotations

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
    "KPressDefinitionsError",
    "SourceRef",
    "check_definitions",
    "check_definitions_file",
    "expected_defined_forms",
    "load_definitions",
    "parse_definitions",
]
