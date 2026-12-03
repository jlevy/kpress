"""Typed document format models for KPress."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, cast

from kpress.errors import KPressInvalidRequestError, KPressPublishError
from kpress.models import PrintProfile, ThemeMode

if TYPE_CHECKING:
    from kpress.format.assets import AssetManifest
    from kpress.format.modules import ModuleUsage, RenderModule

DocumentProfile = PrintProfile
# Trust modes: do we trust the person who wrote the content? See "The Document
# Dialect and Trust Modes" in docs/kpress-design.md for the threat model and the
# entry-point → mode mapping.
TrustMode = Literal["trusted", "sanitized"]
TocOutlineMode = Literal["adaptive", "collapsed", "expanded"]
TocMode = Literal["off", "auto", "on"]
# Whether the wide band's TOC sidebar track is a consequence of the TOC or a
# fixed part of the layout. See RenderOptions.toc_rail.
TocRail = Literal["auto", "reserved"]
MathMode = Literal["off", "auto"]
# Which fences render as diagram figures. "auto" draws ```mermaid fences as Mermaid
# figures and ```svg fences as sanitized inline SVG; "mermaid" draws only Mermaid
# fences and leaves ```svg fences as highlighted code, as GitHub does; "off" leaves
# both as code.
DiagramMode = Literal["off", "auto", "mermaid"]
FontMode = Literal["custom", "system"]
ProseFont = Literal["serif", "sans"]
MathTextFont = Literal["prose", "katex"]
# Which family draws code: the shipped Planetaire Mono Text subsets, or the
# platform's own mono stack. See RenderOptions.mono_font.
MonoFont = Literal["planetaire", "system"]
# The Planetaire styles KPress vendors, named as `mono_weights` names them.
# devtools/subset_mono.py generates one subset and one stylesheet per entry.
MonoWeight = Literal["regular", "bold", "italic", "bold-italic", "medium", "semibold", "extrabold"]
#: Declaration order, so a stylesheet list is deterministic whatever order a host
#: wrote its weights in. Mirrors devtools/subset_mono.py's SOURCES.
MONO_WEIGHT_ORDER: tuple[MonoWeight, ...] = (
    "regular",
    "bold",
    "italic",
    "bold-italic",
    "medium",
    "semibold",
    "extrabold",
)
#: What a document declares when a host says nothing: every style the stylesheets ask
#: for. `code` and the highlighter's keywords resolve to upright and bold; `syntax.css`
#: sets comments italic and docstrings italic-and-700, so all four are reachable from
#: default markup, and a style a rule asks for and this list withholds is drawn by
#: synthesis -- outlines no foundry drew, which is the rule this feature exists to keep.
#:
#: Declaring is not loading. A browser fetches a declared face only when a glyph
#: resolves to it, so the cost of a declaration falls on the page that uses the style
#: and on no other. Measured with all four declared: a prose page with no code fetches
#: nothing and leaves all four `unloaded`; a page of Python fetches 400-italic for its
#: comments and leaves 700-italic `unloaded`, because Pygments' Python lexer emits no
#: italic-and-700 token -- a page of C, whose `#include` does, fetches that one too.
#: KPress declares four PT Serif faces on the same reasoning.
#:
#: What declaring buys is that no glyph is invented. In print it takes the synthesized
#: shear runs on a page to zero, for 40% to 73% more mono font-program bytes in the PDF
#: (+5.5 KB to +9.3 KB across fixtures from 12 to 1,497 syntax tokens), part of which
#: comes back as the regular subset shrinks and those glyphs leave it. Slant synthesis
#: at least stays Type0; weight synthesis does not, and puts Type 3 outlines in the PDF.
#:
#: Every style stays selectable: a host that wants fewer names them in `mono_weights`,
#: subject to the synthesis check in `publish/config.py`.
DEFAULT_MONO_WEIGHTS: tuple[MonoWeight, ...] = (
    "regular",
    "bold",
    "italic",
    "bold-italic",
)
AssetMode = Literal["hosted", "linked", "hashed", "inline"]
AssetPolicy = Literal["none", "auto", "all"]
OptimizerMode = Literal["none", "full"]


@dataclass(frozen=True)
class Diagnostic:
    """Stable render/build diagnostic."""

    type: str
    message: str
    severity: Literal["info", "warning", "error"] = "warning"
    location: str | None = None

    def as_dict(self) -> dict[str, str]:
        out = {"type": self.type, "message": self.message, "severity": self.severity}
        if self.location:
            out["location"] = self.location
        return out


@dataclass(frozen=True)
class Heading:
    """Heading discovered while normalizing a document."""

    level: int
    title: str
    id: str


@dataclass(frozen=True)
class TocEntry:
    """TOC entry emitted for a heading.

    ``level`` is the entry's structural TOC depth (from 1), not the heading's tag
    level: each entry sits one level under its nearest preceding shallower heading,
    so the TOC always forms a proper tree.
    """

    level: int
    title: str
    href: str


@dataclass(frozen=True)
class Footnote:
    """Footnote definition after Markdown normalization."""

    id: str
    html: str


@dataclass(frozen=True)
class DocumentInput:
    """Normalized document payload passed into KPress formatting."""

    title: str
    source_text: str
    source_path: str
    logical_path: str | None = None
    body_markdown: str | None = None
    # HTML the host has already rendered, used as the body instead of Markdown. It is
    # not trusted for being host-supplied: `trust_mode` governs it as it governs
    # rendered Markdown, so in `sanitized` mode it is sanitized the same way.
    body_html: str | None = None
    frontmatter: dict[str, Any] = field(default_factory=dict)
    sidematter: dict[str, Any] = field(default_factory=dict)
    frontmatter_error: str | None = None
    profile: DocumentProfile = "document"
    document_profile: DocumentProfile = "document"
    trust_mode: TrustMode = "trusted"
    host: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def path(self) -> Path:
        return Path(self.source_path)


@dataclass(frozen=True)
class RenderOptions:
    """Host-neutral render options for a KPress fragment or page."""

    profile: DocumentProfile = "document"
    print_profile: PrintProfile = "document"
    view: str = "document"
    host: str | None = None
    # Standalone page-shell/bootstrap state only; fragment SSR is theme-agnostic.
    theme_mode: ThemeMode = "system"
    font_mode: FontMode = "custom"
    # Site default for the reading-font chooser: the serif reading face or the
    # sans stack. Stamped as data-kpress-prose-font on <html> by the standalone
    # page, where the pre-paint bootstrap and the settings widget read it as
    # the unstored default; a reader's persisted choice (kpress.proseFont)
    # still wins. Deliberately NOT stamped on the .kpress wrapper: the wrapper
    # selector would tie with the root one and the reader could never switch
    # back. Embedding hosts stamp their own root attribute instead.
    prose_font: ProseFont = "serif"
    # Which faces draw the letters and digits inside KaTeX mathematics. "prose"
    # draws the Latin letters and digits from the reading face (PT Serif), in
    # every weight and style, and scales KaTeX's Greek to it, with KaTeX laid
    # out from matching metrics; operators, relations, delimiters and the rest
    # stay in the KaTeX faces. "katex" keeps KaTeX's own faces throughout.
    # Stamped as data-kpress-math-text on <html> by the standalone page shell
    # only; fragments bake no attribute and the CSS reads the absence of the
    # attribute as "prose" (the feature is on by default), so an embedding host
    # that wants KaTeX's faces stamps data-kpress-math-text="katex" on its own
    # root. Independent of prose_font: the reader's serif/sans reading choice
    # does not change the math face. See "Math Text Face" in
    # docs/kpress-design.md.
    math_text_font: MathTextFont = "prose"
    # Which family draws code. "planetaire" (the default) leads
    # --kpress-font-mono with the shipped Planetaire Mono Text subsets, so a
    # document sets code in the same face on every machine and a printed page
    # embeds it. "system" hands code back to the platform stack (ui-monospace,
    # SFMono-Regular, Menlo, Consolas, monospace) AND drops every Planetaire
    # face from the asset manifest, so nothing is fetched, copied, or inlined.
    # That asset consequence is why this is a render option and not only a CSS
    # switch. Stamped as data-kpress-mono-font on <html> by the standalone page
    # shell only; fragments bake no attribute and the CSS reads the absence of
    # the attribute as "planetaire", so an embedding host that wants the
    # platform mono stamps data-kpress-mono-font="system" on its own root and
    # passes the same value here so the faces are pruned. Independent of
    # font_mode: font_mode="system" is a display switch that leaves the asset
    # set alone, the way it does for PT Serif. See "Mono Face" in
    # docs/kpress-design.md.
    mono_font: MonoFont = "planetaire"
    # Which Planetaire styles the document declares. Only declared faces exist
    # in the stylesheet, so a page copies and links only what was enabled, and
    # fetches only the subset of that its own code reaches. A style a rule asks
    # for and this list withholds is drawn by synthesis, so the two axes the
    # default stylesheets use -- weight and slant -- must both be covered:
    # __post_init__ below and publish/config.py both reject a set that would
    # leave either synthesized, through the one message
    # format.assets.mono_weights_rejection writes, and italic and bold-italic
    # are added and dropped as a pair. The three extra
    # weights (medium, semibold, extrabold) are opt-in and synthesize nothing.
    # Order does not matter: the manifest emits MONO_WEIGHT_ORDER. Ignored when
    # mono_font is "system".
    mono_weights: tuple[MonoWeight, ...] = DEFAULT_MONO_WEIGHTS
    # Content card: render the reading column as a bordered sheet floating over
    # the page (textpress's long-text card; chrome only appears at md+ widths).
    # Stamped as data-kpress-card on the document article; the CSS lives in
    # components.css "Content card". On by default; pass False (or
    # `format.content_card: false`) for the flat full-bleed page.
    content_card: bool = True
    # Named palette preset. "neutral" is the default (no overrides); "warm"
    # applies the tan-paper ramp. Stamped as data-kpress-palette on <html> by the
    # page shell only -- fragments bake no palette attribute (theme-agnostic SSR);
    # an embedding host stamps the attribute on its own theme scope. Hosts may
    # still override any individual --kpress-doc-* token on top.
    palette: str = "neutral"
    # Standalone page-shell/bootstrap state only; fragment SSR ignores this value.
    resolved_theme: Literal["light", "dark"] = "light"
    # Include the standalone theme resolver in the browser asset manifest.
    # None follows the render surface: pages include it and fragments omit it.
    include_theme_resolver: bool | None = None
    asset_url_prefix: str = "/kpress-static/"
    asset_mode: AssetMode = "hosted"
    # Asset-selection policy for the returned typed manifest. "auto" includes
    # the base styles/fonts plus only browser modules required by the rendered
    # surface and features; "none" returns an empty manifest; "all" returns the
    # complete reader closure.
    asset_policy: AssetPolicy = "auto"
    include_toc: TocMode = "auto"
    # "auto" earns a TOC only by clearing BOTH thresholds. Either alone admits
    # documents a TOC does not help: a heading count alone gives one to a
    # half-screen note whose every section is already visible, and a word count
    # alone gives one to a long unbroken essay with three headings. A reader
    # needs a TOC when the document is long enough to scroll past and divided
    # finely enough that scrolling is a poor way to reach a part of it.
    #
    # 7 headings is the first count that reliably outruns a screen of nav.
    # 800 words is between one and two printed pages -- past the point where a
    # reader can take in the shape of the document by scrolling it once.
    # A host that wants the old always-on-for-4-headings behavior sets
    # toc_min_words=0 and toc_min_headings=4.
    toc_min_headings: int = 7
    toc_min_words: int = 800
    # Wide band (>= 70rem of pane width) only: whether the TOC sidebar track is
    # part of the layout or a consequence of the TOC.
    #
    # "auto" (the default, and the historical behavior) grids the reading column
    # beside the sidebar only when a TOC was actually rendered. A document under
    # toc_min_headings gets no TOC and therefore no grid, so it falls back to the
    # centred, measure-capped single column — a different horizontal position
    # AND a narrower measure than its longer neighbours. Readers moving between
    # documents see the prose jump sideways and change width.
    #
    # "reserved" holds the rail open whenever TOCs are enabled at all
    # (include_toc != "off"), so the reading column keeps one position and one
    # measure whether or not the heading count earned a sidebar. The TOC itself
    # is still omitted — only the empty track remains. Browsers and multi-page
    # sites want this; a single standalone document usually does not.
    #
    # Stamped as data-kpress-toc-rail="reserved" on the layout wrapper in the
    # held-open-but-empty case; a rendered TOC needs no stamp because the CSS
    # already keys off the nav. See the "Document layout + Table of Contents"
    # block in format/static/css/components.css.
    toc_rail: TocRail = "auto"
    # Collapsible TOC: deepest normalized TOC depth (TocEntry.level, 1-based;
    # in the common one-H1-title document depth 1 is H2) that stays visible
    # when collapsed. None uses the shallowest emitted level. YAML and dynamic
    # requests validate explicit depths as integers >= 1.
    toc_collapse_depth: int | None = None
    # Without an explicit toc_mode, True selects adaptive and False selects
    # collapsed. Expanded starts fully open and returns to adaptive on collapse.
    toc_expand_on_scroll: bool = True
    toc_mode: TocOutlineMode | None = field(default=None, kw_only=True)
    # The document profile renders an <h1> doc header from the title. Hosts
    # that already show the title in their own chrome (e.g. an embedding app's
    # file header) pass False to suppress it, rather than hiding it with host CSS.
    show_doc_header: bool = True
    # Render frontmatter as a collapsible "Metadata" disclosure. Sites that treat
    # frontmatter as build-only metadata (not reader-facing) pass False to omit it.
    show_frontmatter: bool = True
    math: MathMode = "auto"
    diagrams: DiagramMode = "auto"
    # Wide-table cutoff (see TABLE_WIDE_MIN_* in format/markdown.py): a table
    # is stamped data-kpress-table-scale="wide" — earning the wide presentation
    # (bleed past the reading column on wide panes, edge-bleed scroll on
    # phones) — only when its widest row has at least this many columns AND its
    # average row carries at least this many visible characters. Hosts tune the
    # static render here; the client runtime mirrors the same defaults and is
    # tuned via kpress.behaviors.configure("tables", {...}).
    table_wide_min_columns: int = 6
    table_wide_min_row_chars: int = 100
    # Whitelist of additional pass-through HTML/XML tag names the host activates
    # (config: format.html.extra_tags). Unioned with the always-on <span>/<div> defaults
    # and admitted under the sanitized trust mode, carrying class/data-* (never
    # style/on*/unsafe URLs). See kpress.contract.PUBLIC_PASS_THROUGH_TAGS. Empty by
    # default: with no extra tags, output is unchanged.
    extra_tags: tuple[str, ...] = ()
    # Extra inert attribute names (config: format.html.extra_attributes) admitted on
    # whitelist-only pass-through tags alongside class/data-* — semantic names like
    # `kind` or `term`. Validated against a forbidden set (never on*/style/URL-bearing/
    # DOM-identity names). Standard HTML tags keep their fixed policy. Empty by default.
    extra_attributes: tuple[str, ...] = ()
    printable: bool = True
    # Widget presence + opaque config map (the extension model's layer D; see
    # docs/kpress-design.md "Extension and Injection Model"). Keys are widget ids;
    # values are "on" | "off" | "auto" | bool | a config dict (dict implies on).
    # KPress never interprets the config — it is serialized verbatim into the
    # #kpress-page-model block for the widget's own JS (schema-with-the-code).
    # Defaults merge under this map (settings is on unless turned off here).
    widgets: dict[str, Any] = field(default_factory=dict)
    # Optional document-tree transform (a callable, never serialized): applied
    # right after parsing. The parsed tree's `toc` (and the page-model headings
    # derived from it) is ALREADY computed at that point — a transform that
    # adds or changes headings must rebuild `tree.toc` itself (see the
    # transform-tree test for the pattern). Threaded from
    # BuildExtensions.transform_tree by the publisher.
    transform_tree: Callable[[DocumentTree], DocumentTree] | None = None
    # Opt-in alpha modules (see kpress.format.modules and docs/modules/): each one adds
    # its own syntax, markup, and page-scoped assets, and only a document that uses it
    # changes. Empty by default, which renders exactly as KPress did without modules.
    modules: tuple[RenderModule, ...] = ()
    # Page chrome slots: opaque site-owned HTML emitted verbatim by render_page
    # (head extra inside <head>; header/footer wrapped in .kpress-site-header /
    # .kpress-site-footer). KPress styles the wrappers but never interprets the
    # content; empty slots emit nothing.
    head_extra_html: str = ""
    header_html: str = ""
    footer_html: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Refuse a mono set that would leave a style for the browser to invent.

        The same gate `format.mono_weights` meets at config load, in the same
        words. It lived only in `publish/config.py`, so `kpress build --config`
        refused `mono_weights=("regular",)` while
        `RenderOptions(mono_weights=("regular",))` accepted it and shipped the
        `/Type3` PDF the gate exists to prevent -- and every other entry point
        (export, render request, an embedding host's own call) builds its
        options here rather than through the YAML surface.

        Deferred import: `kpress.format.assets` imports this module, so the mono
        helpers cannot be named at module scope.
        """

        from kpress.format.assets import mono_weights_rejection
        from kpress.format.modules import validate_modules

        validate_modules(self.modules)
        rejection = mono_weights_rejection(self.mono_weights, mono_font=self.mono_font)
        if rejection is not None:
            raise KPressInvalidRequestError(rejection)


# Built-in widget defaults, merged UNDER a host's widgets map: the settings
# gear ships on unless the host turns it off (widgets={"settings": "off"}).
DEFAULT_WIDGETS: dict[str, Any] = {"settings": "on"}


def parse_widgets(value: object) -> dict[str, Any]:
    """Normalize a widgets map: presence scalars + opaque config dicts.

    Each value becomes "on" | "off" | "auto" (bools normalize to on/off) or
    passes through verbatim as the widget's config dict (which implies on).
    Anything else fails loudly — consistent with the strict format.math /
    asset_mode stance: a typo must not silently ship different
    chrome than the operator intended. Every dialect (YAML ``format.widgets``,
    typed configs, dynamic ``KPressRenderRequest.widgets``) runs this so all
    surfaces publish identical widget data.
    """

    widgets: dict[str, Any] = {}
    raw_map: Mapping[object, object] = (
        cast("Mapping[object, object]", value) if isinstance(value, Mapping) else {}
    )
    for widget_id, raw in raw_map.items():
        if isinstance(raw, bool):
            widgets[str(widget_id)] = "on" if raw else "off"
        elif (isinstance(raw, str) and raw in {"on", "off", "auto"}) or isinstance(raw, dict):
            widgets[str(widget_id)] = raw
        else:
            msg = (
                f"Invalid format.widgets value for {widget_id!r}: {raw!r}; "
                f"expected 'on', 'off', 'auto', a boolean, or a config mapping"
            )
            raise KPressPublishError(msg)
    return widgets


def resolve_widgets(widgets: Mapping[str, Any], *, include_defaults: bool = True) -> dict[str, Any]:
    """Resolve a widget presence map: optional defaults under host values, "off" removed.

    Values pass through verbatim (a dict is the widget's opaque config and
    implies on; "on"/"auto"/True are presence markers). KPress never interprets
    configs — they ride the #kpress-page-model block (or the dynamic render
    payload) to the widget's own JS.
    """

    defaults = DEFAULT_WIDGETS if include_defaults else {}
    merged: dict[str, Any] = {**defaults, **dict(widgets)}
    # Only explicit off markers remove a widget: `value not in ("off", False)`
    # would also drop integer 0 via `0 == False`.
    return {
        widget_id: value
        for widget_id, value in merged.items()
        if not (value is False or value == "off")
    }


@dataclass(frozen=True)
class DocumentTree:
    """Normalized document tree used by renderers and tests."""

    title: str
    html: str
    profile: DocumentProfile
    headings: list[Heading] = field(default_factory=list)
    toc: list[TocEntry] = field(default_factory=list)
    footnotes: list[Footnote] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    has_math: bool = False
    # Words of visible rendered text, the length half of the TOC threshold
    # (see RenderOptions.toc_min_words). Zero for trees built outside the
    # Markdown parser, which is the source profile's raw-source path.
    word_count: int = 0
    # Usage facts recorded by opt-in modules during this render, keyed by module id
    # (see kpress.format.modules). Absent ids mean the document did not use the module.
    module_usage: dict[str, ModuleUsage] = field(default_factory=dict)


@dataclass(frozen=True)
class RenderedDocument:
    """Rendered KPress fragment returned to dynamic hosts."""

    html: str
    profile: PrintProfile
    assets: AssetManifest
    printable: bool = True
    diagnostics: list[Any] = field(default_factory=list)
    toc: list[TocEntry] = field(default_factory=list)
    has_math: bool = False


@dataclass(frozen=True)
class RenderedPage:
    """Complete HTML page rendered by KPress."""

    html: str
    profile: PrintProfile
    title: str
    assets: AssetManifest
    diagnostics: list[Any] = field(default_factory=list)
    has_math: bool = False


# Host-facing alias for the dynamic render result type.
RenderResult = RenderedDocument
