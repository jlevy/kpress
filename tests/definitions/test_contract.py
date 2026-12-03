"""The alpha contract and import boundary of ``kpress.definitions``."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable
from typing import get_args

import pytest

import kpress.definitions as definitions_module
import kpress.definitions.contract as definitions_contract
from kpress.definitions import (
    DefinitionDiagnostic,
    DefinitionGroup,
    DefinitionSet,
    KPressDefinitionsError,
    check_definitions,
    load_definitions,
)
from kpress.definitions.contract import (
    ALTERNATE_KINDS,
    DIAGNOSTIC_CODES,
    EMPHASIS_DIAGNOSTIC_CODES,
    LOAD_DIAGNOSTIC_CODES,
    MODULE_ID,
    PUBLIC_API,
    SCHEMA_VERSION,
    SEMANTIC_DIAGNOSTIC_CODES,
    STABILITY,
)
from kpress.definitions.records import AlternateKind

from .support import check_entries, codes, make_entry


def test_package_exports_exactly_the_alpha_api() -> None:
    assert tuple(definitions_module.__all__) == PUBLIC_API
    for name in PUBLIC_API:
        assert hasattr(definitions_module, name), name


def test_alpha_identity_constants() -> None:
    assert (MODULE_ID, STABILITY, SCHEMA_VERSION) == ("definitions", "alpha", 1)
    assert definitions_module.DIAGNOSTIC_CODES == DIAGNOSTIC_CODES
    contract_doc = (definitions_contract.__doc__ or "").lower()
    assert "alpha" in contract_doc
    assert "minor" in contract_doc
    assert "kpress.contract" in contract_doc


def test_diagnostic_codes_are_unique_kebab_case() -> None:
    assert len(set(DIAGNOSTIC_CODES)) == len(DIAGNOSTIC_CODES)
    by_stage = (*LOAD_DIAGNOSTIC_CODES, *SEMANTIC_DIAGNOSTIC_CODES, *EMPHASIS_DIAGNOSTIC_CODES)
    assert by_stage == DIAGNOSTIC_CODES
    for code in DIAGNOSTIC_CODES:
        assert re.fullmatch(r"[a-z]+(?:-[a-z]+)*", code), code


def _load(text: str) -> list[DefinitionDiagnostic]:
    try:
        load_definitions(text)
    except KPressDefinitionsError as exc:
        return list(exc.diagnostics)
    return []


_ENTRY = '{"id": "edge", "term": "edge", "short_definition": "An **edge**."'

# One minimal trigger per declared code. The table must cover DIAGNOSTIC_CODES exactly,
# so adding a code without exercising it (or emitting an undeclared one) fails here.
CODE_EXAMPLES: dict[str, Callable[[], list[DefinitionDiagnostic]]] = {
    "invalid-json": lambda: _load("{"),
    "duplicate-key": lambda: _load('{"version": 1, "version": 1, "entries": []}'),
    "unsupported-version": lambda: _load('{"version": 9, "entries": []}'),
    "invalid-shape": lambda: _load('{"version": 1, "entries": {}}'),
    "missing-field": lambda: _load('{"version": 1}'),
    "unknown-field": lambda: _load('{"version": 1, "entries": [], "terms": []}'),
    "invalid-id": lambda: check_entries(make_entry(entry_id="Edge")),
    "duplicate-id": lambda: check_entries(make_entry(), make_entry()),
    "duplicate-group": lambda: check_definitions(
        DefinitionSet(
            version=1,
            entries=(make_entry(),),
            groups=(DefinitionGroup("graphs", "Graphs"), DefinitionGroup("graphs", "Graphs")),
        )
    ),
    "unknown-group": lambda: check_entries(make_entry(group="graphs")),
    "unknown-related": lambda: check_entries(make_entry(related=("vertex",))),
    "self-related": lambda: check_entries(make_entry(related=("edge",))),
    "empty-text": lambda: check_entries(make_entry(term="")),
    "invalid-alternate": lambda: _load(
        '{"version": 1, "entries": [' + _ENTRY + ', "alternates": [{"kind": "x", "text": "E"}]}]}'
    ),
    "invalid-url": lambda: check_entries(make_entry(teaching_href="data:text/html,x")),
    "emphasis-format": lambda: check_entries(make_entry(short_definition="An **`edge`**.")),
    "emphasis-missing": lambda: check_entries(make_entry(short_definition="An edge.")),
    "emphasis-extra": lambda: check_entries(make_entry(short_definition="An **edge** **x**.")),
    "emphasis-mismatch": lambda: check_entries(make_entry(short_definition="An **edgy**.")),
    "raw-html-emphasis": lambda: check_entries(
        make_entry(short_definition="An **edge**.", detail="A <strong>caution</strong>.")
    ),
}


def test_every_declared_code_has_an_example() -> None:
    assert set(CODE_EXAMPLES) == set(DIAGNOSTIC_CODES)


@pytest.mark.parametrize("code", DIAGNOSTIC_CODES)
def test_each_declared_code_is_emitted(code: str) -> None:
    assert code in codes(CODE_EXAMPLES[code]())


def test_alternate_kinds_match_the_record_type() -> None:
    assert set(get_args(AlternateKind)) == set(ALTERNATE_KINDS)


def _imported_modules(statement: str, names: tuple[str, ...]) -> dict[str, bool]:
    code = f"""
import json
import sys

{statement}
print(json.dumps({{name: name in sys.modules for name in {names!r}}}, sort_keys=True))
"""
    completed = subprocess.run(
        [sys.executable, "-c", code], check=True, capture_output=True, text=True
    )
    return json.loads(completed.stdout)


def test_definitions_import_keeps_publisher_pdf_optimizer_and_browser_out() -> None:
    forbidden = (
        "kpress.cli",
        "kpress.format.pdf",
        "kpress.publish",
        "kpress.publish.optimize",
        "playwright",
        "subprocess",
    )

    loaded = _imported_modules("import kpress.definitions", forbidden)

    assert loaded == dict.fromkeys(forbidden, False)


@pytest.mark.parametrize("statement", ["import kpress", "import kpress.cli"])
def test_definitions_stay_opt_in(statement: str) -> None:
    assert _imported_modules(statement, ("kpress.definitions",)) == {"kpress.definitions": False}
