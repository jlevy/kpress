"""The defining-sentence emphasis grammar of ``kpress.definitions``."""

from __future__ import annotations

from typing import Any

import pytest

from kpress.definitions import Alternate, DefinitionEntry, expected_defined_forms

from .support import check_entries, codes, make_entry

_DAG = (Alternate(kind="abbreviation", text="DAG"),)
_NODE = (Alternate(kind="alias", text="node"),)


def _dag(short_definition: str, **fields: Any) -> DefinitionEntry:
    return make_entry(
        entry_id="directed-acyclic-graph",
        term="directed acyclic graph",
        short_definition=short_definition,
        alternates=_DAG,
        **fields,
    )


def _vertex(short_definition: str, **fields: Any) -> DefinitionEntry:
    return make_entry(
        entry_id="vertex",
        term="vertex",
        short_definition=short_definition,
        alternates=_NODE,
        **fields,
    )


def _edge(short_definition: str, **fields: Any) -> DefinitionEntry:
    return make_entry(short_definition=short_definition, **fields)


def _codes(entry: DefinitionEntry) -> list[str]:
    return codes(check_entries(entry))


# ---- Expected forms ----


@pytest.mark.parametrize(
    ("alternates", "co_definitions", "expected"),
    [
        ((), (), ("graph",)),
        (_DAG[:1], (), ("graph (DAG)",)),
        (_NODE, (), ("graph (or node)",)),
        (
            (Alternate(kind="alias", text="node"), Alternate(kind="alias", text="point")),
            (),
            ("graph (or node or point)",),
        ),
        (
            (
                Alternate(kind="alias", text="other name"),
                Alternate(kind="abbreviation", text="ABC"),
            ),
            (),
            ("graph (ABC or other name)",),
        ),
        (
            (Alternate(kind="abbreviation", text="G"), Alternate(kind="abbreviation", text="GR")),
            (),
            ("graph (G or GR)",),
        ),
        ((), ("vertices", "edges"), ("graph", "vertices", "edges")),
    ],
)
def test_expected_forms_follow_the_grammar(
    alternates: tuple[Alternate, ...], co_definitions: tuple[str, ...], expected: tuple[str, ...]
) -> None:
    entry = make_entry(term="graph", alternates=alternates, co_definitions=co_definitions)

    assert expected_defined_forms(entry) == expected


def test_expected_forms_are_nfc_with_collapsed_whitespace() -> None:
    entry = make_entry(
        term="  Cayley  graph ",
        alternates=(Alternate(kind="alias", text="Cayley  diagram"),),
        co_definitions=("generating\nset", "réseau"),
    )

    assert expected_defined_forms(entry) == (
        "Cayley graph (or Cayley diagram)",
        "generating set",
        "réseau",
    )


# ---- Accepted sentences ----


@pytest.mark.parametrize(
    "entry",
    [
        _dag("A **directed acyclic graph (DAG)** is a directed graph with no directed cycle."),
        _dag("A __directed acyclic graph (DAG)__ uses underscore bold."),
        _dag("A **Directed Acyclic Graph (dag)** compares case-insensitively."),
        _dag("A **directed\nacyclic graph (DAG)** wraps across a soft line break."),
        _dag("A ***directed acyclic graph (DAG)*** may also be italic around the bold."),
        _vertex("A **vertex (or node)** is a point."),
        make_entry(term="Vertex", short_definition="A **vertex** is a point."),
        make_entry(term="réseau", short_definition="A **réseau** is a network."),
        _edge(
            "An **edge** joins two vertices, its **endpoints**.",
            co_definitions=("endpoints",),
        ),
        _edge(r"An **edge** is not \*\*emphasis\*\* when escaped."),
        _edge("An **edge** is not `**bold**` inside a code span."),
        _edge("An **edge** keeps $a*b*c$ and $**x**$ as math."),
        _edge("An **edge** may mention `<b>` in code."),
        _edge("An **edge** joins two vertices.", detail="Its *direction* is italic, not bold."),
        _edge("An **edge** joins two vertices.", notation="$e = (u, v)$"),
    ],
)
def test_well_formed_sentences_pass(entry: DefinitionEntry) -> None:
    assert check_entries(entry) == []


# ---- Missing, extra, and mismatched bold ----


@pytest.mark.parametrize(
    "sentence",
    [
        "An edge joins two vertices.",
        r"An \*\*edge\*\* is escaped, not bold.",
        "An `**edge**` is code, not bold.",
        "An $**edge**$ is math, not bold.",
        "An ** edge ** has spaces inside the markers.",
    ],
)
def test_sentence_without_counted_bold_is_missing(sentence: str) -> None:
    diagnostics = check_entries(_edge(sentence))

    assert codes(diagnostics) == ["emphasis-missing"]
    assert diagnostics[0].field == "entries[0].short_definition"
    assert diagnostics[0].message == "short_definition must bold **edge**; found no bold text."


def test_missing_co_definition_is_named() -> None:
    diagnostics = check_entries(
        _edge("An **edge** joins its endpoints.", co_definitions=("endpoints",))
    )

    assert codes(diagnostics) == ["emphasis-missing"]
    assert diagnostics[0].message == (
        "short_definition must bold **edge**, **endpoints**; found **edge**. "
        "Missing: **endpoints**."
    )


def test_extra_bold_in_the_sentence_is_reported() -> None:
    diagnostics = check_entries(_edge("An **edge** joins two **vertices**."))

    assert codes(diagnostics) == ["emphasis-extra"]
    assert "Remove the bold from **vertices**" in diagnostics[0].message


def test_mismatched_bold_lists_the_expected_forms_exactly() -> None:
    diagnostics = check_entries(_dag("A **directed graph** has no directed cycle."))

    assert codes(diagnostics) == ["emphasis-mismatch"]
    assert diagnostics[0].message == (
        "short_definition bold text does not match the defined forms: expected exactly "
        "**directed acyclic graph (DAG)**; found **directed graph**."
    )


def test_out_of_order_forms_are_a_mismatch() -> None:
    diagnostics = check_entries(
        _edge("Two **endpoints** bound an **edge**.", co_definitions=("endpoints",))
    )

    assert codes(diagnostics) == ["emphasis-mismatch"]
    assert "out of order: expected **edge**, **endpoints** in that order" in (
        diagnostics[0].message
    )


@pytest.mark.parametrize(
    ("entry", "code"),
    [
        (_vertex("A **vertex** (or node) is a point."), "emphasis-mismatch"),
        (_vertex("A **vertex** (or **node**) is a point."), "emphasis-extra"),
        (_dag("A **directed acyclic graph** (DAG) has no cycle."), "emphasis-mismatch"),
        (_dag("A **directed acyclic graph** (**DAG**) has no cycle."), "emphasis-extra"),
        (_dag("A directed acyclic graph (**DAG**) has no cycle."), "emphasis-mismatch"),
    ],
)
def test_parenthetical_outside_the_bold_gets_a_hint(entry: DefinitionEntry, code: str) -> None:
    diagnostics = check_entries(entry)

    assert codes(diagnostics) == [code]
    form = expected_defined_forms(entry)[0]
    assert diagnostics[0].message.endswith(
        f"Bold the whole form, parenthetical included: **{form}**."
    )


# ---- Formatting inside bold ----


@pytest.mark.parametrize(
    ("sentence", "content"),
    [
        ("A **directed acyclic graph (*DAG*)** is acyclic.", "italics"),
        ("A **directed acyclic graph (`DAG`)** is acyclic.", "inline code"),
        ("A **directed acyclic graph ($DAG$)** is acyclic.", "math"),
        (r"A **directed acyclic graph (\(DAG\))** is acyclic.", "math"),
        ("A **directed acyclic graph ([DAG](https://example.org))** is acyclic.", "a link"),
        ("A **directed acyclic graph (**DAG**)** is acyclic.", "nested bold"),
        ("A **directed acyclic graph (~~DAG~~)** is acyclic.", "strikethrough"),
        ("A **directed acyclic graph  \n(DAG)** is acyclic.", "a hard line break"),
    ],
)
def test_bold_must_hold_plain_text_only(sentence: str, content: str) -> None:
    diagnostics = check_entries(_dag(sentence))

    assert "emphasis-format" in codes(diagnostics)
    message = next(d.message for d in diagnostics if d.code == "emphasis-format")
    assert f"contains {content};" in message


def test_formatted_bold_with_the_right_text_is_only_a_format_finding() -> None:
    assert _codes(_dag("A **directed acyclic graph (`DAG`)** is acyclic.")) == ["emphasis-format"]


# ---- Raw HTML and reserved bold ----


@pytest.mark.parametrize(
    "sentence",
    [
        "A <b>vertex (or node)</b> is a point.",
        'A <STRONG class="term">vertex (or node)</STRONG> is a point.',
        "A <b\n>vertex (or node)</b> is a point.",
    ],
)
def test_raw_html_bold_in_the_sentence_is_reported(sentence: str) -> None:
    diagnostics = check_entries(_vertex(sentence))

    # Same field, so ordered by code.
    assert codes(diagnostics) == ["emphasis-missing", "raw-html-emphasis"]


def test_other_raw_html_is_not_bold() -> None:
    entry = _vertex("A **vertex (or node)** is a <bdi>point</bdi><br> in a <blockquote>.")

    assert check_entries(entry) == []


@pytest.mark.parametrize("field", ["detail", "notation"])
def test_bold_outside_the_defining_sentence_is_extra(field: str) -> None:
    entry = _edge("An **edge** joins two vertices.", **{field: "Its **direction** matters."})

    diagnostics = check_entries(entry)

    assert codes(diagnostics) == ["emphasis-extra"]
    assert diagnostics[0].field == f"entries[0].{field}"
    assert diagnostics[0].message == (
        f"{field} must not use bold; found **direction**. "
        "Reserve bold for the defining sentence in short_definition."
    )


@pytest.mark.parametrize("field", ["detail", "notation"])
def test_raw_html_bold_outside_the_sentence_is_reported(field: str) -> None:
    entry = _edge("An **edge** joins two vertices.", **{field: "Its <b>direction</b> matters."})

    diagnostics = check_entries(entry)

    assert [(d.code, d.field) for d in diagnostics] == [
        ("raw-html-emphasis", f"entries[0].{field}")
    ]


def test_emphasis_comparison_waits_for_valid_forms() -> None:
    # A blank term or a broken alternate already has its own diagnostic; comparing bold
    # against forms built from it would only add noise.
    assert _codes(make_entry(term=" ", short_definition="Plain.")) == ["empty-text"]
    assert _codes(_edge("An **edge**.", alternates=(Alternate(kind="alias", text="(link)"),))) == [
        "invalid-alternate"
    ]


def test_defined_form_replaces_the_term_as_the_primary_bold_form() -> None:
    from kpress.definitions import DefinitionEntry, check_definitions, expected_defined_forms
    from kpress.definitions.records import DefinitionSet

    entry = DefinitionEntry(
        id="kernel-and-image",
        term="Kernel and Image",
        defined_form="kernel",
        co_definitions=("image",),
        short_definition="The **kernel** of a map is what it sends to zero; its **image** is what it reaches.",
    )
    assert expected_defined_forms(entry) == ("kernel", "image")
    assert check_definitions(DefinitionSet(version=1, entries=(entry,))) == []
    wrong = DefinitionEntry(
        id="kernel-and-image",
        term="Kernel and Image",
        co_definitions=("image",),
        short_definition=entry.short_definition,
    )
    codes = [d.code for d in check_definitions(DefinitionSet(version=1, entries=(wrong,)))]
    assert "emphasis-mismatch" in codes


def test_defined_form_round_trips_and_rejects_blank_text() -> None:
    from kpress.definitions import check_definitions, parse_definitions

    entry: dict[str, object] = {
        "id": "kernel-and-image",
        "term": "Kernel and Image",
        "defined_form": "kernel",
        "co_definitions": ["image"],
        "short_definition": "The **kernel** maps to zero; the **image** is reached.",
    }
    data: dict[str, object] = {"version": 1, "entries": [entry]}
    parsed = parse_definitions(data)
    assert parse_definitions(parsed.to_dict()) == parsed
    entry["defined_form"] = "  "
    blank = parse_definitions(data)
    assert [d.code for d in check_definitions(blank)] == ["empty-text"]
