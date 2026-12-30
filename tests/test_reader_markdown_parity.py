from __future__ import annotations

from textwrap import dedent

import pytest
from markdown_it import MarkdownIt

from kpress.format import DocumentInput, RenderOptions, TrustMode, parse_markdown, render_page
from kpress.format.markdown import _markdown_it  # pyright: ignore[reportPrivateUsage]

_OPEN_BOX = '<input class="task-list-item-checkbox" disabled="disabled" type="checkbox">'
_TICKED_BOX = (
    '<input class="task-list-item-checkbox" checked="checked" disabled="disabled" type="checkbox">'
)


def test_gfm_markdown_document_tree_covers_nested_blocks_and_inline_features() -> None:
    tree = parse_markdown(
        dedent(
            """
            # Repeated

            ## Repeated

            > Quoted **strong** text

            1. Parent
               1. Child

            - [x] Done
            - [ ] Todo

            Visit <https://example.com> and ~~remove this~~.

            ![Chart](assets/chart.png)
            """
        ).strip(),
        title="Reader parity",
    )

    assert [heading.id for heading in tree.headings] == ["repeated", "repeated-1"]
    assert "<blockquote>\n<p>Quoted <strong>strong</strong> text</p>\n</blockquote>" in tree.html
    assert "<ol>" in tree.html
    assert "kpress-task" in tree.html
    assert 'type="checkbox"' in tree.html
    assert 'checked="checked"' in tree.html
    assert 'disabled="disabled"' in tree.html
    assert (
        '<a href="https://example.com" target="_blank" '
        'rel="noopener noreferrer">https://example.com</a>'
    ) in tree.html
    assert "<s>remove this</s>" in tree.html
    assert (
        '<figure class="kpress-figure" data-kpress-figure="image">\n'
        '<img src="assets/chart.png" alt="Chart" class="kpress-image" '
        'data-kpress-image="true" loading="lazy">\n'
        "</figure>"
    ) in tree.html


def test_standalone_markdown_images_render_as_figures_with_captions() -> None:
    tree = parse_markdown(
        dedent(
            """
            ![Revenue chart](assets/revenue.png "Quarterly revenue")

            Inline image ![Sparkline](assets/spark.png "Sparkline") stays inline.

            <figure id="raw"><img src="assets/raw.png"><figcaption>Raw caption</figcaption></figure>
            """
        ).strip(),
        title="Images",
    )

    assert (
        '<figure class="kpress-figure" data-kpress-figure="image">\n'
        '<img src="assets/revenue.png" alt="Revenue chart" class="kpress-image" '
        'data-kpress-image="true" loading="lazy">\n'
        '<figcaption class="kpress-figcaption">Quarterly revenue</figcaption>\n'
        "</figure>"
    ) in tree.html
    assert (
        'Inline image <img src="assets/spark.png" alt="Sparkline" title="Sparkline" '
        'class="kpress-image" data-kpress-image="true" loading="lazy"> stays inline.'
    ) in tree.html
    assert (
        '<figure id="raw" class="kpress-figure"><img src="assets/raw.png" '
        'class="kpress-image" data-kpress-image="true" loading="lazy">'
        '<figcaption class="kpress-figcaption">Raw caption</figcaption></figure>'
    ) in tree.html


def test_semantic_component_authoring_generates_kash_and_textpress_classes() -> None:
    tree = parse_markdown(
        dedent(
            """
            [Important]{.highlight} [Filing]{.citation}

            {.subtitle}
            A compact subtitle.

            {.debug}
            Parser hint.

            ::: hero
            # Hero Title
            :::

            :::: key-claims
            ::: claim
            First claim.
            :::
            ::::

            ::: summary
            Short summary.
            :::

            ::: concepts
            - Alpha
            - Beta
            :::

            :::: annotated-para
            ::: para-caption
            Caption.
            :::
            ::: para
            Body paragraph.
            :::
            ::::

            ![Frame](assets/frame.jpg){.frame-capture}

            {.shaded-text}
            ::: boxed-text
            Boxed copy.
            :::

            ::: centered-headers
            ## Centered
            :::

            ::: justify
            Paragraph text.
            :::

            {.kpress-long-list}
            1. First long-list item
            2. Second long-list item

            :::: video-gallery
            ::: video-item
            <iframe src="https://www.youtube.com/embed/demo" title="Demo"></iframe>
            :::
            ::::
            """
        ).strip(),
        title="Semantic",
    )

    for expected in [
        '<span class="highlight">Important</span>',
        '<span class="citation">Filing</span>',
        '<p class="subtitle">A compact subtitle.</p>',
        '<p class="debug">Parser hint.</p>',
        '<div class="hero">',
        '<div class="key-claims">',
        '<div class="claim">',
        '<div class="summary">',
        '<div class="concepts">',
        '<div class="annotated-para">',
        '<div class="para-caption">',
        '<div class="para">',
        'class="frame-capture kpress-image"',
        '<div class="shaded-text boxed-text">',
        '<div class="centered-headers">',
        '<div class="justify">',
        '<ol class="kpress-long-list">',
        '<div class="video-gallery">',
        '<div class="video-item">',
    ]:
        assert expected in tree.html
    assert ":::" not in tree.html


def test_youtube_iframes_render_as_no_network_video_placeholders() -> None:
    tree = parse_markdown(
        '<iframe src="https://www.youtube.com/embed/demo?start=12" title="Demo video"></iframe>',
        title="Video",
        trust_mode="sanitized",
    )

    assert "https://www.youtube.com" not in tree.html
    assert "<iframe" not in tree.html
    assert (
        '<button type="button" class="kpress-video-placeholder" '
        'data-kpress-video-id="demo" data-kpress-video-start="12" '
        'data-kpress-video-title="Demo video" aria-label="Open video: Demo video">'
    ) in tree.html
    assert (
        '<span class="kpress-video-placeholder-action" aria-hidden="true">Play</span>' in tree.html
    )
    assert '<span class="kpress-video-placeholder-title">Demo video</span>' in tree.html


def test_heading_metadata_uses_plain_text_and_toc_skips_single_leading_h1() -> None:
    tree = parse_markdown(
        dedent(
            """
            # **Report** `Title`

            ## [Section](#details)

            ### Details
            """
        ).strip(),
        title="Headings",
    )

    assert [(item.level, item.title, item.id) for item in tree.headings] == [
        (1, "Report Title", "report-title"),
        (2, "Section", "section"),
        (3, "Details", "details"),
    ]
    assert [(item.title, item.href) for item in tree.toc] == [
        ("Section", "#section"),
        ("Details", "#details"),
    ]


def test_heading_ids_use_visible_text_and_github_slugger_semantics() -> None:
    tree = parse_markdown(
        dedent(
            """
            ## Figma's Share Price

            ## S&P 500

            ## Café Notes

            ## Summary

            ## Summary

            ## 😄 emoji

            ## Привет 世界

            ## &#x20;a&#x20;

            ## !!!

            ## <em>Raw HTML</em>
            """
        ).strip(),
        title="GitHub anchors",
    )

    assert [(item.title, item.id) for item in tree.headings] == [
        ("Figma's Share Price", "figmas-share-price"),
        ("S&P 500", "sp-500"),
        ("Café Notes", "café-notes"),
        ("Summary", "summary"),
        ("Summary", "summary-1"),
        ("😄 emoji", "-emoji"),
        ("Привет 世界", "привет-世界"),
        (" a ", "-a-"),
        ("!!!", ""),
        ("Raw HTML", "raw-html"),
    ]


def test_toc_normalizes_levels_when_top_levels_are_absent() -> None:
    # A document of only H3s (no H1/H2) should list flat at the TOC top level, not
    # indented three deep as if the missing H1/H2 ancestors existed. The rendered <h3>
    # tags are unchanged; this is a TOC-nesting concern only.
    tree = parse_markdown(
        dedent(
            """
            ### Finding Me

            ### Selected Work
            """
        ).strip(),
        title="Joshua Levy",
    )
    assert [(item.level, item.title) for item in tree.headings] == [
        (3, "Finding Me"),
        (3, "Selected Work"),
    ]
    assert [(item.level, item.title) for item in tree.toc] == [
        (1, "Finding Me"),
        (1, "Selected Work"),
    ]


def test_toc_promotes_headings_that_precede_their_ancestor_level() -> None:
    # An H3 that appears before the first H2 has no enclosing section, so it lists at
    # the TOC top level; H3s that sit inside an H2 still nest under it. Depth comes
    # from the heading's position in the tree (nearest preceding shallower heading),
    # not from a document-wide level rank, so an indented entry never precedes its
    # would-be ancestors.
    tree = parse_markdown(
        dedent(
            """
            ### Synopsis

            ## Chapter One

            ### Inside

            #### Deep

            ## Chapter Two
            """
        ).strip(),
        title="Doc",
    )
    assert [(item.level, item.title) for item in tree.toc] == [
        (1, "Synopsis"),
        (1, "Chapter One"),
        (2, "Inside"),
        (3, "Deep"),
        (1, "Chapter Two"),
    ]


def test_toc_compresses_an_interior_level_gap() -> None:
    # H2 then H4 with no H3 between: the H4 nests one level under the H2, not two.
    tree = parse_markdown(
        dedent(
            """
            ## Overview

            #### Detail
            """
        ).strip(),
        title="Doc",
    )
    assert [(item.level, item.title) for item in tree.toc] == [(1, "Overview"), (2, "Detail")]


def test_toc_preserves_relative_nesting_without_extra_indentation() -> None:
    # A gap-free hierarchy keeps its shape, and the shallowest shown heading sits at the
    # TOC top level (no leading indentation) — here H2/H3 map to TOC levels 1/2.
    tree = parse_markdown(
        dedent(
            """
            ## Section One

            ### Sub

            ## Section Two
            """
        ).strip(),
        title="Doc",
    )
    assert [(item.level, item.title) for item in tree.toc] == [
        (1, "Section One"),
        (2, "Sub"),
        (1, "Section Two"),
    ]


def test_internal_links_emit_diagnostics_for_missing_heading_targets_only() -> None:
    tree = parse_markdown(
        dedent(
            """
            ## Details

            [ok](#details)
            [missing](#missing-section)
            [top](#)
            [external](https://example.com)
            """
        ).strip(),
        title="Links",
    )

    broken = [item for item in tree.diagnostics if item.type == "broken_anchor"]
    assert [item.location for item in broken] == ["#missing-section"]
    assert "Internal link target '#missing-section' was not found." in broken[0].message


def test_loose_task_lists_keep_task_hooks_across_nested_paragraphs() -> None:
    tree = parse_markdown(
        dedent(
            """
            - [x] Done

              Extra paragraph.
            """
        ).strip(),
        title="Tasks",
    )

    assert '<li class="kpress-task task-list-item">' in tree.html
    assert '<input class="task-list-item-checkbox" checked="checked"' in tree.html
    assert "<p>Extra paragraph.</p>" in tree.html


@pytest.mark.parametrize("trust_mode", ["trusted", "sanitized"])
def test_task_boxes_render_their_state_in_every_trust_mode(trust_mode: TrustMode) -> None:
    tree = parse_markdown(
        "- [ ] Open\n- [x] Done\n",
        title="",
        trust_mode=trust_mode,
        diagrams="off",
        math="off",
    )

    assert tree.html == (
        '<ul class="contains-task-list">\n'
        f'<li class="kpress-task task-list-item">{_OPEN_BOX} Open</li>\n'
        f'<li class="kpress-task task-list-item">{_TICKED_BOX} Done</li>\n'
        "</ul>"
    )
    assert tree.diagnostics == []


_OPEN_ATTRS = {"class": "task-list-item-checkbox", "disabled": "disabled", "type": "checkbox"}
_TICKED_ATTRS = {
    "class": "task-list-item-checkbox",
    "checked": "checked",
    "disabled": "disabled",
    "type": "checkbox",
}


def test_task_box_is_a_kpress_token_that_carries_its_state() -> None:
    md = _markdown_it(trust_mode="trusted", diagrams="off", math="off")
    tokens = md.parse("- [ ] Open\n- [x] Done\n- [X] Also done\n")
    children = [child for token in tokens for child in token.children or ()]

    # No consumer of the token stream has to recognize the box by its HTML.
    assert [child for child in children if child.type == "html_inline"] == []
    boxes = [child for child in children if child.type == "kpress_task_checkbox"]
    assert [(box.tag, box.nesting, box.markup, box.meta) for box in boxes] == [
        ("input", 0, "[ ]", {"checked": False}),
        ("input", 0, "[x]", {"checked": True}),
        ("input", 0, "[X]", {"checked": True}),
    ]
    # In this order, so that markdown-it's own renderToken writes KPress's box.
    assert [list(box.attrItems()) for box in boxes] == [
        list(_OPEN_ATTRS.items()),
        list(_TICKED_ATTRS.items()),
        list(_TICKED_ATTRS.items()),
    ]
    assert [child.content for child in children if child.type == "text"] == [
        " Open",
        " Done",
        " Also done",
    ]
    # The marker leaves the inline token's source too, not only its text child.
    assert [token.content for token in tokens if token.type == "inline"] == [
        " Open",
        " Done",
        " Also done",
    ]
    # The item and list classes are on their tokens, which render them as they are.
    assert [token.attrGet("class") for token in tokens if token.type == "list_item_open"] == [
        "kpress-task task-list-item"
    ] * 3
    assert [t.attrGet("class") for t in tokens if t.type == "bullet_list_open"] == [
        "contains-task-list"
    ]


def test_task_classes_kpress_adds_are_recorded_apart_from_the_authors() -> None:
    md = _markdown_it(trust_mode="trusted", diagrams="off", math="off")
    source = (
        "{.checklist}\n- [ ] Open\n- Plain\n\n"
        "Between.\n\n"
        "{.contains-task-list .steps}\n1. [x] Done\n"
    )
    tokens = md.parse(source)
    opens = [
        (token.type, token.attrGet("class"), token.meta.get("kpress_classes"))
        for token in tokens
        if token.type in {"bullet_list_open", "ordered_list_open", "list_item_open"}
    ]

    # The author's classes come first; KPress records only what it appended, so a
    # class the author already gave is the author's.
    assert opens == [
        ("bullet_list_open", "checklist contains-task-list", ["contains-task-list"]),
        ("list_item_open", "kpress-task task-list-item", ["kpress-task", "task-list-item"]),
        ("list_item_open", None, None),
        ("ordered_list_open", "contains-task-list steps", []),
        ("list_item_open", "kpress-task task-list-item", ["kpress-task", "task-list-item"]),
    ]
    authors = [
        [name for name in str(cls).split() if name not in (kpress or ())]
        for _, cls, kpress in opens
        if cls is not None
    ]
    assert authors == [["checklist"], [], ["contains-task-list", "steps"], []]
    # The record is meta only: the HTML is what the classes alone render.
    assert md.renderer.render(tokens, md.options, {}) == (
        '<ul class="checklist contains-task-list">\n'
        f'<li class="kpress-task task-list-item">{_OPEN_BOX} Open</li>\n'
        "<li>Plain</li>\n"
        "</ul>\n"
        "<p>Between.</p>\n"
        '<ol class="contains-task-list steps">\n'
        f'<li class="kpress-task task-list-item">{_TICKED_BOX} Done</li>\n'
        "</ol>\n"
    )


def test_any_markdown_it_renderer_draws_the_box_from_the_token_alone() -> None:
    # A renderer without KPress's rules, such as markdown-it's stock one, writes the same
    # disabled checkbox, never a bare `<input>` (a text field).
    tokens = _markdown_it(trust_mode="trusted", diagrams="off", math="off").parse(
        "- [ ] Open\n- [x] Done\n"
    )
    stock = MarkdownIt("js-default", {"html": True})

    assert stock.renderer.render(tokens, stock.options, {}) == (
        '<ul class="contains-task-list">\n'
        f'<li class="kpress-task task-list-item">{_OPEN_BOX} Open</li>\n'
        f'<li class="kpress-task task-list-item">{_TICKED_BOX} Done</li>\n'
        "</ul>\n"
    )


@pytest.mark.parametrize("space", [" ", "\t", "\v", "\f"])
def test_any_whitespace_character_inside_the_brackets_is_an_open_box(space: str) -> None:
    md = _markdown_it(trust_mode="trusted", diagrams="off", math="off")
    tokens = md.parse(f"- [{space}] Open\n")
    boxes = [
        child
        for token in tokens
        for child in token.children or ()
        if child.type == "kpress_task_checkbox"
    ]

    assert [(box.markup, box.meta) for box in boxes] == [(f"[{space}]", {"checked": False})]
    assert f'<li class="kpress-task task-list-item">{_OPEN_BOX} Open</li>' in md.render(
        f"- [{space}] Open\n"
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        # Only the list that holds the item is a task list, not the list around it.
        (
            "- a\n  - [ ] b\n",
            '<ul>\n<li>a\n<ul class="contains-task-list">\n'
            f'<li class="kpress-task task-list-item">{_OPEN_BOX} b</li>\n</ul>\n</li>\n</ul>',
        ),
        # A nested list that closed before the item is not its list.
        (
            "- a\n  - b\n- [ ] c\n",
            '<ul class="contains-task-list">\n<li>a\n<ul>\n<li>b</li>\n</ul>\n</li>\n'
            f'<li class="kpress-task task-list-item">{_OPEN_BOX} c</li>\n</ul>',
        ),
        (
            "1. [ ] a\n",
            '<ol class="contains-task-list">\n'
            f'<li class="kpress-task task-list-item">{_OPEN_BOX} a</li>\n</ol>',
        ),
        # The marker must open the item's first block, not a later paragraph.
        (
            "- a\n\n  [x] second para\n",
            "<ul>\n<li>\n<p>a</p>\n<p>[x] second para</p>\n</li>\n</ul>",
        ),
        # The marker must be followed by whitespace.
        ("- [x]a\n", "<ul>\n<li>[x]a</li>\n</ul>"),
        # Only whitespace or `x` goes between the brackets.
        ("- [y] no\n", "<ul>\n<li>[y] no</li>\n</ul>"),
    ],
)
def test_task_item_detection(source: str, expected: str) -> None:
    tree = parse_markdown(source, title="", diagrams="off", math="off")

    assert tree.html == expected


def test_task_marker_followed_by_a_tab_gets_its_box() -> None:
    tree = parse_markdown("- [ ]\tTabbed\n- [x]\f\n  next line\n", title="Tasks")

    assert f'<li class="kpress-task task-list-item">{_OPEN_BOX}\tTabbed</li>' in tree.html
    assert f'<li class="kpress-task task-list-item">{_TICKED_BOX}\f\nnext line</li>' in tree.html


@pytest.mark.parametrize(
    "source",
    [
        "- [ ]\n  next line\n",
        "- [x]\n  next line\n",
        "- [ ] \n  next line\n",
        "- [x]\t\n  next line\n",
        "- [\n] next line\n",
    ],
)
def test_task_marker_that_ends_its_line_is_text(source: str) -> None:
    # github.com (`gfm` mode) shows each of these as text, with no box.
    tree = parse_markdown(source, title="Tasks")

    assert "<input" not in tree.html
    assert "task-list" not in tree.html
    assert tree.html.startswith("<ul>\n<li>[")


def test_task_list_keeps_classes_from_attribute_syntax() -> None:
    tree = parse_markdown("{.checklist}\n- [ ] Open\n", title="Tasks")

    assert '<ul class="checklist contains-task-list">' in tree.html


def test_task_marker_that_a_document_defines_as_a_link_is_the_link() -> None:
    # github.com renders the link and no box, in comments and in files alike.
    tree = parse_markdown("- [x] Done\n\n[x]: https://example.com\n", title="Tasks")

    assert tree.html == (
        '<ul>\n<li><a href="https://example.com" target="_blank" '
        'rel="noopener noreferrer">x</a> Done</li>\n</ul>'
    )


def test_marker_not_at_the_start_of_an_item_is_text() -> None:
    tree = parse_markdown("- Done [x] later\n\n[ ] Not in a list\n", title="Tasks")

    assert "<input" not in tree.html
    assert "kpress-task" not in tree.html
    assert "<li>Done [x] later</li>" in tree.html


@pytest.mark.parametrize("trust_mode", ["trusted", "sanitized"])
def test_task_list_in_a_footnote_gets_its_box(trust_mode: TrustMode) -> None:
    tree = parse_markdown(
        "Note[^1]\n\n[^1]: - [x] In a footnote\n", title="Tasks", trust_mode=trust_mode
    )

    list_html = (
        f'<ul class="contains-task-list">\n<li class="kpress-task task-list-item">'
        f"{_TICKED_BOX} In a footnote</li>\n</ul>"
    )
    assert list_html in tree.html
    # The note's own HTML carries the same item classes as the body's copy of it.
    assert [note.html for note in tree.footnotes] == [list_html]


def test_tables_preserve_attrs_and_get_static_reader_hooks() -> None:
    tree = parse_markdown(
        dedent(
            """
            | Label | Amount |
            | --- | ---: |
            | Revenue | 1,234.50 |

            <table id="raw" class="wide"><tr><td>42</td><td>note</td></tr></table>
            """
        ).strip(),
        title="Tables",
    )

    assert '<div class="kpress-table-wrap"><table class="kpress-table">' in tree.html
    # GFM cells carry the visible header label and its unambiguous position.
    assert '<th data-col="Label" data-col-index="1">Label</th>' in tree.html
    # Numeric marking is column-scoped and includes the header of a numeric column.
    assert (
        '<th style="text-align:right" data-kpress-numeric="true" '
        'data-col="Amount" data-col-index="2">Amount</th>'
    ) in tree.html
    # Body cells map to the same label and index; numeric detection still applies.
    assert '<td data-col="Label" data-col-index="1">Revenue</td>' in tree.html
    assert (
        '<td style="text-align:right" data-kpress-numeric="true" '
        'data-col="Amount" data-col-index="2">1,234.50</td>'
    ) in tree.html
    # A raw HTML table with no header row degrades gracefully: the numeric hook is still
    # set, but no data-col is invented.
    assert '<table id="raw" class="wide kpress-table">' in tree.html
    assert '<td data-kpress-numeric="true">42</td>' in tree.html
    assert "<td>note</td>" in tree.html
    assert "data-col" not in tree.html.split('id="raw"', 1)[1]


def test_table_cells_emit_literal_column_metadata() -> None:
    tree = parse_markdown(
        dedent(
            """
            | Ticker | Net Change % | Notes |
            | --- | ---: | --- |
            | ACME | 12.5 | up |
            """
        ).strip(),
        title="Cols",
    )

    assert '<th data-col="Ticker" data-col-index="1">Ticker</th>' in tree.html
    assert (
        '<th style="text-align:right" data-kpress-numeric="true" '
        'data-col="Net Change %" data-col-index="2">Net Change %</th>'
    ) in tree.html
    assert '<th data-col="Notes" data-col-index="3">Notes</th>' in tree.html
    # Body cells inherit the visible label and stable position.
    assert '<td data-col="Ticker" data-col-index="1">ACME</td>' in tree.html
    assert (
        '<td style="text-align:right" data-kpress-numeric="true" '
        'data-col="Net Change %" data-col-index="2">12.5</td>'
    ) in tree.html
    assert '<td data-col="Notes" data-col-index="3">up</td>' in tree.html


def test_table_column_metadata_preserves_visible_labels_and_position() -> None:
    tree = parse_markdown(
        dedent(
            """
            | Net Change % | Café | Café |
            | ---: | --- | --- |
            | 12.5 | Oui | Non |
            """
        ).strip(),
        title="Literal columns",
    )

    assert (
        '<th style="text-align:right" data-kpress-numeric="true" '
        'data-col="Net Change %" data-col-index="1">Net Change %</th>'
    ) in tree.html
    assert '<th data-col="Café" data-col-index="2">Café</th>' in tree.html
    assert '<th data-col="Café" data-col-index="3">Café</th>' in tree.html
    assert (
        '<td style="text-align:right" data-kpress-numeric="true" '
        'data-col="Net Change %" data-col-index="1">12.5</td>'
    ) in tree.html
    assert '<td data-col="Café" data-col-index="2">Oui</td>' in tree.html
    assert '<td data-col="Café" data-col-index="3">Non</td>' in tree.html


def test_table_column_metadata_handles_empty_header_labels() -> None:
    tree = parse_markdown(
        (
            "<table><thead><tr><th></th><th>Café</th></tr></thead>"
            "<tbody><tr><td>Unlabeled</td><td>Oui</td></tr></tbody></table>"
        ),
        title="Empty column label",
    )

    assert '<th data-col="" data-col-index="1"></th>' in tree.html
    assert '<th data-col="Café" data-col-index="2">Café</th>' in tree.html
    assert '<td data-col="" data-col-index="1">Unlabeled</td>' in tree.html
    assert '<td data-col="Café" data-col-index="2">Oui</td>' in tree.html


def test_numeric_marking_is_column_scoped_and_accepts_typographic_minus() -> None:
    tree = parse_markdown(
        dedent(
            """
            | Metric | Change | Mixed |
            | --- | --- | --- |
            | Revenue | −35% | 12 |
            | Margin | +45% | n/a |
            """
        ).strip(),
        title="Numeric",
    )

    # Typographic minus (U+2212) counts as a sign; the whole column aligns together,
    # header included.
    assert (
        '<th data-kpress-numeric="true" data-col="Change" data-col-index="2">Change</th>'
        in tree.html
    )
    assert (
        '<td data-kpress-numeric="true" data-col="Change" data-col-index="2">−35%</td>' in tree.html
    )
    assert (
        '<td data-kpress-numeric="true" data-col="Change" data-col-index="2">+45%</td>' in tree.html
    )
    # A column mixing numbers and text gets no numeric marks at all: default alignment.
    assert '<th data-col="Mixed" data-col-index="3">Mixed</th>' in tree.html
    assert '<td data-col="Mixed" data-col-index="3">12</td>' in tree.html
    assert '<td data-col="Mixed" data-col-index="3">n/a</td>' in tree.html


def test_numeric_columns_tolerate_empty_cells_and_skip_span_tables() -> None:
    tree = parse_markdown(
        dedent(
            """
            | Quarter | Value |
            | --- | --- |
            | Q1 | 10 |
            | Q2 |  |

            <table id="span"><tr><td rowspan="2">42</td><td>7</td></tr><tr><td>8</td></tr></table>
            """
        ).strip(),
        title="Numeric edge cases",
    )

    # Empty cells neither qualify nor disqualify a column, and are marked with it.
    assert (
        '<th data-kpress-numeric="true" data-col="Value" data-col-index="2">Value</th>' in tree.html
    )
    assert '<td data-kpress-numeric="true" data-col="Value" data-col-index="2">10</td>' in tree.html
    assert '<td data-kpress-numeric="true" data-col="Value" data-col-index="2"></td>' in tree.html
    # Rowspan/colspan shift cell positions, so span tables get no numeric marks.
    assert "data-kpress-numeric" not in tree.html.split('id="span"', 1)[1]


def test_numeric_finalize_strips_stale_authored_markers() -> None:
    """Server output converges exactly like the client runtime: an authored
    data-kpress-numeric on a mixed column or a span table is stripped, and only
    the column decision re-adds markers."""
    tree = parse_markdown(
        dedent(
            """
            <table id="mixed"><tr><td data-kpress-numeric="true">stale text</td><td>1</td></tr><tr><td>more text</td><td>2</td></tr></table>

            <table id="span2"><tr><td rowspan="2" data-kpress-numeric="true">42</td><td>7</td></tr><tr><td>8</td></tr></table>
            """
        ).strip(),
        title="Stale markers",
    )

    mixed = tree.html.split('id="mixed"', 1)[1].split("</table>", 1)[0]
    assert "<td>stale text</td>" in mixed
    # Only the two cells of the all-numeric second column carry the marker.
    assert mixed.count('data-kpress-numeric="true"') == 2
    assert '<td data-kpress-numeric="true">1</td>' in mixed
    assert '<td data-kpress-numeric="true">2</td>' in mixed

    span = tree.html.split('id="span2"', 1)[1].split("</table>", 1)[0]
    assert "data-kpress-numeric" not in span


def test_tabbed_content_authoring_generates_stable_reader_panels() -> None:
    tree = parse_markdown(
        dedent(
            """
            :::: tabs
            ::: tab Overview
            Overview copy.
            :::

            ::: tab "Details"
            Details copy.
            :::
            ::::
            """
        ).strip(),
        title="Tabs",
    )

    for expected in [
        '<section class="kpress-tabs" data-kpress-tabs>',
        '<section class="kpress-tab-panel" data-kpress-tab-title="Overview">',
        '<section class="kpress-tab-panel" data-kpress-tab-title="Details">',
        "<p>Overview copy.</p>",
        "<p>Details copy.</p>",
    ]:
        assert expected in tree.html


def test_raw_html_trust_modes_preserve_safe_html_and_strip_unsafe_html() -> None:
    trusted = parse_markdown(
        '<section onclick="bad()"><em>Safe</em><script>alert("x")</script></section>',
        title="Trusted",
        trust_mode="trusted",
    )
    sanitized = parse_markdown(
        '<section onclick="bad()"><em>Safe</em><script>alert("x")</script></section>',
        title="Sanitized",
        trust_mode="sanitized",
    )
    assert 'onclick="bad()"' in trusted.html
    assert "<script>" in trusted.html
    assert "<em>Safe</em>" in sanitized.html
    assert "onclick" not in sanitized.html
    assert "<script>" not in sanitized.html
    assert [diagnostic.type for diagnostic in sanitized.diagnostics] == [
        "html_sanitized_attribute",
        "html_sanitized_tag",
    ]


def test_whitelisted_tag_survives_with_class_and_data() -> None:
    tree = parse_markdown(
        '<x-callout class="variant" data-variant="x">D</x-callout>',
        title="Whitelist",
        trust_mode="sanitized",
        extra_tags=("x-callout",),
    )
    assert '<x-callout class="variant" data-variant="x">D</x-callout>' in tree.html


def test_sanitizer_allowlists_from_iterators_survive_in_body_and_footnotes() -> None:
    source = '<x-callout variant="note">Main text.</x-callout>[^note]\n\n'
    source += '[^note]: <x-callout variant="tip">Footnote text.</x-callout>'
    tree = parse_markdown(
        source,
        title="Whitelist",
        trust_mode="sanitized",
        extra_tags=iter(("x-callout",)),
        extra_attributes=iter(("variant",)),
    )

    assert '<x-callout variant="note">Main text.</x-callout>' in tree.html
    assert '<x-callout variant="tip">Footnote text.</x-callout>' in tree.footnotes[0].html


def test_non_whitelisted_tag_still_stripped_with_active_whitelist() -> None:
    tree = parse_markdown(
        "<x-unknown>kept</x-unknown>",
        title="Whitelist",
        trust_mode="sanitized",
        extra_tags=("x-callout",),
    )
    assert "<x-unknown" not in tree.html
    assert "kept" in tree.html


def test_unsafe_attributes_stripped_on_whitelisted_tag() -> None:
    tree = parse_markdown(
        '<x-callout class="ok" data-k="v" style="color:red" onclick="bad()">D</x-callout>',
        title="Whitelist",
        trust_mode="sanitized",
        extra_tags=("x-callout",),
    )
    assert 'class="ok"' in tree.html
    assert 'data-k="v"' in tree.html
    assert "style" not in tree.html
    assert "onclick" not in tree.html


def test_whitelisted_block_renders_inner_markdown() -> None:
    # A block-level whitelisted tag with blank lines around it lets the Markdown parser
    # process the inner content (standard HTML-block behavior): the inner link renders.
    source = "<x-callout data-variant=note>\n\n[link](https://example.com)\n\n</x-callout>"
    tree = parse_markdown(
        source,
        title="Whitelist",
        trust_mode="sanitized",
        extra_tags=("x-callout",),
    )
    assert "<x-callout" in tree.html
    assert 'href="https://example.com"' in tree.html


def test_no_whitelist_output_unchanged() -> None:
    # With no extra_tags, a document with no whitelisted custom tags renders identically
    # whether or not the whitelist machinery is invoked (the byte-identical guarantee).
    source = '# Title\n\nA paragraph with <span class="hl">inline</span> markup.\n'
    baseline = parse_markdown(source, title="Doc", trust_mode="sanitized")
    with_empty = parse_markdown(source, title="Doc", trust_mode="sanitized", extra_tags=())
    assert with_empty.html == baseline.html


def test_whitelisted_tag_reaches_static_page_output() -> None:
    # Integration: the static publish path renders sanitized; a whitelisted tag with
    # class/data-* reaches the full page output with its attributes intact.
    document = DocumentInput(
        title="Custom tag",
        source_text='<x-callout class="variant" data-variant="x">Body</x-callout>',
        body_markdown='<x-callout class="variant" data-variant="x">Body</x-callout>',
        source_path="custom.md",
        trust_mode="sanitized",
    )
    page = render_page(document, RenderOptions(extra_tags=("x-callout",)))
    assert '<x-callout class="variant" data-variant="x">Body</x-callout>' in page.html


def test_sanitizer_blocks_adversarial_html_bypasses() -> None:
    tree = parse_markdown(
        dedent(
            """
            <img src=x onerror=alert(1)>
            <svg onload=alert(1)><circle></circle></svg>
            <a href="javas\tcript:alert(1)">bad link</a>
            <a href="https://example.com/safe">safe link</a>
            """
        ).strip(),
        title="Unsafe",
        trust_mode="sanitized",
    )

    assert "onerror" not in tree.html
    assert "onload" not in tree.html
    assert "<script" not in tree.html
    assert "<svg><circle></circle></svg>" in tree.html
    assert "javascript:" not in tree.html
    assert "javas\tcript" not in tree.html
    assert (
        '<a href="https://example.com/safe" target="_blank" rel="noopener noreferrer">safe link</a>'
    ) in tree.html
    assert any(item.type.startswith("html_sanitized_") for item in tree.diagnostics)


def test_sanitized_mode_preserves_rendered_markdown_html() -> None:
    tree = parse_markdown(
        "# Title\n\n**bold** <script>alert(1)</script>",
        title="Sanitized",
        trust_mode="sanitized",
    )

    assert "<h1" in tree.html
    assert "<strong>bold</strong>" in tree.html
    assert "&lt;h1" not in tree.html
    assert "<script>" not in tree.html
    assert any(item.type.startswith("html_sanitized_") for item in tree.diagnostics)


def test_sanitized_mode_preserves_generated_identifier_contracts() -> None:
    tree = parse_markdown(
        dedent(
            """
            ## Café déjà vu

            Text with a footnote.[^named-label]

            [^named-label]: Footnote text.

            | Café | Net Change % |
            | --- | --- |
            | Oui | 12.5 |
            """
        ).strip(),
        title="Sanitized identifiers",
        trust_mode="sanitized",
    )

    assert 'id="café-déjà-vu"' in tree.html
    assert [(item.title, item.href) for item in tree.toc] == [("Café déjà vu", "#café-déjà-vu")]
    assert 'id="fnref-1"' in tree.html
    assert 'href="#fn-1"' in tree.html
    assert 'id="fn-1"' in tree.html
    assert 'href="#fnref-1"' in tree.html
    assert '<th data-col="Café" data-col-index="1">Café</th>' in tree.html
    assert (
        '<td data-kpress-numeric="true" data-col="Net Change %" data-col-index="2">12.5</td>'
    ) in tree.html
    assert not tree.diagnostics


def test_external_links_get_new_tab_safety_policy_without_changing_internal_links() -> None:
    tree = parse_markdown(
        dedent(
            """
            [external](https://example.com/report)
            [anchor](#local-section)
            [relative](docs/page.md)
            [mail](mailto:team@example.com)

            <a href="https://example.org/raw" rel="nofollow">raw external</a>
            """
        ).strip(),
        title="Links",
    )

    assert (
        '<a href="https://example.com/report" target="_blank" '
        'rel="noopener noreferrer">external</a>'
    ) in tree.html
    assert '<a href="#local-section">anchor</a>' in tree.html
    assert '<a href="docs/page.md">relative</a>' in tree.html
    assert '<a href="mailto:team@example.com">mail</a>' in tree.html
    assert (
        '<a href="https://example.org/raw" rel="nofollow noopener noreferrer" '
        'target="_blank">raw external</a>'
    ) in tree.html


def test_external_link_policy_preserves_non_link_raw_html() -> None:
    tree = parse_markdown(
        dedent(
            """
            <!-- keep this comment -->
            <?kpress processing?>
            <!doctype-marker>
            <a href="https://example.com/raw">external</a>
            """
        ).strip(),
        title="Raw HTML",
    )

    assert "<!-- keep this comment -->" in tree.html
    assert "<?kpress processing?>" in tree.html
    assert "<!doctype-marker>" in tree.html
    assert (
        '<a href="https://example.com/raw" target="_blank" rel="noopener noreferrer">external</a>'
    ) in tree.html


def test_code_math_and_diagram_markers_are_kpress_components() -> None:
    tree = parse_markdown(
        dedent(
            """
            ```python
            print("hello")
            ```

            Inline math $a^2 + b^2$.

            $$
            E = mc^2
            $$

            ```mermaid
            graph TD
            ```
            """
        ).strip(),
        title="Components",
    )

    assert '<pre class="kpress-code">' in tree.html
    assert 'class="language-python"' in tree.html
    assert "kpress-token" in tree.html
    assert 'class="kpress-math kpress-math-inline"' in tree.html
    # KaTeX is the active renderer; MathML is the semantic/accessibility output.
    assert 'data-kpress-math-renderer="katex"' in tree.html
    assert "data-kpress-math-provider" not in tree.html
    assert '<span class="kpress-math-render" aria-hidden="true">\\(' in tree.html
    assert '<span class="kpress-math-semantic">' in tree.html
    assert '<math xmlns="http://www.w3.org/1998/Math/MathML" display="inline">' in tree.html
    assert "<msup><mi>a</mi><mn>2</mn></msup>" in tree.html
    assert 'class="kpress-math kpress-math-display"' in tree.html
    assert '<div class="kpress-math-render" aria-hidden="true">\\[' in tree.html
    assert '<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">' in tree.html
    assert (
        '<figure class="kpress-diagram kpress-mermaid kpress-figure" data-kpress-diagram="mermaid" '
        'data-kpress-diagram-provider="mermaid" data-kpress-diagram-status="source">'
    ) in tree.html
    assert '<pre class="kpress-diagram-source"><code class="language-mermaid">' in tree.html


def test_svg_diagram_fences_render_sanitized_inline_svg() -> None:
    tree = parse_markdown(
        dedent(
            """
            ```svg
            <svg viewBox="0 0 10 10" role="img" onload="bad()">
              <title>Trend</title>
              <circle cx="5" cy="5" r="4"></circle>
              <script>alert(1)</script>
            </svg>
            ```
            """
        ).strip(),
        title="SVG",
    )

    assert (
        '<figure class="kpress-diagram kpress-svg-diagram kpress-figure" data-kpress-diagram="svg" '
        'data-kpress-diagram-provider="inline-svg">'
    ) in tree.html
    assert '<svg viewBox="0 0 10 10" role="img">' in tree.html
    assert "<title>Trend</title>" in tree.html
    assert '<circle cx="5" cy="5" r="4"></circle>' in tree.html
    assert "onload" not in tree.html
    assert "<script>" not in tree.html


def test_mermaid_diagram_mode_draws_mermaid_and_leaves_svg_fences_as_code() -> None:
    # GitHub draws ```mermaid fences and shows ```svg fences as highlighted code;
    # diagrams="mermaid" is the mode that matches it.
    tree = parse_markdown(
        dedent(
            """
            ```mermaid
            graph TD
            ```

            ```svg
            <svg viewBox="0 0 10 10"><circle cx="5" cy="5" r="4"></circle></svg>
            ```
            """
        ).strip(),
        title="GitHub diagrams",
        diagrams="mermaid",
    )

    assert 'data-kpress-diagram="mermaid"' in tree.html
    assert 'data-kpress-diagram="svg"' not in tree.html
    assert "kpress-svg-diagram" not in tree.html
    assert '<pre class="kpress-code"><code class="language-svg">' in tree.html
    assert "<circle" not in tree.html
    assert "&lt;circle" in tree.html


def test_footnotes_and_math_inside_fenced_code_are_not_extracted() -> None:
    tree = parse_markdown(
        dedent(
            """
            ```
            [^code]: stays in code
            Inline $not_math$ also stays in code
            ```

            A real footnote.[^real]

            [^real]: Real footnote.
            """
        ).strip(),
        title="Fence safety",
    )

    assert "[^code]: stays in code" in tree.html
    assert "Inline $not_math$ also stays in code" in tree.html
    assert "fn-code" not in tree.html
    assert "kpress-math-inline" not in tree.html
    assert "fn-1" in tree.html
    assert [footnote.id for footnote in tree.footnotes] == ["1"]


def test_footnote_diagnostics_cover_missing_and_unused_definitions() -> None:
    tree = parse_markdown(
        dedent(
            """
            Missing footnote.[^ghost]
            Escaped literal \\[^escaped] and entity literal &#91;^entity] are prose.
            Inline code `[^code]` is not a footnote reference.

            ```
            [^fence]: fenced code is ignored
            ```

            [^orphan]: Orphan definition.
            """
        ).strip(),
        title="Footnotes",
    )

    missing = [item for item in tree.diagnostics if item.type == "missing_footnote"]
    unused = [item for item in tree.diagnostics if item.type == "unused_footnote"]
    assert [(item.location, item.message) for item in missing] == [
        ("[^ghost]", "Footnote reference '[^ghost]' has no matching definition.")
    ]
    assert [(item.location, item.message) for item in unused] == [
        ("[^orphan]", "Footnote definition '[^orphan]' is never referenced.")
    ]
    assert not any(
        item.location in {"[^code]", "[^entity]", "[^escaped]", "[^fence]"}
        for item in tree.diagnostics
    )


def test_inline_math_does_not_parse_plain_currency_ranges() -> None:
    tree = parse_markdown(
        "Revenue moved from $5 to $10 and $0.10–$0.20 while formula $a^2$ stayed mathematical.",
        title="Math",
    )

    assert "from $5 to $10 and $0.10–$0.20" in tree.html
    assert '<span class="kpress-math kpress-math-inline"' in tree.html
    assert "<msup><mi>a</mi><mn>2</mn></msup>" in tree.html


def test_inline_dollar_math_at_start_of_block_ending_in_digit() -> None:
    """Regression: mdit-py-plugins dollarmath indexed src[-1] when pos == 0."""

    tree = parse_markdown(
        dedent(
            """
            $n = 11$ is 3.877

            - $k = 7$ matches certificate 2

            | Note |
            | --- |
            | $g_0$ from Lemma 5.4 |
            | $6.59 \\times 10^{-16}$ at 238 |
            """
        ).strip(),
        title="Leading dollar",
        trust_mode="sanitized",
    )

    assert tree.has_math is True
    assert tree.html.count('class="kpress-math kpress-math-inline"') == 4
    assert ">$" not in tree.html
    assert not any(item.type.startswith("html_sanitized") for item in tree.diagnostics)


def test_latex_paren_inline_math_renders_and_preserves_code_and_escapes() -> None:
    tree = parse_markdown(
        dedent(
            r"""
            # Review of \(s(11)\ge 3.81\)

            Fix \(q=96/25\), \(\forall P\;\exists E\;[\text{holds}]\), literal \\(a+b\\),
            empty \(\), and code `\(not_math\)`.

            | Bound | Formula |
            | --- | --- |
            | Lower | \(\mu(C)\ge 800003/800000\) |
            """
        ).strip(),
        title="Paren math",
        trust_mode="sanitized",
    )

    assert tree.has_math is True
    assert tree.html.count('class="kpress-math kpress-math-inline"') == 4
    assert r"\(s(11)\ge 3.81\)" in tree.html
    assert r"\(\forall P\;\exists E\;[\text{holds}]\)" in tree.html
    assert r"\(a+b\)" in tree.html
    assert "<code>\\(not_math\\)</code>" in tree.html
    assert not any(item.type.startswith("html_sanitized") for item in tree.diagnostics)


def test_latex_bracket_block_math_and_escaped_citation_safety() -> None:
    tree = parse_markdown(
        dedent(
            r"""
            Prior work (Nagamochi \[7\], Stromquist \[8\]) stays prose.

            \[7\] proves that line-leading citations stay prose, as do \[7\] and \[8\].

            We obtain
            \[
            s(11) \ge \frac{191}{50} \tag{1}
            \]
            without requiring a blank line.

            \[s(977) \le 17 + 21/\sqrt{2}\]

            > \[
            > s(17) \ge 4.4811
            > \]

            - In a list item:
              \[
              w \le z \le \frac{2}{7}
              \]
              continued.

            \[
            unclosed does not swallow

            Normal paragraph after blank line.
            """
        ).strip(),
        title="Bracket math",
        trust_mode="sanitized",
    )

    assert tree.has_math is True
    assert tree.html.count('class="kpress-math kpress-math-display"') == 4
    assert "(Nagamochi [7], Stromquist [8])" in tree.html
    assert "[7] proves that line-leading citations stay prose, as do [7] and [8]." in tree.html
    assert r"\[s(11) \ge \frac{191}{50} \tag{1}\]" in tree.html
    assert r"\[s(977) \le 17 + 21/\sqrt{2}\]" in tree.html
    assert r"\[s(17) \ge 4.4811\]" in tree.html
    assert "&gt;" not in tree.html
    assert "<p>Normal paragraph after blank line.</p>" in tree.html
    assert not any(item.type.startswith("html_sanitized") for item in tree.diagnostics)


def test_inline_double_dollar_list_block_dollar_and_fenced_math() -> None:
    tree = parse_markdown(
        dedent(
            r"""
            If $s(n) \ge k$, then $$s(n + 2k + 1) \le s(n) + 1.$$

            - In a list without a blank line:
              $$
              a + b = c
              $$

            ```math
            s(40) > \frac{335427}{50000} = 6.70854
            ```

            ```latex
            \frac{1}{2}
            ```
            """
        ).strip(),
        title="Display math forms",
        trust_mode="sanitized",
    )

    assert tree.has_math is True
    # Inline $$ renders as phrasing <span class="kpress-math kpress-math-display"> inside <p>
    # with zero sanitizer rewrites, while block $$ and ```math emit <div> display blocks.
    assert '<span class="kpress-math kpress-math-display"' in tree.html
    assert tree.html.count('<div class="kpress-math kpress-math-display"') == 2
    assert "$<" not in tree.html
    assert 'class="language-math"' not in tree.html
    assert 'class="language-latex"' in tree.html
    assert not any(item.type.startswith("html_sanitized") for item in tree.diagnostics)


def test_math_off_leaves_all_delimiters_and_fenced_math_literal() -> None:
    tree = parse_markdown(
        dedent(
            r"""
            Inline $x$, \(y\), $$z$$.

            \[
            a = b
            \]

            ```math
            c = d
            ```
            """
        ).strip(),
        title="Math off",
        math="off",
    )

    assert tree.has_math is False
    assert "kpress-math" not in tree.html
    assert 'class="language-math"' in tree.html


def test_math_mode_contract_accepts_only_off_and_auto() -> None:
    """MathMode is Literal["off", "auto"]; removed values must not type-check or render."""

    auto = parse_markdown("$x^2$", title="Auto math", math="auto")
    off = parse_markdown("$x^2$", title="Off math", math="off")

    assert 'data-kpress-math-renderer="katex"' in auto.html
    assert auto.has_math is True
    assert "kpress-math" not in off.html
    assert off.has_math is False
    assert "$x^2$" in off.html

    import typing

    from kpress.format.model import MathMode

    args = typing.get_args(MathMode)
    assert set(args) == {"off", "auto"}, f"MathMode must be exactly off|auto, got {args}"


def test_invalid_math_falls_back_to_source_with_diagnostic() -> None:
    tree = parse_markdown(r"Broken math $\badcommand{$ stays readable.", title="Bad math")

    assert 'data-kpress-math-error="true"' in tree.html
    assert r"\badcommand{" in tree.html
    assert any(item.type == "math_render_error" for item in tree.diagnostics)


def test_public_static_sanitizer_preserves_generated_mathml() -> None:
    tree = parse_markdown("$a^2$", title="Public math", trust_mode="sanitized")

    assert "<math " in tree.html
    assert "<msup><mi>a</mi><mn>2</mn></msup>" in tree.html
    assert not any(item.type.startswith("html_sanitized") for item in tree.diagnostics)


def test_render_page_respects_math_and_diagram_off_modes() -> None:
    page = render_page(
        DocumentInput(
            title="Off",
            source_text=dedent(
                """
                $x$

                ```mermaid
                graph TD
                ```
                """
            ).strip(),
            source_path="off.md",
            body_markdown=dedent(
                """
                $x$

                ```mermaid
                graph TD
                ```
                """
            ).strip(),
        ),
        RenderOptions(math="off", diagrams="off"),
    )

    # The page root carries data-kpress-math-text whatever the math mode; only the
    # math markup itself must be absent.
    assert 'class="kpress-math' not in page.html
    assert "data-kpress-math=" not in page.html
    assert "kpress-mermaid" not in page.html
    assert 'class="language-mermaid"' in page.html


def test_math_block_interrupts_lists_at_column_zero() -> None:
    """Column-0 display math closes a preceding list instead of turning literal (A2)."""

    tree = parse_markdown(
        "- item one\n\\[\na = b\n\\]\n\n1. step one\n$$\nc = d\n$$\n",
        title="List interrupt",
    )

    assert tree.has_math is True
    assert tree.html.count('data-kpress-math="display"') == 2
    assert "<li>item one</li>" in tree.html
    assert "<li>step one</li>" in tree.html
    assert '<div class="kpress-math kpress-math-display"' in tree.html


def test_inline_math_rules_respect_state_pos_max_and_ascii_digit_guards() -> None:
    """Inline math respects StateInline.posMax (A3) and ASCII-only digit / $$ guards (A6)."""

    from markdown_it.rules_inline import StateInline

    md = _markdown_it(trust_mode="trusted", diagrams="off", math="auto")

    for src in ("$a$ tail", "$$a$$ tail", r"\(a\) tail"):
        state = StateInline(src, md, {}, [])
        state.posMax = 2  # stops before any closing delimiter
        md.inline.tokenize(state)
        assert state.pos == 2
        assert all(not token.type.startswith("math_") for token in state.tokens)

    # Unicode superscript digits are not ASCII currency digits, while unclosed `$$x$`
    # must not fall through to single-dollar math at the second `$`.
    sup_tree = parse_markdown("Value $x$² and ²$y$.", title="Superscript")
    assert sup_tree.html.count('data-kpress-math="inline"') == 2

    unclosed = parse_markdown("Unclosed $$x$ stays literal.", title="Unclosed double")
    assert unclosed.has_math is False
    assert "$$x$" in unclosed.html


def test_repeated_unclosed_math_delimiters_parse_in_linear_time() -> None:
    """Repeated unclosed delimiters must not trigger quadratic backtracking (A1)."""

    import time

    md = _markdown_it(trust_mode="trusted", diagrams="off", math="auto")
    cases = [
        "\\[\n" * 5000,
        "$$a\n" * 5000,
        r"\(" * 10000,
        "$ a" * 10000 + "$",
    ]
    start = time.monotonic()
    for src in cases:
        md.parse(src)
    elapsed = time.monotonic() - start
    assert elapsed < 2.0, f"unclosed delimiter parsing took {elapsed:.2f}s (expected linear)"
