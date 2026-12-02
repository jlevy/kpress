"""Behavior of the opt-in devices module (kpress.devices)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from kpress.devices import DEFAULT_DEVICE_KINDS, DeviceKind, DevicesModule, device_markdown
from kpress.devices.module import devices_module_from_config
from kpress.errors import KPressInvalidRequestError, KPressPublishError
from kpress.format import DocumentInput, RenderOptions, render_fragment, render_page
from kpress.format.model import (
    AssetMode,
    AssetPolicy,
    RenderedDocument,
    RenderedPage,
    TrustMode,
)
from kpress.format.modules import modules_from_config

DEVICES = (DevicesModule(),)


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


ORDINARY = """# Ordinary

A paragraph with a [link](#ordinary), `::: device tip` in code, and math $x$.

```markdown
::: device warning
Literal fence in a code block.
:::
```

<div data-kpress-device="tip" data-kpress-device-icon="lightbulb">Raw HTML marker.</div>

- A list[^1]

[^1]: A note.
"""


@pytest.mark.parametrize("trust_mode", ["trusted", "sanitized"])
@pytest.mark.parametrize("policy", ["auto", "all", "none"])
def test_enabled_but_unused_module_changes_nothing(
    trust_mode: TrustMode, policy: AssetPolicy
) -> None:
    """A document that never opens a device is byte-identical with the module enabled."""

    document = _doc(ORDINARY, trust_mode=trust_mode)
    baseline = render_page(document, RenderOptions(asset_mode="linked", asset_policy=policy))
    enabled = render_page(
        document, RenderOptions(asset_mode="linked", asset_policy=policy, modules=DEVICES)
    )
    assert enabled.html == baseline.html
    assert enabled.assets == baseline.assets
    assert enabled.diagnostics == baseline.diagnostics


def test_literal_markers_never_select_device_assets() -> None:
    rendered = render_fragment(_doc(ORDINARY), RenderOptions(modules=DEVICES))
    assert _module_assets(rendered) == []
    assert 'class="kpress-device' not in rendered.html


def test_device_renders_labeled_block_in_reading_order() -> None:
    markdown = "# Doc\n\nBefore.\n\n::: device warning\nMind the *gap*.\n:::\n\nAfter.\n"
    body = _body(render_fragment(_doc(markdown), RenderOptions(modules=DEVICES)).html)
    assert (
        '<div class="kpress-device" data-kpress-device="warning" '
        'data-kpress-device-tone="amber" data-kpress-device-icon="triangle-alert">\n'
        '<p class="kpress-device-label"><span class="kpress-device-kind">Warning</span></p>\n'
        '<div class="kpress-device-body">\n'
        "<p>Mind the <em>gap</em>.</p>\n"
        "</div>\n</div>"
    ) in body
    assert body.index("Before.") < body.index("Mind the") < body.index("After.")


def test_a_title_follows_the_kind_label_instead_of_replacing_it() -> None:
    markdown = "::: device worked-example One ciphertext, two messages\nBody.\n:::\n"
    body = _body(render_fragment(_doc(markdown), RenderOptions(modules=DEVICES)).html)
    assert (
        '<p class="kpress-device-label"><span class="kpress-device-kind">Worked example</span>'
        '<span class="kpress-device-separator">: </span>'
        '<span class="kpress-device-title">One ciphertext, two messages</span></p>'
    ) in body


def test_supplementary_kinds_render_as_aside_and_titles_are_inline_markdown() -> None:
    markdown = "::: device tip A *faster* path with $x^2$\nCache it.\n:::\n"
    rendered = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    body = _body(rendered.html)
    assert '<aside class="kpress-device" data-kpress-device="tip"' in body
    label = re.search(r'<p class="kpress-device-label">(.*?)</p>', body, re.DOTALL)
    assert label is not None
    assert "A <em>faster</em> path with" in label.group(1)
    assert "kpress-math" in label.group(1)
    assert rendered.has_math
    # The label is not a heading and adds no TOC entry.
    assert rendered.toc == []


def test_label_title_does_not_duplicate_the_footnote_list() -> None:
    markdown = "::: device note A title\nBody.[^1]\n:::\n\n[^1]: The note.\n"
    body = _body(render_fragment(_doc(markdown), RenderOptions(modules=DEVICES)).html)
    assert body.count("kpress-footnotes") == 1
    assert 'href="#fn-1"' in body


def test_body_keeps_nested_markdown_features() -> None:
    markdown = (
        "::: device example\n"
        "A [link](https://example.org), math $a+b$, and a note.[^n]\n\n"
        "```python\nprint(1)\n```\n\n"
        "> A quotation.\n\n"
        "## A heading inside\n"
        ":::\n\n[^n]: Footnote.\n"
    )
    rendered = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    body = _body(rendered.html)
    assert 'href="https://example.org"' in body
    assert "kpress-code" in body
    assert "<blockquote>" in body
    assert '<h2 id="a-heading-inside">' in body
    assert [entry.title for entry in rendered.toc] == ["A heading inside"]


def test_anchor_and_author_classes_from_attribute_line() -> None:
    markdown = "{#faster-path .wide}\n::: device tip\nBody.\n:::\n\n[Jump](#faster-path)\n"
    rendered = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    assert '<aside class="kpress-device wide" id="faster-path"' in rendered.html
    assert not [d for d in rendered.diagnostics if d["type"] == "broken_anchor"]


def test_nested_devices_need_a_longer_outer_fence() -> None:
    markdown = "::::: device warning\n::: device note\nInner.\n:::\nOuter.\n:::::\n"
    body = _body(render_fragment(_doc(markdown), RenderOptions(modules=DEVICES)).html)
    outer = body.index('data-kpress-device="warning"')
    inner = body.index('data-kpress-device="note"')
    assert outer < inner < body.index("Inner.") < body.index("</aside>") < body.index("Outer.")
    assert body.count("</aside>") == 1


def test_unknown_and_invalid_kinds_keep_content_and_report_lines() -> None:
    markdown = "::: device mystery A label\nKept.\n:::\n\n::: device\nAlso kept.\n:::\n"
    rendered = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    body = _body(rendered.html)
    assert "Kept." in body
    assert "Also kept." in body
    assert (
        '<p class="kpress-device-label"><span class="kpress-device-kind">Mystery</span>'
        '<span class="kpress-device-separator">: </span>'
        '<span class="kpress-device-title">A label</span></p>'
    ) in body
    assert "data-kpress-device-icon" not in body
    found = {(d["type"], d.get("location")) for d in rendered.diagnostics}
    assert ("unknown_device_kind", "line 1") in found
    assert ("invalid_device", "line 5") in found


def test_sanitized_mode_keeps_device_markup() -> None:
    markdown = "::: device danger Hot *surface*\nDo not touch.\n:::\n"
    trusted = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    sanitized = render_fragment(
        _doc(markdown, trust_mode="sanitized"), RenderOptions(modules=DEVICES)
    )
    assert _body(sanitized.html) == _body(trusted.html)
    assert not [d for d in sanitized.diagnostics if d["type"] == "html_sanitized"]


def test_icons_off_drops_icon_markup_and_stylesheet() -> None:
    markdown = "::: device tip\nBody.\n:::\n"
    with_icons = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    without = render_fragment(_doc(markdown), RenderOptions(modules=(DevicesModule(icons=False),)))
    assert _module_assets(with_icons) == [
        "modules/devices/devices.css",
        "modules/devices/device-icons.css",
    ]
    assert _module_assets(without) == ["modules/devices/devices.css"]
    assert "data-kpress-device-icon" not in without.html


def test_host_kinds_replace_and_extend_the_catalog() -> None:
    module = DevicesModule(
        kinds=(
            DeviceKind(id="worked-example", label="Worked example", icon="flask-conical"),
            DeviceKind(id="note", label="Aside", tone="neutral", element="div"),
        )
    )
    markdown = "::: device worked-example\nA.\n:::\n\n::: device note\nB.\n:::\n"
    body = _body(render_fragment(_doc(markdown), RenderOptions(modules=(module,))).html)
    assert '<span class="kpress-device-kind">Worked example</span>' in body
    assert (
        '<div class="kpress-device" data-kpress-device="note" data-kpress-device-tone="neutral"'
        in body
    )
    assert "<aside" not in body


def test_host_can_limit_documents_to_its_own_kinds() -> None:
    module = DevicesModule(
        kinds=(DeviceKind(id="aside", label="Aside"),), include_default_kinds=False
    )
    assert set(module.resolved_kinds) == {"aside"}
    rendered = render_fragment(_doc("::: device tip\nX.\n:::\n"), RenderOptions(modules=(module,)))
    assert [d["type"] for d in rendered.diagnostics] == ["unknown_device_kind"]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"id": "Bad Id", "label": "x"}, "kebab-case"),
        ({"id": "ok", "label": " "}, "visible label"),
        ({"id": "ok", "label": "x", "icon": "rocket"}, "Unknown icon"),
        ({"id": "ok", "label": "x", "tone": "chartreuse"}, "Unknown tone"),
        ({"id": "ok", "label": "x", "element": "section"}, "Invalid element"),
    ],
)
def test_device_kind_validation(kwargs: dict[str, str], message: str) -> None:
    with pytest.raises(KPressInvalidRequestError, match=message):
        DeviceKind(**kwargs)  # type: ignore[arg-type]


def test_default_catalog_is_unique_and_covers_github_alert_names() -> None:
    ids = [kind.id for kind in DEFAULT_DEVICE_KINDS]
    assert len(ids) == len(set(ids))
    assert {"note", "tip", "important", "warning", "caution"} <= set(ids)
    assert all(kind.icon for kind in DEFAULT_DEVICE_KINDS)


def test_modules_must_have_distinct_ids() -> None:
    with pytest.raises(KPressInvalidRequestError, match="more than once"):
        RenderOptions(modules=(DevicesModule(), DevicesModule(icons=False)))


@pytest.mark.parametrize("mode", ["hosted", "linked", "hashed", "inline"])
def test_page_asset_tags_in_every_asset_mode(mode: AssetMode) -> None:
    page = render_page(
        _doc("::: device note\nX.\n:::\n"), RenderOptions(asset_mode=mode, modules=DEVICES)
    )
    head = page.html[: page.html.index("</head>")]
    if mode == "inline":
        assert 'data-kpress-asset="modules/devices/devices.css"' in head
        assert "--kpress-device-icon: url(&quot;data:" not in head
        assert '--kpress-device-icon: url("data:image/svg+xml,' in head
    else:
        assert re.search(r'href="[^"]*modules/devices/devices[.0-9a-f]*\.css"', head)
        assert re.search(r'href="[^"]*modules/devices/device-icons[.0-9a-f]*\.css"', head)


def test_none_policy_keeps_static_markup_without_assets() -> None:
    rendered = render_fragment(
        _doc("::: device note\nX.\n:::\n"), RenderOptions(asset_policy="none", modules=DEVICES)
    )
    assert rendered.assets.assets == []
    assert 'class="kpress-device"' in rendered.html


def test_all_policy_adds_device_assets_only_to_a_using_document() -> None:
    options = RenderOptions(asset_policy="all", modules=DEVICES)
    using = render_fragment(_doc("::: device note\nX.\n:::\n"), options)
    plain = render_fragment(_doc("# Plain\n"), options)
    assert "modules/devices/devices.css" in _module_assets(using)
    assert _module_assets(plain) == []


def test_device_markdown_round_trips_through_the_renderer() -> None:
    inner = device_markdown("note", "Inner body.")
    outer = device_markdown("warning", f"Lead.\n\n{inner}", title="Mind **this**", anchor="mind")
    assert outer.startswith("{#mind}\n:::: device warning Mind **this**\n")
    assert outer.rstrip().endswith("::::")
    body = _body(render_fragment(_doc(outer), RenderOptions(modules=DEVICES)).html)
    assert body.index('data-kpress-device="warning"') < body.index('data-kpress-device="note"')
    assert 'id="mind"' in body
    with pytest.raises(ValueError, match="single line"):
        device_markdown("note", "x", title="two\nlines")
    with pytest.raises(ValueError, match="kebab-case"):
        device_markdown("Not A Kind", "x")


def test_config_factory_builds_module_from_yaml_settings() -> None:
    (module,) = modules_from_config(
        {
            "devices": {
                "icons": False,
                "kinds": {"worked-example": {"label": "Worked example", "tone": "purple"}},
            }
        }
    )
    assert isinstance(module, DevicesModule)
    assert module.icons is False
    assert module.resolved_kinds["worked-example"].tone == "purple"
    assert modules_from_config({"devices": True})[0] == DevicesModule()
    assert modules_from_config({"devices": "off"}) == ()
    assert modules_from_config(None) == ()


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ({"gadgets": True}, "Unknown format.modules entry"),
        (["devices"], "expected a mapping"),
        ({"devices": 3}, "Invalid format.modules.devices"),
        ({"devices": {"colour": "red"}}, "Unknown format.modules.devices keys"),
        ({"devices": {"icons": "yes"}}, "must be booleans"),
        ({"devices": {"kinds": {"x": {"label": "X", "icon": "rocket"}}}}, "Unknown icon"),
        ({"devices": {"kinds": {"x": {"label": "X", "shape": "round"}}}}, "Unknown keys"),
    ],
)
def test_config_factory_rejects_invalid_settings(value: object, message: str) -> None:
    with pytest.raises(KPressPublishError, match=message):
        modules_from_config(value)


def test_devices_factory_ignores_base_dir() -> None:
    assert devices_module_from_config({}, base_dir=Path(".")) == DevicesModule()


def test_host_data_attributes_ride_through_but_module_names_are_reserved() -> None:
    markdown = (
        '{data-st-fold="-" data-st-source-kind=faq data-kpress-device-icon=skull onclick=x}\n'
        "::: device question\nBody.\n:::\n"
    )
    body = _body(render_fragment(_doc(markdown), RenderOptions(modules=DEVICES)).html)
    assert 'data-st-fold="-"' in body
    assert 'data-st-source-kind="faq"' in body
    assert 'data-kpress-device-icon="circle-question-mark"' in body
    assert "skull" not in body
    assert "onclick" not in body


def test_authored_heading_ids_are_kept_and_reserved() -> None:
    from markdown_it.token import Token

    from kpress.format.markdown import (
        HEADING_ID_META,
        _add_heading_ids,  # pyright: ignore[reportPrivateUsage]
    )

    tokens: list[Token] = []
    for text, authored in (("Vertex", None), ("Vertex", "vertex"), ("Edge", None)):
        opener = Token("heading_open", "h2", 1)
        if authored:
            opener.meta[HEADING_ID_META] = authored
        inline = Token("inline", "", 0)
        child = Token("text", "", 0)
        child.content = text
        inline.children = [child]
        tokens.extend([opener, inline, Token("heading_close", "h2", -1)])
    assert [heading.id for heading in _add_heading_ids(tokens)] == ["vertex-1", "vertex", "edge"]


def test_sanitized_host_data_attributes_survive_when_also_declared_extra() -> None:
    """A host may declare its data-* names as extra attributes for its own custom tags;
    that must not strip the same names from device elements in sanitized mode."""

    markdown = '{data-st-fold="-"}\n::: device question\nBody.\n:::\n\n<k-block data-st-fold="+">x</k-block>\n'
    rendered = render_fragment(
        _doc(markdown, trust_mode="sanitized"),
        RenderOptions(modules=DEVICES, extra_tags=("k-block",), extra_attributes=("data-st-fold",)),
    )
    body = _body(rendered.html)
    assert '<aside class="kpress-device" data-kpress-device="question"' in body
    assert 'data-st-fold="-"' in body
    assert '<k-block data-st-fold="+">' in body


def test_device_markdown_builds_a_safe_attribute_line() -> None:
    from kpress.devices import device_attribute_line

    text = device_markdown(
        "question",
        "Body.",
        anchor="faq",
        classes=("wide",),
        attrs={"data-st-fold": "-", "data-st-metadata": "red | big & bold <b>"},
    )
    assert text.startswith(
        '{#faq .wide data-st-fold="-" data-st-metadata="red | big & bold <b>"}\n'
    )
    rendered = render_fragment(_doc(text, trust_mode="sanitized"), RenderOptions(modules=DEVICES))
    assert 'id="faq"' in rendered.html
    assert 'data-st-metadata="red | big &amp; bold &lt;b&gt;"' in rendered.html
    assert rendered.diagnostics == []
    assert device_attribute_line() == ""
    for bad in ('say "hi"', "a{b}", "back\\slash", "two\nlines"):
        with pytest.raises(ValueError, match="cannot be carried"):
            device_attribute_line(attrs={"data-x": bad})
    with pytest.raises(ValueError, match="outside data-kpress"):
        device_attribute_line(attrs={"data-kpress-device": "x"})
    with pytest.raises(ValueError, match="Invalid device anchor"):
        device_attribute_line(anchor="has space")


@pytest.mark.parametrize("gap", ["\n", "\n\n"])
def test_unparsed_attribute_line_before_a_device_is_reported(gap: str) -> None:
    markdown = '{data-x="a"b"}' + gap + "::: device note\n\nBody.\n\n:::\n"
    rendered = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    assert [(d["type"], d.get("location")) for d in rendered.diagnostics] == [
        ("invalid_device_attributes", "line 1")
    ]


def test_attribute_line_may_sit_one_blank_line_above_the_fence() -> None:
    markdown = "{#key-rotation}\n\n::: device important\n\nBody.\n\n:::\n"
    rendered = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    assert 'id="key-rotation"' in rendered.html
    assert rendered.diagnostics == []


def test_device_blocks_lists_rendered_devices_only() -> None:
    from kpress.devices import DeviceBlock, device_blocks

    markdown = (
        "```markdown\n::: device tip\nIn code.\n:::\n```\n\n"
        "::::: device warning Outer title\n::: device note\nInner.\n:::\n:::::\n\n"
        "::: tabs\n::: tab One\nx\n:::\n:::\n"
    )
    assert device_blocks(markdown) == [
        DeviceBlock(kind="warning", title="Outer title", start_line=6, end_line=11, depth=0),
        DeviceBlock(kind="note", title="", start_line=7, end_line=10, depth=1),
    ]


def test_fold_markers_mark_the_device_and_select_the_fold_script() -> None:
    markdown = (
        "::: device note- Closed details\n\nHidden until opened.\n\n:::\n\n"
        "::: device tip+\n\nOpen at first.\n\n:::\n"
    )
    rendered = render_fragment(_doc(markdown), RenderOptions(modules=DEVICES))
    body = _body(rendered.html)
    assert 'data-kpress-device="note" data-kpress-device-tone="blue"' in body
    assert 'data-kpress-device-fold="closed"' in body
    assert 'data-kpress-device-fold="open"' in body
    # The server renders every body expanded; the script folds it.
    assert "hidden" not in body
    assert "Hidden until opened." in body
    assert "modules/devices/fold.js" in _module_assets(rendered)
    fold = next(a for a in rendered.assets.assets if a.path == "modules/devices/fold.js")
    assert fold.entry_point
    assert any(a.path == "js/runtime.js" for a in rendered.assets.assets)
    assert rendered.diagnostics == []


def test_unfolded_devices_select_no_script() -> None:
    rendered = render_fragment(
        _doc("::: device note\n\nBody.\n\n:::\n"), RenderOptions(modules=DEVICES)
    )
    assert all(not a.path.endswith(".js") for a in rendered.assets.assets)


def test_inline_devices_carry_kind_tone_icon_and_a_hidden_label() -> None:
    markdown = "- [**A faster path** with a [link](https://example.org)]{device=tip} and more\n- plain item\n"
    rendered = render_fragment(
        _doc(markdown, trust_mode="sanitized"), RenderOptions(modules=DEVICES)
    )
    body = _body(rendered.html)
    assert (
        '<span class="kpress-device-inline" data-kpress-device="tip" '
        'data-kpress-device-tone="green" data-kpress-device-icon="lightbulb">'
        '<span class="kpress-device-inline-kind">Tip: </span><strong>A faster path</strong>'
    ) in body
    assert 'href="https://example.org"' in body
    assert "<li>plain item</li>" in body
    assert _module_assets(rendered) == [
        "modules/devices/devices.css",
        "modules/devices/device-icons.css",
    ]


def test_inline_device_with_unknown_kind_keeps_plain_text() -> None:
    rendered = render_fragment(
        _doc("A [note]{device=nope} here.\n"), RenderOptions(modules=DEVICES)
    )
    body = _body(rendered.html)
    assert "<span>note</span>" in body
    assert [d["type"] for d in rendered.diagnostics] == ["unknown_device_kind"]
    assert _module_assets(rendered) == []


def test_inline_devices_keep_catalog_attributes_and_respect_icon_policy() -> None:
    markdown = (
        "[Do this]{device=tip .wide data-source=portable DATA-KPRESS-DEVICE=warning "
        "data-kpress-device-tone=red data-kpress-device-icon=skull}"
    )
    rendered = render_fragment(
        _doc(markdown, trust_mode="sanitized"),
        RenderOptions(modules=(DevicesModule(icons=False),)),
    )
    body = _body(rendered.html)

    assert 'class="kpress-device-inline wide"' in body
    assert 'data-source="portable"' in body
    assert 'data-kpress-device="tip"' in body
    assert 'data-kpress-device-tone="green"' in body
    assert 'data-kpress-device="warning"' not in body
    assert "data-kpress-device-icon" not in body
    assert _module_assets(rendered) == ["modules/devices/devices.css"]


def test_plain_attribute_spans_are_not_devices() -> None:
    document = _doc("A [span]{.wide} here.\n")
    baseline = render_fragment(document, RenderOptions())
    enabled = render_fragment(document, RenderOptions(modules=DEVICES))
    assert enabled.html == baseline.html
    assert enabled.assets == baseline.assets
