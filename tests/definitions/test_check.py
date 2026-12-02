"""Semantic checks and deterministic ordering for ``kpress.definitions``."""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from kpress.definitions import (
    Alternate,
    DefinitionDiagnostic,
    DefinitionGroup,
    DefinitionSet,
    SourceRef,
    check_definitions,
    check_definitions_file,
    load_definitions,
)
from kpress.definitions.records import sort_diagnostics

from .support import INVALID_FIXTURE, VALID_FIXTURE, check_entries, codes, make_entry


def _findings(diagnostics: list[DefinitionDiagnostic]) -> list[tuple[str, str | None]]:
    return [(code, d.field) for code, d in zip(codes(diagnostics), diagnostics, strict=True)]


def test_valid_fixture_has_no_diagnostics() -> None:
    assert check_definitions(load_definitions(VALID_FIXTURE)) == []
    assert check_definitions_file(VALID_FIXTURE) == []
    assert check_definitions_file(str(VALID_FIXTURE)) == []


def test_invalid_fixture_reports_each_problem_once() -> None:
    assert _findings(check_definitions_file(INVALID_FIXTURE)) == [
        ("invalid-id", "entries[0].id"),
        ("unknown-related", "entries[0].related[0]"),
        ("emphasis-mismatch", "entries[0].short_definition"),
        ("invalid-url", "entries[0].teaching_href"),
        ("unknown-group", "entries[1].group"),
        ("emphasis-missing", "entries[1].short_definition"),
    ]


def test_check_file_returns_load_diagnostics_instead_of_raising(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text('{"version": 1, "entries": [', encoding="utf-8")

    assert codes(check_definitions_file(path)) == ["invalid-json"]


def test_diagnostics_carry_entry_id_and_location() -> None:
    [diagnostic] = check_entries(make_entry(term=" ", location="glossary.yaml:40"))

    assert diagnostic.as_dict() == {
        "code": "empty-text",
        "message": "term is blank",
        "entry_id": "edge",
        "field": "entries[0].term",
        "location": "glossary.yaml:40",
        "severity": "error",
    }


def test_programmatic_set_with_another_version_is_unsupported() -> None:
    definitions = DefinitionSet(version=2, entries=(make_entry(entry_id="Not Checked"),))

    assert _findings(check_definitions(definitions)) == [("unsupported-version", "version")]


# ---- Ids and references ----


@pytest.mark.parametrize(
    "bad_id",
    ["Vertex", "vertex_1", "-edge", "edge-", "dag--2", "", "edge\n", "été", "two words"],
)
def test_invalid_ids_are_reported_for_entries_groups_and_related(bad_id: str) -> None:
    definitions = DefinitionSet(
        version=1,
        entries=(
            make_entry(related=(bad_id,)),
            make_entry(entry_id=bad_id, term="vertex", short_definition="A **vertex**."),
        ),
        groups=(DefinitionGroup(id=bad_id, title="Graphs"),),
    )

    assert _findings(check_definitions(definitions)) == [
        ("invalid-id", "groups[0].id"),
        ("invalid-id", "entries[0].related[0]"),
        ("invalid-id", "entries[1].id"),
    ]


@pytest.mark.parametrize("good_id", ["a", "dag", "dag-2", "3-colorable", "k-d-tree"])
def test_well_formed_ids_pass(good_id: str) -> None:
    assert check_entries(make_entry(entry_id=good_id)) == []


def test_duplicate_entry_ids_point_at_the_first_use() -> None:
    diagnostics = check_entries(
        make_entry(),
        make_entry(entry_id="vertex", term="vertex", short_definition="A **vertex**."),
        make_entry(),
    )

    assert _findings(diagnostics) == [("duplicate-id", "entries[2].id")]
    assert "already used by entries[0]" in diagnostics[0].message


def test_groups_must_be_unique_and_known() -> None:
    definitions = DefinitionSet(
        version=1,
        entries=(
            make_entry(group="graphs"),
            make_entry(
                entry_id="vertex", term="vertex", short_definition="A **vertex**.", group="trees"
            ),
        ),
        groups=(
            DefinitionGroup(id="graphs", title="Graphs"),
            DefinitionGroup(id="graphs", title="Again"),
        ),
    )

    assert _findings(check_definitions(definitions)) == [
        ("duplicate-group", "groups[1].id"),
        ("unknown-group", "entries[1].group"),
    ]


def test_a_group_reference_without_any_groups_is_unknown() -> None:
    assert _findings(check_entries(make_entry(group="graphs"))) == [
        ("unknown-group", "entries[0].group")
    ]


def test_related_ids_must_name_another_entry() -> None:
    diagnostics = check_entries(
        make_entry(related=("vertex", "edge", "missing")),
        make_entry(entry_id="vertex", term="vertex", short_definition="A **vertex**."),
    )

    assert _findings(diagnostics) == [
        ("self-related", "entries[0].related[1]"),
        ("unknown-related", "entries[0].related[2]"),
    ]


# ---- Text and alternates ----


@pytest.mark.parametrize(
    ("fields", "field"),
    [
        ({"term": "  "}, "entries[0].term"),
        ({"short_definition": "\n"}, "entries[0].short_definition"),
        ({"notation": ""}, "entries[0].notation"),
        ({"detail": " "}, "entries[0].detail"),
        ({"alternates": (Alternate(kind="alias", text=" "),)}, "entries[0].alternates[0].text"),
        ({"co_definitions": ("",)}, "entries[0].co_definitions[0]"),
        ({"sources": (SourceRef(label=""),)}, "entries[0].sources[0].label"),
        ({"sources": (SourceRef(label="Notes", locator=" "),)}, "entries[0].sources[0].locator"),
    ],
)
def test_blank_text_is_reported(fields: dict[str, Any], field: str) -> None:
    entry = make_entry(**fields)

    assert _findings(check_entries(entry)) == [("empty-text", field)]


def test_blank_group_title_is_reported() -> None:
    definitions = DefinitionSet(
        version=1, entries=(make_entry(),), groups=(DefinitionGroup(id="graphs", title=""),)
    )

    assert _findings(check_definitions(definitions)) == [("empty-text", "groups[0].title")]


@pytest.mark.parametrize("text", ["(DAG)", "DAG)", "DAGs (plural"])
def test_alternate_text_with_parentheses_is_invalid(text: str) -> None:
    entry = make_entry(
        entry_id="directed-acyclic-graph",
        term="directed acyclic graph",
        short_definition="A **directed acyclic graph** is acyclic.",
        alternates=(Alternate(kind="abbreviation", text=text),),
    )

    assert _findings(check_entries(entry)) == [
        ("invalid-alternate", "entries[0].alternates[0].text")
    ]


def test_programmatic_alternate_with_unknown_kind_is_invalid() -> None:
    entry = make_entry(alternates=(Alternate(kind="acronym", text="E"),))  # pyright: ignore[reportArgumentType]

    assert _findings(check_entries(entry)) == [
        ("invalid-alternate", "entries[0].alternates[0].kind")
    ]


# ---- URLs ----

_REJECTED_EVERYWHERE = [
    "javascript:alert(1)",
    "JavaScript:alert(1)",
    "data:text/html,<p>x</p>",
    "file:///etc/hosts",
    "vbscript:msgbox(1)",
    "mailto:someone@example.org",
    "ftp://example.org/graphs",
    "java\nscript:alert(1)",
    "\tjavascript:alert(1)",
    " https://example.org/dag",
    "https://exa mple.org/dag",
    "https://example.org/​dag",
    "https://example.org/\u0000",
    "https:\\\\example.org\\dag",
    "http://",
    "https:example.org",
    "http://[::1/dag",
    "http://example.org:99999/dag",
    "http://example.org:port/dag",
    "",
]


@pytest.mark.parametrize("url", [*_REJECTED_EVERYWHERE, "graphs.html", "#dag", "/glossary/dag"])
def test_source_urls_must_be_absolute_http(url: str) -> None:
    entry = make_entry(sources=(SourceRef(label="Notes", url=url),))

    diagnostics = check_entries(entry)

    assert _findings(diagnostics) == [("invalid-url", "entries[0].sources[0].url")]
    assert diagnostics[0].message.startswith("url ")


@pytest.mark.parametrize(
    "url", ["https://example.org/graphs/dag", "HTTP://Example.org/dag", "http://127.0.0.1:8000/x"]
)
def test_source_urls_accept_http_and_https(url: str) -> None:
    assert check_entries(make_entry(sources=(SourceRef(label="Notes", url=url),))) == []


@pytest.mark.parametrize(
    "href", [*_REJECTED_EVERYWHERE, "//example.org/graphs", "#", "glossary:dag", "a:b/c.html"]
)
def test_teaching_href_rejects_other_schemes_and_malformed_urls(href: str) -> None:
    diagnostics = check_entries(make_entry(teaching_href=href))

    assert _findings(diagnostics) == [("invalid-url", "entries[0].teaching_href")]
    assert diagnostics[0].message.startswith("teaching_href ")


@pytest.mark.parametrize(
    "href",
    [
        "#dependencies",
        "graphs.html#dependencies",
        "../notes/graphs.html",
        "/glossary/dag/",
        "?term=dag",
        "notes/a:b.html",
        "https://example.org/graphs#dag",
    ],
)
def test_teaching_href_accepts_fragments_relative_and_http(href: str) -> None:
    assert check_entries(make_entry(teaching_href=href)) == []


# ---- Deterministic ordering ----


def _noisy_set() -> DefinitionSet:
    entries = [
        make_entry(
            entry_id=f"term-{index}",
            term=f"term {index}",
            short_definition=f"A plain sentence about term {index}.",
            related=("missing", f"term-{index}"),
            teaching_href="javascript:void(0)",
            group="nowhere",
        )
        for index in range(12)
    ]
    return DefinitionSet(
        version=1,
        entries=tuple(entries),
        groups=(
            DefinitionGroup(id="Bad Group", title=""),
            DefinitionGroup(id="Bad Group", title="x"),
        ),
    )


def test_order_is_groups_then_entries_by_index_then_field_then_code() -> None:
    diagnostics = check_definitions(_noisy_set())
    fields = [d.field for d in diagnostics]

    assert diagnostics == sort_diagnostics(diagnostics)
    assert _findings(diagnostics)[:4] == [
        ("invalid-id", "groups[0].id"),
        ("empty-text", "groups[0].title"),
        ("duplicate-group", "groups[1].id"),
        ("invalid-id", "groups[1].id"),
    ]
    # Natural index order: entries[2] precedes entries[10].
    assert fields.index("entries[2].group") < fields.index("entries[10].group")
    assert _findings(diagnostics)[4:10] == [
        ("unknown-group", "entries[0].group"),
        ("unknown-related", "entries[0].related[0]"),
        ("self-related", "entries[0].related[1]"),
        ("emphasis-missing", "entries[0].short_definition"),
        ("invalid-url", "entries[0].teaching_href"),
        ("unknown-group", "entries[1].group"),
    ]


@pytest.mark.parametrize("seed", range(5))
def test_sorting_is_independent_of_generation_order(seed: int) -> None:
    diagnostics = check_definitions(_noisy_set())
    shuffled = list(diagnostics)
    random.Random(seed).shuffle(shuffled)

    assert sort_diagnostics(shuffled) == diagnostics


def test_output_is_identical_across_hash_seeds() -> None:
    code = """
import json, sys
from kpress.definitions import check_definitions_file
diagnostics = check_definitions_file(sys.argv[1])
print(json.dumps([d.as_dict() for d in diagnostics]))
"""
    outputs: set[str] = set()
    for seed in ("0", "1", "4242"):
        completed = subprocess.run(
            [sys.executable, "-c", code, str(INVALID_FIXTURE)],
            check=True,
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONHASHSEED": seed},
        )
        outputs.add(completed.stdout)

    assert len(outputs) == 1
    assert len(json.loads(outputs.pop())) == 6
