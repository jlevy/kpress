"""Rendering of the opt-in definitions module: entries, term links, previews, assets."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

import pytest

from kpress.definitions.records import DefinitionSet, parse_definitions
from kpress.definitions.render import DefinitionsModule, definitions_module_from_config
from kpress.devices import DevicesModule
from kpress.errors import KPressInvalidRequestError, KPressPublishError
from kpress.format import DocumentInput, RenderOptions, render_fragment, render_page
from kpress.format.model import AssetMode, AssetPolicy, RenderedDocument, RenderedPage, TrustMode
from kpress.format.modules import modules_from_config
from kpress.publish import build_site, load_config

RECORDS: dict[str, object] = {
    "version": 1,
    "groups": [{"id": "graphs", "title": "Graphs"}, {"id": "orders", "title": "Orders"}],
    "entries": [
        {
            "id": "directed-acyclic-graph",
            "term": "directed acyclic graph",
            "alternates": [{"kind": "abbreviation", "text": "DAG"}],
            "short_definition": (
                "A **directed acyclic graph (DAG)** is a directed graph with no directed "
                "cycle, such as $a \\to b$."
            ),
            "detail": "Every DAG has a topological order.",
            "related": ["vertex", "topological-order"],
            "sources": [
                {"label": "Example notes", "url": "https://example.org/dag", "locator": "§2"}
            ],
            "teaching_href": "graphs.html#dependencies",
            "group": "graphs",
        },
        {
            "id": "vertex",
            "term": "vertex",
            "alternates": [{"kind": "alias", "text": "node"}],
            "short_definition": "A **vertex (or node)** is a point of a graph.",
            "group": "graphs",
        },
        {
            "id": "topological-order",
            "term": "topological order",
            "short_definition": "A **topological order** lists vertices so edges point forward.",
            "group": "orders",
        },
    ],
}


def _defs() -> DefinitionSet:
    return parse_definitions(RECORDS)


def _doc(markdown: str, *, trust_mode: TrustMode = "trusted") -> DocumentInput:
    return DocumentInput(
        title="Doc",
        source_text=markdown,
        source_path="doc.md",
        body_markdown=markdown,
        trust_mode=trust_mode,
    )


def _body(html: str) -> str:
    return html[html.index('<div class="kpress-prose') :]


def _module_assets(rendered: RenderedDocument | RenderedPage) -> list[str]:
    return [asset.path for asset in rendered.assets.assets if asset.path.startswith("modules/")]


def _render(markdown: str, **module: object) -> RenderedDocument:
    return render_fragment(
        _doc(markdown),
        RenderOptions(modules=(DefinitionsModule(definitions=_defs(), **module),)),  # type: ignore[arg-type]
    )


ORDINARY = """# Ordinary

A [link](#ordinary), `[DAG](term:vertex)` in code, and `<k-block kind="glossary">` in code.

```markdown
<k-block kind="term" ref="vertex">

</k-block>
```

<a class="kpress-term-link" data-kpress-term="vertex" href="#term-vertex">raw</a>
"""


@pytest.mark.parametrize("trust_mode", ["trusted", "sanitized"])
@pytest.mark.parametrize("policy", ["auto", "all", "none"])
def test_enabled_but_unused_module_changes_nothing(
    trust_mode: TrustMode, policy: AssetPolicy
) -> None:
    document = _doc(ORDINARY, trust_mode=trust_mode)
    baseline = render_page(document, RenderOptions(asset_mode="linked", asset_policy=policy))
    module = DefinitionsModule(definitions=_defs(), previews=True)
    enabled = render_page(
        document, RenderOptions(asset_mode="linked", asset_policy=policy, modules=(module,))
    )
    assert enabled.html == baseline.html
    assert enabled.assets == baseline.assets


def test_term_entry_has_authored_anchor_heading_and_details() -> None:
    rendered = _render(
        '# Doc\n\n<k-block kind="term" ref="directed-acyclic-graph">\n\n</k-block>\n'
    )
    body = _body(rendered.html)
    assert '<section class="kpress-term" data-kpress-term="directed-acyclic-graph">' in body
    assert '<h3 id="term-directed-acyclic-graph">directed acyclic graph</h3>' in body
    assert (
        '<p class="kpress-term-definition">A <strong>directed acyclic graph (DAG)</strong>' in body
    )
    assert "kpress-math" in body
    assert rendered.has_math
    assert "Every DAG has a topological order." in body
    related = re.search(r'<p class="kpress-term-related">(.*?)</p>', body, re.DOTALL)
    assert related is not None
    # Vertex is not on this page and there is no glossary page: the link keeps the
    # entry's fragment and the render says so.
    assert 'href="#term-vertex"' in related.group(1)
    assert "Related: " in related.group(1)
    missing = [d for d in rendered.diagnostics if d["type"] == "term_entry_missing"]
    assert len(missing) == 2
    assert 'href="https://example.org/dag"' in body
    assert "Example notes, §2" in body
    assert '<a href="graphs.html#dependencies">Where this is explained</a>' in body
    assert [(entry.title, entry.href) for entry in rendered.toc] == [
        ("directed acyclic graph", "#term-directed-acyclic-graph")
    ]
    assert body.count("A <strong>directed acyclic graph (DAG)</strong>") == 1


def test_entry_content_joins_document_references_and_footnotes() -> None:
    records = _defs()
    dag, vertex, order = records.entries
    vertex = replace(
        vertex,
        detail=(
            "Read [the source][source] and [the guide][guide].[^vertex]\n\n"
            "- [x] Confirm the term\n- [ ] Review the example\n\n"
            "[source]: https://example.org/reference\n"
            "[^vertex]: The entry footnote.\n"
        ),
    )
    module = DefinitionsModule(definitions=replace(records, entries=(dag, vertex, order)))
    rendered = render_fragment(
        _doc(
            '<k-block kind="term" ref="vertex">\n\n</k-block>\n\n'
            "[guide]: https://example.org/guide\n"
        ),
        RenderOptions(modules=(module,)),
    )
    assert re.search(r'<a href="https://example\.org/reference"[^>]*>the source</a>', rendered.html)
    assert re.search(r'<a href="https://example\.org/guide"[^>]*>the guide</a>', rendered.html)
    assert 'href="#fn-1" id="fnref-1"' in rendered.html
    assert 'id="fn-1"' in rendered.html
    assert rendered.html.count('type="checkbox"') == 2
    assert rendered.diagnostics == []


def test_checked_source_urls_preserve_parentheses_and_ampersands() -> None:
    records = _defs()
    dag, vertex, order = records.entries
    source = replace(dag.sources[0], url="https://example.org/a)b?x=1&y=2")
    vertex = replace(vertex, sources=(source,))
    module = DefinitionsModule(definitions=replace(records, entries=(dag, vertex, order)))
    rendered = render_fragment(
        _doc('<k-block kind="term" ref="vertex">\n\n</k-block>'), RenderOptions(modules=(module,))
    )
    assert 'href="https://example.org/a)b?x=1&amp;y=2"' in rendered.html
    assert rendered.diagnostics == []


def test_device_titles_share_document_references_and_footnotes() -> None:
    module = DefinitionsModule(definitions=_defs(), glossary_href="glossary.html", previews=True)
    rendered = render_fragment(
        _doc(
            '<k-block kind="note" title="Read [guide][guide] and [vertex](term:vertex)[^title]">\n\n'
            "A body note.[^body]\n\n</k-block>\n\n"
            "[guide]: https://example.org/guide\n[^title]: The title note.\n[^body]: The body note.\n"
        ),
        RenderOptions(modules=(DevicesModule(), module)),
    )
    title = rendered.html.split('class="kpress-device-title">', 1)[1].split("</span>", 1)[0]
    assert re.search(r'<a href="https://example\.org/guide"[^>]*>guide</a>', title)
    assert 'href="glossary.html#term-vertex"' in title
    assert 'href="#fn-1" id="fnref-1"' in title
    assert 'id="fn-1"' in rendered.html and 'id="fn-2"' in rendered.html
    assert 'data-kpress-term-preview="vertex"' in rendered.html
    assert rendered.diagnostics == []


def test_glossary_renders_groups_in_declared_order() -> None:
    body = _body(_render('# Doc\n\n<k-block kind="glossary">\n\n</k-block>\n').html)
    order = [
        body.index('<h2 id="graphs">Graphs</h2>'),
        body.index('id="term-directed-acyclic-graph"'),
        body.index('id="term-vertex"'),
        body.index('<h2 id="orders">Orders</h2>'),
        body.index('id="term-topological-order"'),
    ]
    assert order == sorted(order)
    assert body.count('<div class="kpress-glossary">') == 1
    # Every related entry is on this page now, so related links stay local.
    assert 'href="#term-vertex" class="kpress-term-link"' in body


def test_glossary_group_selection_has_no_group_heading() -> None:
    body = _body(_render('<k-block kind="glossary" group="orders">\n\n</k-block>\n').html)
    assert 'id="term-topological-order"' in body
    assert 'id="term-vertex"' not in body
    assert "<h2" not in body


@pytest.mark.parametrize("trust_mode", ["trusted", "sanitized"])
@pytest.mark.parametrize("definitions_first", [True, False])
def test_definition_and_device_blocks_compose_in_either_module_order(
    trust_mode: TrustMode, definitions_first: bool
) -> None:
    records = _defs()
    dag, vertex, order = records.entries
    vertex = replace(
        vertex,
        detail=(
            '<k-block kind="important" title="Generated detail">\n\n'
            "Keep **generated content**.\n\n</k-block>"
        ),
    )
    definitions = DefinitionsModule(definitions=replace(records, entries=(dag, vertex, order)))
    devices = DevicesModule()
    modules = (definitions, devices) if definitions_first else (devices, definitions)
    markdown = """<k-block kind="note" id="outer">

The [vertex](term:vertex) belongs to this example.

<k-block kind="term" ref="vertex" id="entry-container" class="compact" data-source="a &quot;quote&quot; and {brace}">

<k-block kind="tip">

Keep the **authored explanation** with the entry.

</k-block>

</k-block>

</k-block>
"""
    rendered = render_fragment(
        _doc(markdown, trust_mode=trust_mode), RenderOptions(modules=modules)
    )
    html = rendered.html
    assert 'id="outer"' in html
    assert 'class="kpress-term compact" id="entry-container"' in html
    assert 'data-source="a &quot;quote&quot; and {brace}"' in html
    assert '<h3 id="term-vertex">vertex</h3>' in html
    assert "<strong>authored explanation</strong>" in html
    assert "<strong>generated content</strong>" in html
    assert 'href="#term-vertex" class="kpress-term-link"' in html
    assert html.count('class="kpress-device"') == 3
    assert rendered.diagnostics == []
    assert set(_module_assets(rendered)) == {
        "modules/definitions/definitions.css",
        "modules/devices/devices.css",
        "modules/devices/device-icons.css",
    }


def test_glossary_intro_can_include_a_term_block_and_its_own_host_attributes() -> None:
    markdown = """<k-block kind="glossary" group="orders" id="selected" class="compact" data-page="reference">

The graph also has this term.

<k-block kind="term" ref="vertex">

An **authored elaboration**.

</k-block>

</k-block>
"""
    rendered = _render(markdown)
    assert (
        '<div class="kpress-glossary compact" id="selected" data-page="reference">' in rendered.html
    )
    assert rendered.html.count('class="kpress-term"') == 2
    assert "<strong>authored elaboration</strong>" in rendered.html
    assert rendered.html.index('id="term-vertex"') < rendered.html.index(
        'id="term-topological-order"'
    )
    assert rendered.diagnostics == []


@pytest.mark.parametrize(
    "attributes",
    [
        'kind="term" ref="vertex" fold="closed"',
        'kind="term" ref="vertex" group="graphs"',
        'kind="glossary" ref="vertex"',
        'kind="term" ref="vertex" data-kpress-term="forged"',
    ],
)
def test_invalid_definition_attributes_report_and_preserve_authored_body(attributes: str) -> None:
    rendered = _render(f"<k-block {attributes}>\n\nKeep **this body**.\n\n</k-block>\n")
    assert "Keep <strong>this body</strong>." in rendered.html
    assert 'id="term-vertex"' not in rendered.html
    assert [(d["type"], d.get("location")) for d in rendered.diagnostics] == [
        ("invalid_definition_block", "line 1")
    ]


def test_inline_definition_inclusion_reports_and_keeps_its_text() -> None:
    rendered = _render('A <k-block kind="term" ref="vertex">plain word</k-block> remains.\n')
    assert "plain word" in rendered.html
    assert 'id="term-vertex"' not in rendered.html
    assert [d["type"] for d in rendered.diagnostics] == ["invalid_definition_block"]
    assert _module_assets(rendered) == []


def test_colon_definition_containers_are_plain_markdown() -> None:
    rendered = _render("::: glossary\n\n:::\n\n::: term vertex\n\n:::\n")
    assert "::: glossary" in rendered.html
    assert "::: term vertex" in rendered.html
    assert 'id="term-vertex"' not in rendered.html
    assert rendered.diagnostics == []
    assert _module_assets(rendered) == []


@pytest.mark.parametrize(
    "glossary_href",
    [
        "glossary.html",
        "../glossary.html",
        "/guide/glossary.html",
        "https://glossary.example:8443/terms?lang=en",
    ],
)
def test_term_links_resolve_locally_then_to_the_glossary_page(glossary_href: str) -> None:
    markdown = 'A [DAG](term:directed-acyclic-graph) and a [](term:vertex).\n\n<k-block kind="term" ref="vertex">\n\n</k-block>\n'
    body = _body(_render(markdown, glossary_href=glossary_href).html)
    assert re.search(
        rf'<a href="{re.escape(glossary_href)}#term-directed-acyclic-graph" '
        r'class="kpress-term-link" data-kpress-term="directed-acyclic-graph"[^>]*>DAG</a>',
        body,
    )
    assert (
        '<a href="#term-vertex" class="kpress-term-link" data-kpress-term="vertex">vertex</a>'
        in body
    )


def test_unknown_terms_and_missing_entries_report_and_keep_text() -> None:
    rendered = _render(
        'A [ghost](term:ghost) and [DAG](term:directed-acyclic-graph).\n\n<k-block kind="term" ref="ghost">\n\n</k-block>\n'
    )
    body = _body(rendered.html)
    assert "A ghost and" in body
    found = [(d["type"], d.get("location")) for d in rendered.diagnostics]
    assert ("unknown_term", "line 1") in found
    assert ("unknown_term", "line 3") in found
    assert ("term_entry_missing", "line 1") in found


def test_bare_anchor_prefix_keeps_published_ids_and_moves_same_named_headings() -> None:
    rendered = _render(
        '# Vertex\n\n<k-block kind="term" ref="vertex">\n\n</k-block>\n', anchor_prefix=""
    )
    assert '<h1 id="vertex-1">Vertex</h1>' in rendered.html
    assert '<h3 id="vertex">vertex</h3>' in rendered.html
    assert rendered.diagnostics == []


def test_anchor_collision_with_a_non_heading_id_is_reported() -> None:
    rendered = _render(
        '<div id="term-vertex">Raw.</div>\n\n<k-block kind="term" ref="vertex">\n\n</k-block>\n'
    )
    assert [d["type"] for d in rendered.diagnostics] == ["term_anchor_collision"]


def test_data_id_is_not_an_entry_anchor() -> None:
    rendered = _render(
        '<div data-id="term-vertex">Raw.</div>\n\n<k-block kind="term" ref="vertex">\n\n</k-block>\n'
    )
    assert rendered.diagnostics == []


def test_sanitized_mode_keeps_entries_and_links() -> None:
    # Math-free records: KPress already serializes sanitized MathML differently.
    markdown = 'A [vertex](term:vertex).\n\n<k-block kind="glossary" group="orders">\n\n</k-block>\n\n<k-block kind="term" ref="vertex">\n\n</k-block>\n'
    trusted = _render(markdown)
    sanitized = render_fragment(
        _doc(markdown, trust_mode="sanitized"),
        RenderOptions(modules=(DefinitionsModule(definitions=_defs()),)),
    )
    assert _body(sanitized.html) == _body(trusted.html)


def test_previews_emit_one_sanitized_pool_and_select_the_behavior() -> None:
    markdown = (
        "A [DAG](term:directed-acyclic-graph), again [DAG](term:directed-acyclic-graph), "
        "and [vertex](term:vertex).\n"
    )
    rendered = render_fragment(
        _doc(markdown, trust_mode="sanitized"),
        RenderOptions(
            modules=(
                DefinitionsModule(
                    definitions=_defs(), glossary_href="glossary.html", previews=True
                ),
            )
        ),
    )
    html = rendered.html
    assert html.count("<template") == 1
    pool = html[html.index("<template") :]
    assert pool.count("data-kpress-term-preview=") == 2
    assert 'data-kpress-term-href="glossary.html#term-vertex"' in pool
    assert " id=" not in pool
    assert 'data-kpress-no-tooltip=""' in html
    assert _module_assets(rendered) == [
        "modules/definitions/definitions.css",
        "modules/definitions/preview.js",
    ]
    module_paths = {asset.path for asset in rendered.assets.assets}
    assert {"js/runtime.js", "js/overlay.js", "js/viewport.js"} <= module_paths
    preview = next(a for a in rendered.assets.assets if a.path == "modules/definitions/preview.js")
    assert preview.entry_point
    assert preview.loading == "module"


@pytest.mark.parametrize("trust_mode", ["trusted", "sanitized"])
def test_preview_term_links_resolve_to_local_and_glossary_entries(trust_mode: TrustMode) -> None:
    definitions = _defs()
    dag, vertex, order = definitions.entries
    dag = replace(
        dag,
        short_definition="See [](term:vertex) and [order](term:topological-order).",
    )
    rendered = render_fragment(
        _doc(
            'A [DAG](term:directed-acyclic-graph).\n\n<k-block kind="term" ref="vertex">\n\n</k-block>\n',
            trust_mode=trust_mode,
        ),
        RenderOptions(
            modules=(
                DefinitionsModule(
                    definitions=replace(definitions, entries=(dag, vertex, order)),
                    glossary_href="glossary.html",
                    previews=True,
                ),
            )
        ),
    )
    pool = rendered.html[rendered.html.index("<template") :]
    assert 'href="#term-vertex"' in pool
    assert ">vertex</a>" in pool
    assert 'href="glossary.html#term-topological-order"' in pool
    assert ">order</a>" in pool
    assert pool.count("data-kpress-term-preview=") == 1
    assert rendered.diagnostics == []


def test_math_only_in_a_preview_selects_math_assets() -> None:
    rendered = render_fragment(
        _doc("A [DAG](term:directed-acyclic-graph).\n"),
        RenderOptions(
            modules=(DefinitionsModule(definitions=_defs(), glossary_href="g.html", previews=True),)
        ),
    )
    assert rendered.has_math


def test_previews_off_or_entries_only_select_no_script() -> None:
    entries_only = render_fragment(
        _doc('<k-block kind="term" ref="vertex">\n\n</k-block>\n'),
        RenderOptions(modules=(DefinitionsModule(definitions=_defs(), previews=True),)),
    )
    assert _module_assets(entries_only) == ["modules/definitions/definitions.css"]
    assert "<template" not in entries_only.html
    links_no_previews = _render("A [](term:vertex).\n", glossary_href="g.html")
    assert _module_assets(links_no_previews) == ["modules/definitions/definitions.css"]
    assert "data-kpress-no-tooltip" not in links_no_previews.html


@pytest.mark.parametrize("mode", ["hosted", "linked", "hashed"])
def test_hashed_preview_gets_import_map_entries(mode: AssetMode) -> None:
    page = render_page(
        _doc("A [](term:vertex).\n"),
        RenderOptions(
            asset_mode=mode,
            modules=(
                DefinitionsModule(definitions=_defs(), glossary_href="g.html", previews=True),
            ),
        ),
    )
    head = page.html[: page.html.index("</head>")]
    assert re.search(
        r'<script type="module" src="[^"]*modules/definitions/preview[.0-9a-f]*\.js">', head
    )
    if mode == "hashed":
        found = re.search(r'<script type="importmap">(.*?)</script>', head)
        assert found is not None
        import_map = json.loads(found.group(1))
        keys = set(import_map["imports"])
        assert any(key.endswith("/js/runtime.js") for key in keys)
        assert any(key.endswith("/js/overlay.js") for key in keys)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"anchor_prefix": "Term_"}, "anchor_prefix"),
        ({"heading_level": 1}, "heading_level"),
        ({"glossary_href": "javascript:alert(1)"}, "glossary_href"),
        ({"glossary_href": "glossary.html#x"}, "glossary_href"),
        ({"glossary_href": "//evil.example/g.html"}, "glossary_href"),
        ({"glossary_href": "https://[::1"}, "glossary_href"),
        ({"glossary_href": "https://glossary.example:invalid/terms"}, "glossary_href"),
        ({"glossary_href": "https://:443/terms"}, "glossary_href"),
        ({"glossary_href": "docs\\glossary.html"}, "glossary_href"),
        ({"glossary_href": "glossary\u200b.html"}, "glossary_href"),
    ],
)
def test_module_option_validation(kwargs: dict[str, object], message: str) -> None:
    with pytest.raises(KPressInvalidRequestError, match=message):
        DefinitionsModule(definitions=_defs(), **kwargs)  # type: ignore[arg-type]


def _write_records(path: Path, records: object = RECORDS) -> Path:
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_config_factory_loads_and_checks_the_file(tmp_path: Path) -> None:
    _write_records(tmp_path / "glossary.json")
    (module,) = modules_from_config(
        {
            "definitions": {
                "file": "glossary.json",
                "glossary_href": "glossary.html",
                "previews": True,
            }
        },
        base_dir=tmp_path,
    )
    assert isinstance(module, DefinitionsModule)
    assert module.previews
    assert module.definitions.by_id()["vertex"].term == "vertex"


def test_config_factory_fails_the_build_on_checker_errors(tmp_path: Path) -> None:
    broken = json.loads(json.dumps(RECORDS))
    broken["entries"][1]["short_definition"] = "A vertex is a point."  # missing bold
    _write_records(tmp_path / "glossary.json", broken)
    with pytest.raises(KPressPublishError, match="failed its check"):
        definitions_module_from_config({"file": "glossary.json"}, base_dir=tmp_path)


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({}, "must name the definitions JSON"),
        ({"file": "g.json", "colour": 1}, "Unknown format.modules.definitions keys"),
        ({"file": "g.json", "previews": "yes"}, "previews must be a boolean"),
        ({"file": "g.json", "heading_level": "3"}, "heading_level must be an integer"),
        ({"file": "g.json", "glossary_href": 3}, "glossary_href must be a string"),
        ({"file": "g.json", "glossary_href": "https://[::1"}, "Invalid glossary_href"),
    ],
)
def test_config_factory_rejects_invalid_settings(
    tmp_path: Path, settings: dict[str, object], message: str
) -> None:
    _write_records(tmp_path / "g.json")
    with pytest.raises(KPressPublishError, match=message):
        definitions_module_from_config(settings, base_dir=tmp_path)


def test_mixed_site_ships_definitions_assets_only_where_used(tmp_path: Path) -> None:
    def site(root: Path, *, modules: bool) -> Path:
        (root / "content").mkdir(parents=True)
        _write_records(root / "glossary.json")
        (root / "content" / "plain.md").write_text("# Plain\n\nNothing here.\n", encoding="utf-8")
        (root / "content" / "glossary.md").write_text(
            '# Glossary\n\n<k-block kind="glossary">\n\n</k-block>\n', encoding="utf-8"
        )
        (root / "content" / "uses.md").write_text(
            "# Uses\n\nA [DAG](term:directed-acyclic-graph).\n", encoding="utf-8"
        )
        modules_yaml = (
            "format:\n  modules:\n    definitions:\n      file: glossary.json\n"
            "      glossary_href: glossary.html\n      previews: true\n"
            if modules
            else ""
        )
        (root / "kpress.yml").write_text(
            "sources:\n  - path: content\npublish:\n  output_dir: public\n  asset_mode: hashed\n"
            + modules_yaml,
            encoding="utf-8",
        )
        build_site(load_config(root / "kpress.yml"))
        return root / "public"

    baseline = site(tmp_path / "baseline", modules=False)
    enabled = site(tmp_path / "enabled", modules=True)
    assert (enabled / "plain.html").read_bytes() == (baseline / "plain.html").read_bytes()
    glossary = (enabled / "glossary.html").read_text(encoding="utf-8")
    uses = (enabled / "uses.html").read_text(encoding="utf-8")
    assert "modules/definitions/definitions" in glossary
    # Related links inside entries are term links too, so a glossary page previews them.
    assert "data-kpress-term-previews" in glossary
    assert 'href="glossary.html#term-directed-acyclic-graph"' in uses
    assert "modules/definitions/preview" in uses
    assert "data-kpress-term-previews" in uses


def test_preview_ids_limit_previews_to_selected_records() -> None:
    rendered = _render(
        "A [DAG](term:directed-acyclic-graph) and a [](term:vertex).\n",
        glossary_href="g.html",
        previews=True,
        preview_ids=frozenset({"vertex"}),
    )
    pool = rendered.html[rendered.html.index("<template") :]
    assert 'data-kpress-term-preview="vertex"' in pool
    assert "directed-acyclic-graph" not in pool
    dag = re.search(r'<a [^>]*data-kpress-term="directed-acyclic-graph"[^>]*>', rendered.html)
    assert dag is not None
    assert "data-kpress-no-tooltip" not in dag.group(0)


def test_from_file_loads_and_checks_records(tmp_path: Path) -> None:
    from kpress.definitions import KPressDefinitionsError

    good = _write_records(tmp_path / "good.json")
    module = DefinitionsModule.from_file(str(good), glossary_href="g.html")
    assert module.glossary_href == "g.html"
    assert set(module.definitions.by_id()) == {
        "directed-acyclic-graph",
        "vertex",
        "topological-order",
    }
    broken = json.loads(json.dumps(RECORDS))
    broken["entries"][1]["short_definition"] = "A vertex is a point."
    bad = _write_records(tmp_path / "bad.json", broken)
    with pytest.raises(KPressDefinitionsError) as caught:
        DefinitionsModule.from_file(bad)
    assert [d.code for d in caught.value.diagnostics] == ["emphasis-missing"]
    assert DefinitionsModule.from_file(bad, check=False).definitions.by_id()["vertex"]


def test_config_factory_reports_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(KPressPublishError, match="Cannot read definitions file"):
        definitions_module_from_config({"file": "missing.json"}, base_dir=tmp_path)


def test_a_record_can_name_its_own_teaching_link() -> None:
    records = json.loads(json.dumps(RECORDS))
    records["entries"][0]["teaching_label"] = "See this in Paper 2"
    module = DefinitionsModule(definitions=parse_definitions(records))
    html = render_fragment(
        _doc('<k-block kind="term" ref="directed-acyclic-graph">\n\n</k-block>\n'),
        RenderOptions(modules=(module,)),
    ).html
    assert '<a href="graphs.html#dependencies">See this in Paper 2</a>' in html
