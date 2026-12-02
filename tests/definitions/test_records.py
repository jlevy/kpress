"""Records, JSON interchange, and shape loading for ``kpress.definitions``."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

import pytest

from kpress.definitions import (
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

from .support import VALID_FIXTURE, codes, document, entry_data


def _load_error(source: str | bytes | Path) -> KPressDefinitionsError:
    with pytest.raises(KPressDefinitionsError) as caught:
        load_definitions(source)
    return caught.value


def _parse_error(data: Mapping[str, object]) -> KPressDefinitionsError:
    with pytest.raises(KPressDefinitionsError) as caught:
        parse_definitions(data)
    return caught.value


def _findings(error: KPressDefinitionsError) -> list[tuple[str, str | None]]:
    return [
        (code, d.field) for code, d in zip(codes(error.diagnostics), error.diagnostics, strict=True)
    ]


# ---- Records and round trip ----


def test_fixture_loads_into_frozen_records() -> None:
    definitions = load_definitions(VALID_FIXTURE)

    assert definitions.version == 1
    assert definitions.groups == (
        DefinitionGroup(id="graphs", title="Graphs"),
        DefinitionGroup(id="orderings", title="Orderings"),
    )
    dag = definitions.by_id()["directed-acyclic-graph"]
    assert dag.alternates == (Alternate(kind="abbreviation", text="DAG"),)
    assert dag.sources == (
        SourceRef(label="Example graph notes", url="https://example.org/graphs/dag", locator="§2"),
    )
    assert dag.related == ("vertex", "edge", "topological-order")
    assert dag.location == "glossary.yaml:12"
    assert definitions.by_id()["edge"].co_definitions == ("endpoints",)
    with pytest.raises(AttributeError):
        dag.term = "changed"  # pyright: ignore[reportAttributeAccessIssue]


def test_to_dict_round_trips_through_parse_and_json() -> None:
    definitions = load_definitions(VALID_FIXTURE)

    data = definitions.to_dict()

    assert parse_definitions(data) == definitions
    assert json.loads(json.dumps(data)) == data
    assert load_definitions(json.dumps(data)) == definitions
    assert data == json.loads(VALID_FIXTURE.read_text(encoding="utf-8"))


def test_to_dict_omits_unset_optional_fields() -> None:
    definitions = DefinitionSet(
        version=1,
        entries=(DefinitionEntry(id="edge", term="edge", short_definition="An **edge**."),),
    )

    assert definitions.to_dict() == {
        "version": 1,
        "entries": [{"id": "edge", "term": "edge", "short_definition": "An **edge**."}],
    }
    assert parse_definitions(definitions.to_dict()) == definitions


def test_optional_strings_accept_null() -> None:
    data = document(entry_data(notation=None, detail=None, teaching_href=None, group=None))

    entry = parse_definitions(data).entries[0]

    assert (entry.notation, entry.detail, entry.teaching_href, entry.group) == (None,) * 4


def test_by_id_keeps_the_first_entry_for_a_repeated_id() -> None:
    first = DefinitionEntry(id="edge", term="edge", short_definition="An **edge** one.")
    second = DefinitionEntry(id="edge", term="edge", short_definition="An **edge** two.")

    assert DefinitionSet(version=1, entries=(first, second)).by_id() == {"edge": first}


def test_load_reads_paths_text_and_bytes_alike(tmp_path: Path) -> None:
    text = VALID_FIXTURE.read_text(encoding="utf-8")
    with_bom = tmp_path / "bom.json"
    with_bom.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))

    expected = load_definitions(VALID_FIXTURE)

    assert load_definitions(text) == expected
    assert load_definitions(text.encode("utf-8")) == expected
    assert load_definitions(with_bom) == expected


def test_load_lets_missing_files_raise_oserror(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_definitions(tmp_path / "absent.json")


# ---- Diagnostics ----


def test_diagnostic_as_dict_is_stable() -> None:
    diagnostic = DefinitionDiagnostic(
        code="empty-text",
        message="term is blank",
        entry_id="edge",
        field="entries[0].term",
        location="glossary.yaml:9",
    )
    bare = DefinitionDiagnostic(code="invalid-json", message="invalid JSON")

    assert list(diagnostic.as_dict().items()) == [
        ("code", "empty-text"),
        ("message", "term is blank"),
        ("entry_id", "edge"),
        ("field", "entries[0].term"),
        ("location", "glossary.yaml:9"),
        ("severity", "error"),
    ]
    assert bare.as_dict() == {
        "code": "invalid-json",
        "message": "invalid JSON",
        "entry_id": None,
        "field": None,
        "location": None,
        "severity": "error",
    }
    assert json.loads(json.dumps(bare.as_dict())) == bare.as_dict()


def test_error_carries_every_shape_diagnostic_in_order() -> None:
    data = document(
        entry_data(term=3, extra="x"),
        entry_data(id="vertex", alternates={}),
        groups=[{"id": "graphs"}],
    )

    error = _parse_error(data)

    assert _findings(error) == [
        ("missing-field", "groups[0].title"),
        ("unknown-field", "entries[0].extra"),
        ("invalid-shape", "entries[0].term"),
        ("invalid-shape", "entries[1].alternates"),
    ]
    assert isinstance(error, ValueError)
    assert str(error).startswith("4 definition diagnostics; first: missing-field at groups[0]")
    assert error.diagnostics[1].entry_id == "edge"


# ---- JSON decoding ----


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ('{"version": 1, "version": 1, "entries": []}', "version"),
        (
            '{"version": 1, "entries": [{"id": "edge", "term": "a", "term": "b", '
            '"short_definition": "x"}]}',
            "entries[0].term",
        ),
        (
            '{"version": 1, "entries": [{"id": "dag", "term": "t", "short_definition": "x", '
            '"alternates": [{"kind": "alias", "text": "a", "text": "b"}]}]}',
            "entries[0].alternates[0].text",
        ),
    ],
)
def test_duplicate_keys_are_rejected_with_their_path(text: str, field: str) -> None:
    error = _load_error(text)

    assert _findings(error) == [("duplicate-key", field)]


def test_duplicate_key_inside_an_entry_names_the_entry() -> None:
    text = (
        '{"version": 1, "entries": [{"id": "edge", "location": "g.yaml:4", '
        '"term": "a", "term": "b", "short_definition": "x"}]}'
    )

    [diagnostic] = _load_error(text).diagnostics

    assert (diagnostic.entry_id, diagnostic.location) == ("edge", "g.yaml:4")


def test_invalid_json_reports_line_and_column() -> None:
    error = _load_error('{\n  "version": 1,\n  "entries": [}\n}')

    [diagnostic] = error.diagnostics
    assert codes([diagnostic]) == ["invalid-json"]
    assert diagnostic.location == "3:15"
    assert "line 3, column 15" in diagnostic.message


@pytest.mark.parametrize(
    ("source", "fragment"),
    [
        (b'{"version": 1, "entries": [], "x": "\xff"}', "not UTF-8 (byte 36)"),
        ('{"version": NaN, "entries": []}', "'NaN' is not a JSON value"),
        ("[" * 100_000 + "]" * 100_000, "nested too deeply"),
        ("", "Expecting value"),
    ],
)
def test_other_unreadable_json_is_invalid_json(source: str | bytes, fragment: str) -> None:
    [diagnostic] = _load_error(source).diagnostics

    assert codes([diagnostic]) == ["invalid-json"]
    assert fragment in diagnostic.message


# ---- Shape ----


@pytest.mark.parametrize("version", [2, 0, -1])
def test_unsupported_version_is_reported_alone(version: int) -> None:
    error = _parse_error({"version": version, "entries": "not checked", "future": True})

    assert _findings(error) == [("unsupported-version", "version")]
    assert f"version {version}" in error.diagnostics[0].message


@pytest.mark.parametrize("version", ["1", True, 1.0, None])
def test_non_integer_version_is_invalid_shape(version: object) -> None:
    assert _findings(_parse_error({"version": version, "entries": []})) == [
        ("invalid-shape", "version")
    ]


@pytest.mark.parametrize(
    ("data", "field"),
    [
        ({"version": 1, "entries": [], "glossary": []}, "glossary"),
        (document(groups=[{"id": "graphs", "title": "Graphs", "color": "red"}]), "groups[0].color"),
        (document(entry_data(aliases=["node"])), "entries[0].aliases"),
        (
            document(entry_data(alternates=[{"kind": "alias", "text": "node", "lang": "en"}])),
            "entries[0].alternates[0].lang",
        ),
        (
            document(entry_data(sources=[{"label": "Notes", "page": 4}])),
            "entries[0].sources[0].page",
        ),
    ],
)
def test_unknown_fields_are_rejected_at_every_level(data: Mapping[str, object], field: str) -> None:
    error = _parse_error(data)

    assert _findings(error) == [("unknown-field", field)]
    assert "allowed fields are" in error.diagnostics[0].message


@pytest.mark.parametrize(
    ("data", "fields"),
    [
        ({}, ["version", "entries"]),
        ({"version": 1}, ["entries"]),
        (document({}), ["entries[0].id", "entries[0].short_definition", "entries[0].term"]),
        (document(groups=[{"title": "Graphs"}]), ["groups[0].id"]),
        (document(entry_data(alternates=[{"kind": "alias"}])), ["entries[0].alternates[0].text"]),
        (
            document(entry_data(sources=[{"url": "https://example.org"}])),
            ["entries[0].sources[0].label"],
        ),
    ],
)
def test_missing_required_fields_are_reported(
    data: Mapping[str, object], fields: list[str]
) -> None:
    error = _parse_error(data)

    assert _findings(error) == [("missing-field", field) for field in fields]


@pytest.mark.parametrize(
    ("data", "field"),
    [
        ({"version": 1, "entries": {}}, "entries"),
        ({"version": 1, "groups": "graphs", "entries": []}, "groups"),
        ({"version": 1, "groups": ["graphs"], "entries": []}, "groups[0]"),
        ({"version": 1, "entries": ["edge"]}, "entries[0]"),
        (document(entry_data(term=7)), "entries[0].term"),
        (document(entry_data(short_definition=["An edge."])), "entries[0].short_definition"),
        (document(entry_data(alternates={"kind": "alias"})), "entries[0].alternates"),
        (document(entry_data(alternates=["node"])), "entries[0].alternates[0]"),
        (
            document(entry_data(alternates=[{"kind": "alias", "text": None}])),
            "entries[0].alternates[0].text",
        ),
        (document(entry_data(co_definitions="endpoints")), "entries[0].co_definitions"),
        (document(entry_data(related=["vertex", 2])), "entries[0].related[1]"),
        (document(entry_data(notation=1)), "entries[0].notation"),
        (document(entry_data(detail=False)), "entries[0].detail"),
        (
            document(entry_data(sources=[{"label": "Notes", "url": 5}])),
            "entries[0].sources[0].url",
        ),
        (document(entry_data(location=12)), "entries[0].location"),
        (document(groups=[{"id": "graphs", "title": None}]), "groups[0].title"),
    ],
)
def test_wrong_types_are_invalid_shape(data: Mapping[str, object], field: str) -> None:
    assert _findings(_parse_error(data)) == [("invalid-shape", field)]


@pytest.mark.parametrize("text", ["[]", '"definitions"', "1", "null"])
def test_non_object_documents_are_invalid_shape(text: str) -> None:
    [diagnostic] = _load_error(text).diagnostics

    assert codes([diagnostic]) == ["invalid-shape"]
    assert diagnostic.field is None
    assert diagnostic.message.startswith("definition set must be a JSON object")


def test_unknown_alternate_kind_is_rejected_at_load() -> None:
    data = document(entry_data(alternates=[{"kind": "acronym", "text": "E"}]))

    assert _findings(_parse_error(data)) == [("invalid-alternate", "entries[0].alternates[0].kind")]
