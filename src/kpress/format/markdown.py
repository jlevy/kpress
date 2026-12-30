"""Deterministic Markdown normalization for KPress fixtures and dynamic views."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from html import escape, unescape
from html.parser import HTMLParser
from typing import Any, Literal, cast
from urllib.parse import parse_qs, unquote, urlparse

from latex2mathml.converter import convert as convert_latex_math
from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from mdit_py_plugins.attrs import attrs_block_plugin, attrs_plugin
from mdit_py_plugins.container import container_plugin
from mdit_py_plugins.footnote import footnote_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name  # pyright: ignore[reportUnknownVariableType]
from pygments.util import ClassNotFound

from kpress.format._github_slugger import GithubSlugger
from kpress.format._math import install_math_rules
from kpress.format.kblock import configure_kblocks
from kpress.format.model import (
    Diagnostic,
    DiagramMode,
    DocumentTree,
    Footnote,
    Heading,
    MathMode,
    TocEntry,
    TrustMode,
)
from kpress.format.modules import (
    ModuleRenderContext,
    RenderModule,
    collected_diagnostics,
    collected_usage,
)
from kpress.format.sanitize import sanitize_generated_svg, sanitize_raw_html

# Optional leading sign (ASCII or typographic minus U+2212) and major currency
# symbol; _is_numeric_cell_text strips whitespace first, so "$ 12.45" is matched
# as "$12.45".
# Currency symbols (8): $ € ¥ £ ₹ ₩ ¢ ₽
#   ¥ covers both Japanese yen (JPY) and Chinese yuan/renminbi (CNY).
_NUMERIC_CELL_RE = re.compile(r"^[-+−]?[$€¥£₹₩¢₽]?((\d{1,3}(,\d{3})+|\d+)(\.\d+)?|\.\d+)%?$")
# Wide-table cutoff, mirrored by static/js/tables.js (which is also the host
# customization seam: `kpress.behaviors.configure("tables", {...})`). A table
# earns the wide presentation (bleed past the reading column on wide panes,
# edge-bleed scroll on phones) only when it is large on BOTH axes; smaller
# tables keep the reading-column width.
TABLE_WIDE_MIN_COLUMNS = 6
TABLE_WIDE_MIN_ROW_CHARS = 100
_INLINE_CODE_SPAN_RE = re.compile(r"`+[^`]*`+")
_FOOTNOTE_REF_RE = re.compile(r"(?<!\\)\[\^([^\]\s]+)\]")
# Reader-facing length, used by the TOC threshold (see
# RenderOptions.toc_min_words). Measured on the rendered HTML rather than the
# Markdown source so it counts what the reader actually scrolls past: table
# cells and list items count, while link targets, attributes, and fence syntax
# do not. Deliberately crude — the threshold it feeds is a coarse "is this
# long enough to navigate" question, not a reading-time estimate.
_HTML_TAG_RE = re.compile(r"<[^>]+>")
# Module-level singleton is safe to share across threads: Pygments'
# `HtmlFormatter.format()` reads instance config but does not mutate it,
# and writes into a per-call StringIO inside `pygments.highlight()`. The
# render-cache lock in runtime.py serializes most concurrent calls
# anyway. Constructing once at import keeps the highlight hot path
# alloc-free.
_HTML_FORMATTER: Any = cast(Any, HtmlFormatter(nowrap=True, classprefix="kpress-token-"))
_SVG_CASED_ATTRIBUTES = {
    "preserveaspectratio": "preserveAspectRatio",
    "refx": "refX",
    "refy": "refY",
    "viewbox": "viewBox",
}
_SEMANTIC_CONTAINER_CLASSES = (
    "annotated-para",
    "boxed-text",
    "centered-headers",
    "claim",
    "concepts",
    "description",
    "full-text",
    "hero",
    "justify",
    "key-claims",
    "para",
    "para-caption",
    "shaded-text",
    "summary",
    "video-gallery",
    "video-item",
)
_QUOTED_TAB_LABEL_RE = re.compile(r"""^(['"])(.*)\1$""")
# A GitHub task list item opens its first paragraph with a marker, `[`, a whitespace
# character or `x` or `X`, then `]`, and a whitespace character after it
# (https://github.github.com/gfm/#task-list-items-extension-). GFM's whitespace
# characters are space, tab, line feed, line tabulation, form feed, and carriage return,
# but github.com draws no box for a marker that holds a line ending, or that only
# spaces, tabs and a line ending follow (`- [ ]` then a new line), so neither is one
# here: after the `]` the line goes on. Markdown-it has already made every line ending
# a line feed.
_TASK_MARKER_RE = re.compile(r"\[([ \t\v\fxX])\](?=[ \t]*[^ \t\n])[ \t\v\f]")
# The box of a task list item is a KPress token, not raw HTML, so a consumer of the
# token stream reads the box and its state without matching markup: its type is this,
# its tag `input`, its markup the source marker, and `meta["checked"]` is True when
# ticked. Its attrs are those of a disabled checkbox, in the order `class`, `checked`
# (only when ticked), `disabled`, `type`, so markdown-it's own `renderToken` draws it,
# in KPress's renderer or any other.
_TASK_CHECKBOX_TOKEN = "kpress_task_checkbox"
# A task item's `list_item_open` token and its list's open token carry KPress's classes
# in `class`, beside any the author gave by attribute syntax, so this meta key lists the
# ones KPress appended (`_add_kpress_classes`).
_KPRESS_CLASSES_META = "kpress_classes"
_YOUTUBE_HOSTS = {
    "m.youtube.com",
    "www.youtube.com",
    "www.youtube-nocookie.com",
    "youtube.com",
    "youtube-nocookie.com",
}


def _highlight_code(code: str, language: str) -> str:
    if not language:
        return escape(code)
    try:
        lexer = get_lexer_by_name(language)
    except ClassNotFound:
        return escape(code)
    highlighted = cast(str, highlight(code, lexer, _HTML_FORMATTER))
    return highlighted.rstrip("\n")


def _render_mermaid_diagram(source: str) -> str:
    return (
        '<figure class="kpress-diagram kpress-mermaid" data-kpress-diagram="mermaid" '
        'data-kpress-diagram-provider="mermaid" data-kpress-diagram-status="source">'
        f'<pre class="kpress-diagram-source"><code class="language-mermaid">{escape(source)}</code></pre>'
        "</figure>\n"
    )


def _render_svg_diagram(source: str) -> str:
    svg = sanitize_generated_svg(source)
    return (
        '<figure class="kpress-diagram kpress-svg-diagram" data-kpress-diagram="svg" '
        f'data-kpress-diagram-provider="inline-svg">{svg}</figure>\n'
    )


def _render_fence(token: Token, *, diagrams: DiagramMode) -> str:
    language = token.info.strip().split(maxsplit=1)[0].lower() if token.info.strip() else ""
    if language == "mermaid" and diagrams != "off":
        return _render_mermaid_diagram(token.content)
    if language == "svg" and diagrams == "auto":
        return _render_svg_diagram(token.content)
    class_attr = f' class="language-{escape(language)}"' if language else ""
    return f'<pre class="kpress-code"><code{class_attr}>{_highlight_code(token.content, language)}</code></pre>\n'


def _footnote_ident(token: Token) -> str:
    return str(int(token.meta.get("id", 0)) + 1)


def _footnote_ref_id(token: Token) -> str:
    ident = _footnote_ident(token)
    sub_id = int(token.meta.get("subId", 0))
    return f"{ident}-{sub_id + 1}" if sub_id else ident


def _render_footnote_ref(tokens: list[Token], idx: int, _options: Any, _env: Any) -> str:
    token = tokens[idx]
    ident = _footnote_ident(token)
    ref_id = _footnote_ref_id(token)
    # One parser-owned ordinal drives visible numbering, DOM identity, and the model.
    # Authored labels remain source syntax and diagnostic context only.
    caption = escape(ident)
    return (
        f'<sup class="kpress-footnote-ref"><a href="#fn-{ident}" id="fnref-{ref_id}" '
        f'data-kpress-footnote-ref="{ident}">{caption}</a></sup>'
    )


def _render_footnote_block_open(_tokens: list[Token], _idx: int, _options: Any, _env: Any) -> str:
    return '<section class="kpress-footnotes">\n<ol>\n'


def _render_footnote_block_close(_tokens: list[Token], _idx: int, _options: Any, _env: Any) -> str:
    return "</ol>\n</section>\n"


def _render_footnote_open(tokens: list[Token], idx: int, _options: Any, _env: Any) -> str:
    return f'<li id="fn-{_footnote_ident(tokens[idx])}" class="kpress-footnote-item">'


def _render_footnote_close(_tokens: list[Token], _idx: int, _options: Any, _env: Any) -> str:
    return "</li>\n"


def _render_footnote_anchor(tokens: list[Token], idx: int, _options: Any, _env: Any) -> str:
    ref_id = _footnote_ref_id(tokens[idx])
    # Literal NBSP + upwards-arrow + NBSP ( ↑ ), matching kash.
    # Using the literal characters rather than the &nbsp;/&uarr; entities keeps
    # the dynamic and hashed/published render paths byte-equivalent — the sealer
    # decodes entities, which would otherwise diverge from the dynamic output.
    return f' <a href="#fnref-{ref_id}" class="kpress-footnote-backref">&nbsp;↑&nbsp;</a>'


def _math_diagnostics(env: dict[str, Any]) -> list[Diagnostic]:
    diagnostics = env.setdefault("kpress_math_diagnostics", [])
    return cast(list[Diagnostic], diagnostics)


def _record_math_render_error(env: dict[str, Any], source: str, exc: Exception) -> None:
    _math_diagnostics(env).append(
        Diagnostic(
            type="math_render_error",
            message=f"Math expression could not be rendered as MathML: {type(exc).__name__}.",
            severity="warning",
            location=source,
        )
    )


def _mark_math_present(env: dict[str, Any]) -> None:
    env["kpress_has_math"] = True


def _render_math(
    source: str,
    *,
    display: Literal["inline", "display"],
    math: MathMode,
    env: dict[str, Any],
    tag: Literal["span", "div"] | None = None,
) -> str:
    # `auto` is lazy: math markup, KaTeX, and math assets exist only once a
    # document actually contains math. Reaching this renderer is that signal.
    _mark_math_present(env)
    element = tag if tag is not None else ("div" if display == "display" else "span")
    class_name = f"kpress-math kpress-math-{display}"
    display_mode = "block" if display == "display" else "inline"
    open_delim, close_delim = (r"\[", r"\]") if display == "display" else (r"\(", r"\)")
    try:
        mathml = convert_latex_math(source, display=display_mode)
    except Exception as exc:
        _record_math_render_error(env, source, exc)
        return (
            f'<{element} class="{class_name}" data-kpress-math="{display}" '
            f'data-kpress-math-renderer="katex" data-kpress-math-error="true">'
            f"{escape(source)}</{element}>"
        )
    # KaTeX is the only active visual renderer: it enhances the TeX source
    # client-side. The server-rendered MathML is the semantic/accessibility
    # output and the no-JS fallback, not a public backend.
    return (
        f'<{element} class="{class_name}" data-kpress-math="{display}" '
        f'data-kpress-math-renderer="katex">'
        f'<{element} class="kpress-math-render" aria-hidden="true">'
        f"{open_delim}{escape(source)}{close_delim}</{element}>"
        f'<{element} class="kpress-math-semantic">{mathml}</{element}>'
        f"</{element}>"
    )


def _render_math_inline(
    tokens: list[Token],
    idx: int,
    _options: Any,
    env: dict[str, Any],
    *,
    math: MathMode,
) -> str:
    return _render_math(tokens[idx].content.strip(), display="inline", math=math, env=env)


def _render_math_inline_double(
    tokens: list[Token],
    idx: int,
    _options: Any,
    env: dict[str, Any],
    *,
    math: MathMode,
) -> str:
    # Inline `$$...$$` sits inside `<p>` / `<li>` / `<td>`, so keep phrasing markup
    # (`<span>`) that `.kpress-math-display` renders as a centered display block without
    # forcing HTML5 tree-builders or the sanitizer to split the enclosing paragraph.
    return _render_math(
        tokens[idx].content.strip(),
        display="display",
        math=math,
        env=env,
        tag="span",
    )


def _render_math_block(
    tokens: list[Token],
    idx: int,
    _options: Any,
    env: dict[str, Any],
    *,
    math: MathMode,
) -> str:
    return f"{_render_math(tokens[idx].content.strip(), display='display', math=math, env=env)}\n"


def _tab_label(info: str) -> str:
    label = info.strip().partition(" ")[2].strip()
    quoted = _QUOTED_TAB_LABEL_RE.match(label)
    if quoted:
        label = quoted.group(2).strip()
    return label or "Tab"


def _render_tabs_container(
    _renderer: Any,
    tokens: list[Token],
    idx: int,
    _options: Any,
    _env: Any,
) -> str:
    if tokens[idx].nesting == 1:
        return '<section class="kpress-tabs" data-kpress-tabs>\n'
    return "</section>\n"


def _render_tab_container(
    _renderer: Any,
    tokens: list[Token],
    idx: int,
    _options: Any,
    _env: Any,
) -> str:
    if tokens[idx].nesting == 1:
        label = escape(_tab_label(tokens[idx].info), quote=True)
        return f'<section class="kpress-tab-panel" data-kpress-tab-title="{label}">\n'
    return "</section>\n"


def _token_attrs(token: Token) -> list[tuple[str, str | None]]:
    attrs = token.attrs or {}
    return [(str(name), str(value)) for name, value in attrs.items()]


def _image_caption(token: Token) -> str:
    return str(token.attrGet("title") or "").strip()


def _image_attrs(token: Token) -> list[tuple[str, str | None]]:
    standalone_figure = bool(token.meta.get("kpress_figure_image"))
    attrs: list[tuple[str, str | None]] = []
    saw_alt = False
    for name, value in _token_attrs(token):
        normalized = name.lower()
        if normalized == "title" and standalone_figure:
            continue
        if normalized == "alt":
            attrs.append((name, token.content))
            saw_alt = True
        else:
            attrs.append((name, value))
    if not saw_alt:
        attrs.append(("alt", token.content))
    attrs = _append_class(attrs, "kpress-image")
    attrs = _set_attr(attrs, "data-kpress-image", "true")
    if _attr_value(attrs, "loading") is None:
        attrs = _set_attr(attrs, "loading", "lazy")
    return attrs


def _render_image(tokens: list[Token], idx: int, _options: Any, _env: Any) -> str:
    return f"<img{_render_attrs(_image_attrs(tokens[idx]))}>"


def _render_paragraph_open(tokens: list[Token], idx: int, _options: Any, _env: Any) -> str:
    if tokens[idx].meta.get("kpress_figure_image"):
        return '<figure class="kpress-figure" data-kpress-figure="image">\n'
    if tokens[idx].hidden:
        return ""
    return f"<p{_render_attrs(_token_attrs(tokens[idx]))}>"


def _render_paragraph_close(tokens: list[Token], idx: int, _options: Any, _env: Any) -> str:
    if tokens[idx].meta.get("kpress_figure_image"):
        caption = str(tokens[idx].meta.get("kpress_figure_caption") or "").strip()
        figcaption = (
            f'\n<figcaption class="kpress-figcaption">{escape(caption)}</figcaption>'
            if caption
            else ""
        )
        return f"{figcaption}\n</figure>\n"
    if tokens[idx].hidden:
        return ""
    return "</p>\n"


def _standalone_image_child(token: Token) -> Token | None:
    children = token.children or []
    if len(children) != 1 or children[0].type != "image":
        return None
    return children[0]


def _mark_standalone_image_figures(tokens: list[Token]) -> None:
    for idx, token in enumerate(tokens[:-2]):
        if token.type != "paragraph_open":
            continue
        inline = tokens[idx + 1]
        close = tokens[idx + 2]
        if inline.type != "inline" or close.type != "paragraph_close":
            continue
        image = _standalone_image_child(inline)
        if image is None:
            continue
        caption = _image_caption(image)
        token.meta["kpress_figure_image"] = True
        image.meta["kpress_figure_image"] = True
        close.meta["kpress_figure_image"] = True
        if caption:
            close.meta["kpress_figure_caption"] = caption


def _task_checkbox(marker: str) -> Token:
    """The box token for a task *marker*, such as `[ ]` or `[x]`."""

    checked = marker[1] in "xX"
    box = Token(_TASK_CHECKBOX_TOKEN, "input", 0, markup=marker)
    # Disabled in every trust mode: the box shows what the source records, and a
    # disabled checkbox is the one `<input>` the sanitized profile admits.
    box.attrSet("class", "task-list-item-checkbox")
    if checked:
        box.attrSet("checked", "checked")
    box.attrSet("disabled", "disabled")
    box.attrSet("type", "checkbox")
    box.meta["checked"] = checked
    return box


def _take_task_marker(inline: Token) -> str | None:
    """Remove the task marker that opens *inline* and return it, or return None."""

    match = _TASK_MARKER_RE.match(inline.content)
    children = inline.children
    if match is None or not children:
        return None
    marker = match.group(0)[:3]
    first = children[0]
    # A marker that is not plain text, such as `[x]` that the document defines as a
    # link, is not a marker: GitHub shows the link and no box.
    if first.type != "text" or not first.content.startswith(marker):
        return None
    first.content = first.content[len(marker) :]
    if not first.content:
        del children[0]
    inline.content = inline.content[len(marker) :]
    return marker


def _add_kpress_classes(token: Token, *class_names: str) -> None:
    """Append each of *class_names* that *token*'s class lacks, and record it as KPress's.

    `meta["kpress_classes"]` lists, in order, the classes KPress appended, so a consumer
    of the token stream can tell them from the author's, given by attribute syntax.
    """

    classes = str(token.attrGet("class") or "").split()
    added = [str(name) for name in token.meta.get(_KPRESS_CLASSES_META, ())]
    for class_name in class_names:
        if class_name not in classes:
            classes.append(class_name)
            added.append(class_name)
    token.attrSet("class", " ".join(classes))
    token.meta[_KPRESS_CLASSES_META] = added


def _task_lists(state: StateCore) -> None:
    """Give each GitHub task list item a box token, and the item and its list classes.

    The item is a list item whose first paragraph opens with a task marker. Its box is a
    `_TASK_CHECKBOX_TOKEN` in place of the marker; classes already on the item or the list
    (from attribute syntax) are kept.
    """

    tokens = state.tokens
    open_lists: list[Token] = []
    for idx, token in enumerate(tokens):
        if token.type in {"bullet_list_open", "ordered_list_open"}:
            open_lists.append(token)
        elif token.type in {"bullet_list_close", "ordered_list_close"}:
            if open_lists:
                open_lists.pop()
        elif (
            token.type == "inline"
            and idx >= 2
            and tokens[idx - 1].type == "paragraph_open"
            and tokens[idx - 2].type == "list_item_open"
            and open_lists
        ):
            marker = _take_task_marker(token)
            if marker is None:
                continue
            token.children = [_task_checkbox(marker), *(token.children or ())]
            _add_kpress_classes(tokens[idx - 2], "kpress-task", "task-list-item")
            _add_kpress_classes(open_lists[-1], "contains-task-list")


def _markdown_it(*, trust_mode: TrustMode, diagrams: DiagramMode, math: MathMode) -> MarkdownIt:
    # Raw HTML always reaches the renderer; the sanitized mode then runs nh3 over the
    # output as the single authority on what survives
    # (kpress.format.sanitize.sanitize_raw_html).
    md = MarkdownIt("js-default", {"html": True})
    md.core.ruler.after("inline", "kpress_task_lists", _task_lists)
    md.use(footnote_plugin)
    if math != "off":
        install_math_rules(md)
    md.use(container_plugin, name="tabs", render=_render_tabs_container)
    md.use(container_plugin, name="tab", render=_render_tab_container)
    for class_name in _SEMANTIC_CONTAINER_CLASSES:
        md.use(container_plugin, name=class_name)
    md.use(attrs_block_plugin)
    md.use(attrs_plugin, spans=True)

    def render_fence_rule(tokens: list[Token], idx: int, _options: Any, env: Any) -> str:
        token = tokens[idx]
        language = token.info.strip().split(maxsplit=1)[0].lower() if token.info.strip() else ""
        if language == "math" and math != "off" and token.content.strip():
            return f"{_render_math(token.content.strip(), display='display', math=math, env=cast(dict[str, Any], env))}\n"
        return _render_fence(token, diagrams=diagrams)

    def render_math_inline_rule(tokens: list[Token], idx: int, options: Any, env: Any) -> str:
        return _render_math_inline(tokens, idx, options, cast(dict[str, Any], env), math=math)

    def render_math_inline_double_rule(
        tokens: list[Token], idx: int, options: Any, env: Any
    ) -> str:
        return _render_math_inline_double(
            tokens, idx, options, cast(dict[str, Any], env), math=math
        )

    def render_math_block_rule(tokens: list[Token], idx: int, options: Any, env: Any) -> str:
        return _render_math_block(tokens, idx, options, cast(dict[str, Any], env), math=math)

    renderer_rules = cast(Any, md.renderer).rules
    renderer_rules["fence"] = render_fence_rule
    renderer_rules["footnote_ref"] = _render_footnote_ref
    renderer_rules["footnote_block_open"] = _render_footnote_block_open
    renderer_rules["footnote_block_close"] = _render_footnote_block_close
    renderer_rules["footnote_open"] = _render_footnote_open
    renderer_rules["footnote_close"] = _render_footnote_close
    renderer_rules["footnote_anchor"] = _render_footnote_anchor
    renderer_rules["math_inline"] = render_math_inline_rule
    renderer_rules["math_inline_double"] = render_math_inline_double_rule
    renderer_rules["math_block"] = render_math_block_rule
    renderer_rules["image"] = _render_image
    renderer_rules["paragraph_open"] = _render_paragraph_open
    renderer_rules["paragraph_close"] = _render_paragraph_close
    return md


def _plain_inline_text(token: Token) -> str:
    pieces: list[str] = []
    for child in token.children or []:
        if child.type in {"text", "code_inline"}:
            pieces.append(child.content)
        elif child.type in {"softbreak", "hardbreak"}:
            pieces.append(" ")
        elif child.type == "image":
            pieces.append(child.content)
    return "".join(pieces)


# A heading token whose meta holds this key keeps that id instead of a slug: an opt-in
# module's authored anchor (kpress.definitions entries). Authored ids are reserved before
# any slug is made, so an ordinary heading with the same text gets a numbered suffix.
HEADING_ID_META = "kpress_heading_id"


def _add_heading_ids(tokens: list[Token]) -> list[Heading]:
    headings: list[Heading] = []
    slugger = GithubSlugger()
    for token in tokens:
        if token.type == "heading_open" and token.meta.get(HEADING_ID_META):
            slugger.reserve(str(token.meta[HEADING_ID_META]))
    for idx, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        inline = tokens[idx + 1] if idx + 1 < len(tokens) else None
        title = _plain_inline_text(inline) if inline and inline.type == "inline" else ""
        level = int(token.tag.removeprefix("h"))
        authored = token.meta.get(HEADING_ID_META)
        heading_id = str(authored) if authored else slugger.slug(title)
        token.attrSet("id", heading_id)
        headings.append(Heading(level=level, title=title, id=heading_id))
    return headings


def _is_external_http_url(value: str | None) -> bool:
    if not value:
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _protocol_safe_url(value: str | None) -> str:
    if not value:
        return ""
    return f"https:{value}" if value.startswith("//") else value


def _youtube_video_id(value: str | None) -> str | None:
    parsed = urlparse(_protocol_safe_url(value))
    host = parsed.hostname or ""
    normalized_host = host.removeprefix("www.")
    if normalized_host == "youtu.be":
        return next((part for part in parsed.path.split("/") if part), None)
    if host not in _YOUTUBE_HOSTS and normalized_host not in {
        "youtube.com",
        "youtube-nocookie.com",
    }:
        return None
    if parsed.path == "/watch":
        return next(iter(parse_qs(parsed.query).get("v", [])), None)
    if parsed.path.startswith(("/embed/", "/shorts/")):
        return next((part for part in parsed.path.split("/")[2:] if part), None)
    return None


def _youtube_start_seconds(value: str | None) -> str | None:
    parsed = urlparse(_protocol_safe_url(value))
    query = parse_qs(parsed.query)
    raw = next(iter(query.get("start", query.get("t", []))), "")
    if not raw and parsed.fragment.startswith("t="):
        raw = parsed.fragment[2:]
    cleaned = raw[:-1] if raw.endswith("s") else raw
    try:
        seconds = int(float(cleaned))
    except ValueError:
        return None
    return str(seconds) if seconds >= 0 else None


def _render_attrs(attrs: list[tuple[str, str | None]]) -> str:
    rendered: list[str] = []
    for name, value in attrs:
        if value is None:
            rendered.append(name)
        else:
            rendered.append(f'{name}="{escape(value, quote=True)}"')
    return "" if not rendered else " " + " ".join(rendered)


def _attr_value(attrs: list[tuple[str, str | None]], attr_name: str) -> str | None:
    normalized_attr = attr_name.lower()
    return next((value for name, value in attrs if name.lower() == normalized_attr), None)


def _remove_attr(
    attrs: list[tuple[str, str | None]], attr_name: str
) -> list[tuple[str, str | None]]:
    normalized_attr = attr_name.lower()
    return [(name, value) for name, value in attrs if name.lower() != normalized_attr]


def _set_attr(
    attrs: list[tuple[str, str | None]], attr_name: str, attr_value: str
) -> list[tuple[str, str | None]]:
    normalized_attr = attr_name.lower()
    updated: list[tuple[str, str | None]] = []
    replaced = False
    for name, value in attrs:
        if name.lower() == normalized_attr:
            updated.append((name, attr_value))
            replaced = True
        else:
            updated.append((name, value))
    if not replaced:
        updated.append((attr_name, attr_value))
    return updated


def _append_class(
    attrs: list[tuple[str, str | None]], class_name: str
) -> list[tuple[str, str | None]]:
    classes = (_attr_value(attrs, "class") or "").split()
    if class_name not in classes:
        classes.append(class_name)
    return _set_attr(attrs, "class", " ".join(classes))


def _apply_external_link_attrs(attrs: list[tuple[str, str | None]]) -> list[tuple[str, str | None]]:
    href = _attr_value(attrs, "href")
    if not _is_external_http_url(href):
        return attrs

    updated: list[tuple[str, str | None]] = []
    saw_target = False
    saw_rel = False
    for name, value in attrs:
        normalized = name.lower()
        if normalized == "target":
            updated.append((name, "_blank"))
            saw_target = True
            continue
        if normalized == "rel":
            tokens = [] if value is None else value.split()
            for required in ("noopener", "noreferrer"):
                if required not in tokens:
                    tokens.append(required)
            updated.append((name, " ".join(tokens)))
            saw_rel = True
            continue
        updated.append((name, value))
    if not saw_target:
        updated.append(("target", "_blank"))
    if not saw_rel:
        updated.append(("rel", "noopener noreferrer"))
    return updated


def _is_numeric_cell_text(value: str) -> bool:
    # Cell text is collected with entity refs unresolved; unescape first so a
    # minus written as an entity (e.g. &#8722;) is judged as its character.
    text = re.sub(r"\s+", "", unescape(value))
    return bool(_NUMERIC_CELL_RE.fullmatch(text))


class _BufferedCell:
    def __init__(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tag = tag
        self.attrs = attrs
        self.parts: list[str] = []
        self.text_parts: list[str] = []

    def text(self) -> str:
        return "".join(self.text_parts)


class _TableCellRecord:
    """A flushed top-level-table cell awaiting the column-scoped numeric decision
    at ``</table>``: where its opening tag sits in the output, the attrs to rebuild
    it from, and the facts (column, body/header, text class) the decision needs."""

    def __init__(
        self,
        parts_index: int,
        tag: str,
        base_attrs: list[tuple[str, str | None]],
        column_label: str | None,
        column: int,
        is_body: bool,
        is_empty: bool,
        is_numeric: bool,
    ) -> None:
        self.parts_index = parts_index
        self.tag = tag
        self.base_attrs = base_attrs
        self.column_label = column_label
        self.column = column
        self.is_body = is_body
        self.is_empty = is_empty
        self.is_numeric = is_numeric


class _KpressHtmlPostprocessor(HTMLParser):
    def __init__(
        self,
        *,
        table_wide_min_columns: int = TABLE_WIDE_MIN_COLUMNS,
        table_wide_min_row_chars: int = TABLE_WIDE_MIN_ROW_CHARS,
    ) -> None:
        super().__init__(convert_charrefs=False)
        self._table_wide_min_columns = table_wide_min_columns
        self._table_wide_min_row_chars = table_wide_min_row_chars
        self.parts: list[str] = []
        self._table_depth = 0
        self._cell: _BufferedCell | None = None
        self._skip_iframe_depth = 0
        # Per-top-level-table visible header labels plus the current row's column index.
        # ``None`` means no header-backed metadata exists for that position; an empty
        # string is a real, empty header label and still gets an unambiguous index.
        self._table_columns: list[str | None] = []
        self._table_col_index = 0
        # Flushed cells of the current top-level table, kept until </table> so the
        # numeric-column decision can be made over whole columns rather than per cell.
        self._table_cells: list[_TableCellRecord] = []
        self._table_has_span = False
        # Wide-table decision inputs, resolved at the top-level </table>: where the
        # `.kpress-table-wrap` opening div sits in the output (rewritten when the
        # table qualifies as wide), the visible text length of each row, and the
        # widest row's cell count.
        self._table_wrap_index = -1
        self._table_row_chars: list[int] = []
        self._table_max_columns = 0

    def _append(self, value: str) -> None:
        if self._cell:
            self._cell.parts.append(value)
        else:
            self.parts.append(value)

    def _append_text(self, value: str) -> None:
        if self._cell:
            self._cell.text_parts.append(value)

    def _attrs_for_tag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> list[tuple[str, str | None]]:
        if tag in {
            "circle",
            "ellipse",
            "g",
            "line",
            "path",
            "polygon",
            "polyline",
            "rect",
            "svg",
            "text",
            "tspan",
            "use",
        }:
            return [(_SVG_CASED_ATTRIBUTES.get(name, name), value) for name, value in attrs]
        if tag == "a":
            return _apply_external_link_attrs(attrs)
        if tag == "figure":
            return _append_class(attrs, "kpress-figure")
        if tag == "figcaption":
            return _append_class(attrs, "kpress-figcaption")
        if tag == "table":
            return _append_class(attrs, "kpress-table")
        if tag == "img":
            updated = _append_class(attrs, "kpress-image")
            updated = _set_attr(updated, "data-kpress-image", "true")
            if _attr_value(updated, "loading") is None:
                updated = _set_attr(updated, "loading", "lazy")
            return updated
        return attrs

    def _video_placeholder(self, attrs: list[tuple[str, str | None]]) -> str | None:
        src = _attr_value(attrs, "src")
        video_id = _youtube_video_id(src)
        if not video_id:
            return None
        title = (_attr_value(attrs, "title") or "Video").strip() or "Video"
        placeholder_attrs: list[tuple[str, str | None]] = [
            ("type", "button"),
            ("class", "kpress-video-placeholder"),
            ("data-kpress-video-id", video_id),
            ("data-kpress-video-title", title),
            ("aria-label", f"Open video: {title}"),
        ]
        start_seconds = _youtube_start_seconds(src)
        if start_seconds is not None:
            placeholder_attrs.insert(3, ("data-kpress-video-start", start_seconds))
        return (
            f"<button{_render_attrs(placeholder_attrs)}>"
            '<span class="kpress-video-placeholder-action" aria-hidden="true">Play</span>'
            f'<span class="kpress-video-placeholder-title">{escape(title)}</span>'
            "</button>"
        )

    def _flush_cell(self) -> None:
        cell = self._cell
        if not cell:
            return
        if _attr_value(cell.attrs, "colspan") not in (None, "1") or _attr_value(
            cell.attrs, "rowspan"
        ) not in (None, "1"):
            self._table_has_span = True
        column_label = self._column_label_for_cell(cell)
        attrs = cell.attrs
        if column_label is not None:
            attrs = _set_attr(attrs, "data-col", column_label)
            attrs = _set_attr(attrs, "data-col-index", str(self._table_col_index + 1))
        text = cell.text()
        self._cell = None
        if not self._table_row_chars:
            self._table_row_chars.append(0)
        self._table_row_chars[-1] += len(re.sub(r"\s+", " ", unescape(text)).strip())
        self._table_max_columns = max(self._table_max_columns, self._table_col_index + 1)
        self._table_cells.append(
            _TableCellRecord(
                parts_index=len(self.parts),
                tag=cell.tag,
                base_attrs=cell.attrs,
                column_label=column_label,
                column=self._table_col_index,
                is_body=cell.tag.lower() == "td",
                is_empty=not re.sub(r"\s+", "", unescape(text)),
                is_numeric=_is_numeric_cell_text(text),
            )
        )
        self._table_col_index += 1
        self._append(f"<{cell.tag}{_render_attrs(attrs)}>")
        self.parts.extend(cell.parts)
        self._append(f"</{cell.tag}>")

    def _finalize_table_numeric_columns(self) -> None:
        """Column-scoped numeric marking, decided once the whole top-level table has
        been seen: a column is numeric when at least one non-empty body (td) cell
        matches the numeric pattern and no non-empty body cell mismatches (empty
        cells neither qualify nor disqualify). Every cell of a numeric column —
        header included, matching how explicit ``---:`` alignment spans header and
        body — gets ``data-kpress-numeric``; mixed columns get no marks at all and
        keep the default start alignment. Tables using rowspan/colspan are left
        unmarked: spans shift cell positions, so positional column identity is
        unreliable. Every cell is normalized against the decision — an authored
        ``data-kpress-numeric`` on a mixed column or a span table is stripped —
        so the static output matches what the client runtime converges to."""
        records = self._table_cells
        self._table_cells = []
        numeric_columns: set[int] = set()
        if not self._table_has_span:
            disqualified: set[int] = set()
            for record in records:
                if not record.is_body or record.is_empty:
                    continue
                if record.is_numeric:
                    numeric_columns.add(record.column)
                else:
                    disqualified.add(record.column)
            numeric_columns -= disqualified
        for record in records:
            attrs = _remove_attr(record.base_attrs, "data-kpress-numeric")
            stripped = len(attrs) != len(record.base_attrs)
            numeric = record.column in numeric_columns
            if not numeric and not stripped:
                # The emitted opening tag is already correct.
                continue
            if numeric:
                attrs = _set_attr(attrs, "data-kpress-numeric", "true")
            if record.column_label is not None:
                attrs = _set_attr(attrs, "data-col", record.column_label)
                attrs = _set_attr(attrs, "data-col-index", str(record.column + 1))
            self.parts[record.parts_index] = f"<{record.tag}{_render_attrs(attrs)}>"

    def _finalize_table_scale(self) -> None:
        """Wide-table marking, decided once the whole top-level table has been seen:
        the table earns ``data-kpress-table-scale="wide"`` on its wrap div only when
        it is large on BOTH axes — at least ``TABLE_WIDE_MIN_COLUMNS`` columns in its
        widest row AND at least ``TABLE_WIDE_MIN_ROW_CHARS`` visible characters in
        the average row. The CSS keys the wide presentation (bleeding past the
        reading column on wide panes, edge-bleed scrolling on phones) off this mark,
        so smaller tables keep the normal reading-column width. Mirrored by
        static/js/tables.js, which converges late-rendered tables to the same
        decision and is the host threshold-customization seam."""
        if self._table_wrap_index < 0 or self._table_wrap_index >= len(self.parts):
            return
        rows = self._table_row_chars
        average_row_chars = sum(rows) / len(rows) if rows else 0.0
        wide = (
            self._table_max_columns >= self._table_wide_min_columns
            and average_row_chars >= self._table_wide_min_row_chars
        )
        if wide:
            self.parts[self._table_wrap_index] = (
                '<div class="kpress-table-wrap" data-kpress-table-scale="wide">'
            )
        self._table_wrap_index = -1

    def _column_label_for_cell(self, cell: _BufferedCell) -> str | None:
        """Map a cell to its normalized visible header label by column position."""

        index = self._table_col_index
        if cell.tag.lower() == "th":
            label = re.sub(r"\s+", " ", unescape(cell.text())).strip()
            if len(self._table_columns) <= index:
                self._table_columns.extend([None] * (index + 1 - len(self._table_columns)))
            self._table_columns[index] = label
            return label
        if index < len(self._table_columns):
            return self._table_columns[index]
        return None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        normalized_tag = tag.lower()
        if self._skip_iframe_depth:
            if normalized_tag == "iframe":
                self._skip_iframe_depth += 1
            return
        if normalized_tag == "iframe":
            placeholder = self._video_placeholder(attrs)
            if placeholder:
                self._append(placeholder)
                self._skip_iframe_depth = 1
                return
        if not self._cell and normalized_tag in {"td", "th"}:
            self._cell = _BufferedCell(tag, attrs)
            return
        if normalized_tag == "table":
            if self._table_depth == 0:
                self._table_columns = []
                self._table_col_index = 0
                self._table_cells = []
                self._table_has_span = False
                self._table_wrap_index = len(self.parts)
                self._table_row_chars = []
                self._table_max_columns = 0
            self._append('<div class="kpress-table-wrap">')
            self._table_depth += 1
        elif normalized_tag == "tr" and self._table_depth >= 1 and self._cell is None:
            self._table_col_index = 0
            self._table_row_chars.append(0)
        normalized_attrs = self._attrs_for_tag(normalized_tag, attrs)
        self._append(f"<{tag}{_render_attrs(normalized_attrs)}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        normalized_tag = tag.lower()
        if self._skip_iframe_depth:
            return
        if normalized_tag == "iframe":
            placeholder = self._video_placeholder(attrs)
            if placeholder:
                self._append(placeholder)
                return
        if normalized_tag == "table":
            self._append('<div class="kpress-table-wrap">')
        normalized_attrs = self._attrs_for_tag(normalized_tag, attrs)
        self._append(f"<{tag}{_render_attrs(normalized_attrs)} />")
        if normalized_tag == "table":
            self._append("</div>")

    def handle_endtag(self, tag: str) -> None:
        normalized_tag = tag.lower()
        if self._skip_iframe_depth:
            if normalized_tag == "iframe":
                self._skip_iframe_depth -= 1
            return
        if self._cell and normalized_tag == self._cell.tag.lower():
            self._flush_cell()
            return
        self._append(f"</{tag}>")
        if normalized_tag == "table" and self._table_depth > 0:
            self._table_depth -= 1
            self._append("</div>")
            if self._table_depth == 0:
                self._finalize_table_numeric_columns()
                self._finalize_table_scale()

    def handle_data(self, data: str) -> None:
        if self._skip_iframe_depth:
            return
        self._append(data)
        self._append_text(data)

    def handle_entityref(self, name: str) -> None:
        if self._skip_iframe_depth:
            return
        self._append(f"&{name};")
        self._append_text(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if self._skip_iframe_depth:
            return
        self._append(f"&#{name};")
        self._append_text(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        if self._skip_iframe_depth:
            return
        self._append(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        if self._skip_iframe_depth:
            return
        self._append(f"<!{decl}>")

    def handle_pi(self, data: str) -> None:
        if self._skip_iframe_depth:
            return
        self._append(f"<?{data}>")


def _postprocess_html(
    html: str,
    *,
    table_wide_min_columns: int = TABLE_WIDE_MIN_COLUMNS,
    table_wide_min_row_chars: int = TABLE_WIDE_MIN_ROW_CHARS,
) -> str:
    parser = _KpressHtmlPostprocessor(
        table_wide_min_columns=table_wide_min_columns,
        table_wide_min_row_chars=table_wide_min_row_chars,
    )
    parser.feed(html)
    parser.close()
    return "".join(parser.parts)


class _AnchorAuditParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del tag
        self._collect(attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del tag
        self._collect(attrs)

    def _collect(self, attrs: list[tuple[str, str | None]]) -> None:
        element_id = _attr_value(attrs, "id")
        if element_id:
            self.ids.add(element_id)
        anchor_name = _attr_value(attrs, "name")
        if anchor_name:
            self.ids.add(anchor_name)
        href = _attr_value(attrs, "href")
        if href and href.startswith("#") and len(href) > 1 and not href.startswith("#:~:text="):
            self.hrefs.append(href)


def _broken_anchor_diagnostics(html: str) -> list[Diagnostic]:
    parser = _AnchorAuditParser()
    parser.feed(html)
    parser.close()
    diagnostics: list[Diagnostic] = []
    for href in parser.hrefs:
        target = unquote(href[1:])
        if target not in parser.ids:
            diagnostics.append(
                Diagnostic(
                    type="broken_anchor",
                    message=f"Internal link target '{href}' was not found.",
                    location=href,
                )
            )
    return diagnostics


def _footnote_definition_labels(env: dict[str, Any]) -> dict[str, int]:
    footnotes_raw = env.get("footnotes")
    if not isinstance(footnotes_raw, Mapping):
        return {}
    footnotes = cast(Mapping[str, object], footnotes_raw)
    refs_raw = footnotes.get("refs")
    if not isinstance(refs_raw, Mapping):
        return {}
    refs = cast(Mapping[object, object], refs_raw)

    labels: dict[str, int] = {}
    for raw_label, raw_index in refs.items():
        if not isinstance(raw_label, str) or not isinstance(raw_index, int):
            continue
        label = raw_label[1:] if raw_label.startswith(":") else raw_label
        labels[label] = raw_index
    return labels


def _literal_footnote_references(tokens: list[Token]) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        if token.type != "inline":
            continue
        content = _INLINE_CODE_SPAN_RE.sub("", token.content)
        for match in _FOOTNOTE_REF_RE.finditer(content):
            label = match.group(1)
            if label in seen:
                continue
            labels.append(label)
            seen.add(label)
    return labels


def _footnote_diagnostics(tokens: list[Token], env: dict[str, Any]) -> list[Diagnostic]:
    definition_labels = _footnote_definition_labels(env)
    diagnostics: list[Diagnostic] = []
    for label in _literal_footnote_references(tokens):
        if label in definition_labels:
            continue
        diagnostics.append(
            Diagnostic(
                type="missing_footnote",
                message=f"Footnote reference '[^{label}]' has no matching definition.",
                location=f"[^{label}]",
            )
        )
    for label, index in definition_labels.items():
        if index >= 0:
            continue
        diagnostics.append(
            Diagnostic(
                type="unused_footnote",
                message=f"Footnote definition '[^{label}]' is never referenced.",
                location=f"[^{label}]",
            )
        )
    return diagnostics


def _visible_word_count(html: str) -> int:
    """Count whitespace-separated words in rendered HTML's visible text."""

    return len(unescape(_HTML_TAG_RE.sub(" ", html)).split())


def _toc_entries(headings: list[Heading]) -> list[TocEntry]:
    toc_headings = headings
    if headings and headings[0].level == 1 and sum(item.level == 1 for item in headings) == 1:
        toc_headings = headings[1:]
    # Normalize nesting so the TOC is always a proper tree with no gaps. Each entry's
    # depth is one more than its structural parent's, the nearest preceding heading
    # with a smaller tag level. A document whose headings skip a level (an H2 then
    # an H4 with no H3 between) never over-indents, and a heading with no enclosing
    # ancestor (an H3 before the first H2) sits at the top level instead of appearing
    # indented before shallower entries. Depth is positional, not a document-wide rank
    # of the distinct levels present: the same tag can map to different TOC depths in
    # different sections. This is a TOC concern only; the rendered heading tags
    # (<h3> etc.) are unchanged.
    entries: list[TocEntry] = []
    open_sections: list[tuple[int, int]] = []  # (tag level, TOC depth) of open ancestors
    for item in toc_headings:
        while open_sections and open_sections[-1][0] >= item.level:
            open_sections.pop()
        depth = open_sections[-1][1] + 1 if open_sections else 1
        open_sections.append((item.level, depth))
        entries.append(TocEntry(level=depth, title=item.title, href=f"#{item.id}"))
    return entries


def _collect_footnotes(md: MarkdownIt, tokens: list[Token], env: dict[str, Any]) -> list[Footnote]:
    footnotes: list[Footnote] = []
    idx = 0
    while idx < len(tokens):
        token = tokens[idx]
        if token.type != "footnote_open":
            idx += 1
            continue
        ident = _footnote_ident(token)
        content_tokens: list[Token] = []
        idx += 1
        while idx < len(tokens) and tokens[idx].type != "footnote_close":
            if tokens[idx].type != "footnote_anchor":
                content_tokens.append(tokens[idx])
            idx += 1
        html = md.renderer.render(content_tokens, md.options, env).strip()
        footnotes.append(Footnote(id=ident, html=html))
        idx += 1
    return footnotes


def parse_markdown(
    markdown: str,
    *,
    title: str,
    trust_mode: TrustMode = "trusted",
    math: MathMode = "auto",
    diagrams: DiagramMode = "auto",
    extra_tags: Iterable[str] | None = None,
    extra_attributes: Iterable[str] | None = None,
    table_wide_min_columns: int = TABLE_WIDE_MIN_COLUMNS,
    table_wide_min_row_chars: int = TABLE_WIDE_MIN_ROW_CHARS,
    modules: Sequence[RenderModule] = (),
) -> DocumentTree:
    """Parse KPress Markdown into stable, KPress-owned HTML.

    ``extra_tags`` is the host whitelist of additional pass-through HTML tags, unioned
    with the always-on ``<span>``/``<div>`` defaults and admitted under the sanitized
    trust mode (see ``kpress.format.sanitize.sanitize_raw_html``).

    ``modules`` are opt-in render modules (``kpress.format.modules``). Each registers
    its syntax on this render's parser and records usage facts that travel on the tree.
    """

    md = _markdown_it(trust_mode=trust_mode, diagrams=diagrams, math=math)
    module_context = ModuleRenderContext(
        trust_mode=trust_mode,
        math=math,
        extra_tags=tuple(extra_tags or ()),
        extra_attributes=tuple(extra_attributes or ()),
    )
    if modules:
        configure_kblocks(md)
    for module in modules:
        module.configure_markdown(md, module_context)
    env: dict[str, Any] = {}
    tokens = md.parse(markdown, env)
    _mark_standalone_image_figures(tokens)
    headings = _add_heading_ids(tokens)
    footnotes = _collect_footnotes(md, tokens, env)
    html = md.renderer.render(tokens, md.options, env)
    html = _postprocess_html(
        html,
        table_wide_min_columns=table_wide_min_columns,
        table_wide_min_row_chars=table_wide_min_row_chars,
    )

    diagnostics: list[Diagnostic] = []
    diagnostics.extend(_math_diagnostics(env))
    diagnostics.extend(_footnote_diagnostics(tokens, env))
    # Fail closed: everything except the explicit "trusted" opt-out sanitizes, so an
    # out-of-contract trust_mode value can never skip sanitization.
    if trust_mode != "trusted":
        html, html_diagnostics = sanitize_raw_html(
            html,
            trust_mode,
            extra_tags=module_context.extra_tags,
            extra_attributes=module_context.extra_attributes,
        )
        diagnostics.extend(html_diagnostics)
        # Each note is rendered again apart from the body, so it is sanitized the same
        # way. The body holds the same notes, so its diagnostics already name what went.
        footnotes = [
            replace(
                note,
                html=sanitize_raw_html(
                    note.html,
                    trust_mode,
                    extra_tags=module_context.extra_tags,
                    extra_attributes=module_context.extra_attributes,
                )[0],
            )
            for note in footnotes
        ]
    usage = collected_usage(env)
    for module in modules:
        if module.module_id in usage:
            html = module.finalize_html(html, usage[module.module_id], module_context)
    diagnostics.extend(collected_diagnostics(env))
    for module in modules:
        if module.module_id in usage:
            diagnostics.extend(usage[module.module_id].diagnostics)
    diagnostics.extend(_broken_anchor_diagnostics(html))

    toc = _toc_entries(headings)
    return DocumentTree(
        title=title,
        html=html.rstrip(),
        profile="document",
        headings=headings,
        toc=toc,
        footnotes=footnotes,
        diagnostics=diagnostics,
        has_math=bool(env.get("kpress_has_math")),
        word_count=_visible_word_count(html),
        module_usage=usage,
    )
