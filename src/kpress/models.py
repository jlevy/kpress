"""Public KPress runtime data models."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

PrintProfile = Literal["document", "source", "table", "tree", "plain"]
ThemeMode = Literal["system", "light", "dark"]
# Mirror format.model.TocRail / TocMode. Declared here rather than imported so
# the host request models stay independent of the format package, as
# PrintProfile and ThemeMode already are; runtime.py membership-checks the
# values either way.
TocRail = Literal["auto", "reserved"]
TocOutlineMode = Literal["adaptive", "collapsed", "expanded"]
TocMode = Literal["auto", "on", "off"]
# Mirror format.model.DiagramMode, for the same reason;
# tests/test_dynamic_diagrams.py asserts the mirror.
DiagramMode = Literal["off", "auto", "mermaid"]
# Mirror format.model.MonoFont / MonoWeight / DEFAULT_MONO_WEIGHTS, for the same
# reason as the two above. tests/test_public_contract.py asserts the mirror against
# the format package, so the two cannot drift apart silently.
MonoFont = Literal["planetaire", "system"]
MonoWeight = Literal["regular", "bold", "italic", "bold-italic", "medium", "semibold", "extrabold"]
DEFAULT_MONO_WEIGHTS: tuple[MonoWeight, ...] = ("regular", "bold", "italic", "bold-italic")


@dataclass(frozen=True)
class KPressAsset:
    """Resolved KPress package asset ready for a host response."""

    content: bytes
    media_type: str
    etag: str
    cache_control: str = "no-cache"


@dataclass(frozen=True)
class KPressRenderRequest:
    """Normalized dynamic render request accepted by KPress hosts."""

    source_text: str
    source_path: str
    kind: str
    view: str
    ext: str
    mtime_hash: str
    size: int
    frontmatter: dict[str, Any] = field(default_factory=dict)
    frontmatter_error: str | None = None
    profile: str | None = None
    # Embedded hosts own theme state by default; opt in only when KPress should
    # register its standalone resolver over the host page.
    include_theme_resolver: bool = False
    host: str = "host"
    asset_url_prefix: str = "/kpress-static/"
    # Hosts that show the document title in their own chrome suppress the
    # rendered <h1> doc header (default keeps it, as standalone pages want it).
    show_doc_header: bool = True
    # TOC presence — the dynamic-path counterpart of RenderOptions.include_toc
    # and its two "auto" thresholds. A host that embeds a document inside its
    # own navigation (a README shown in a folder summary, say) passes "off":
    # the surrounding chrome is the navigation there, and a second one inside
    # the embed competes with it. Validated as a closed choice.
    include_toc: TocMode = "auto"
    toc_min_headings: int = 7
    toc_min_words: int = 800
    # Collapsible TOC — the dynamic-path counterpart of
    # RenderOptions.toc_collapse_depth / toc_expand_on_scroll, so a host's
    # embeds follow the same sections as its static publications. The default
    # depth is the shallowest emitted level, and the default mode is adaptive.
    toc_collapse_depth: int | None = None
    toc_expand_on_scroll: bool = True
    toc_mode: TocOutlineMode | None = field(default=None, kw_only=True)
    # Wide-band TOC rail — the dynamic-path counterpart of RenderOptions.toc_rail.
    # "reserved" keeps the reading column in the sidebar layout's position and
    # measure on documents that earned no TOC, which is what a browsing host
    # showing one document after another wants; "auto" (default) preserves the
    # centred single-column fallback. Validated as a closed choice.
    toc_rail: TocRail = "auto"
    # Widget presence + opaque config map (same shape as format.widgets);
    # echoed in the render payload so host-mounted widgets read the same
    # config the standalone page model carries.
    widgets: dict[str, Any] = field(default_factory=dict)
    # Whitelist of additional pass-through HTML/XML tag names — the dynamic-path
    # counterpart of RenderOptions.extra_tags / format.html.extra_tags, so a host
    # admits the same tags in embeds that its static publish admits and one document
    # renders identically both ways. Same policy (unioned with <span>/<div>, carrying
    # class/data-* only) and validated by the sanitizer (shape + forbidden set).
    extra_tags: tuple[str, ...] = ()
    # Extra inert attribute names admitted on whitelist-only pass-through tags —
    # the counterpart of RenderOptions.extra_attributes / format.html.extra_attributes,
    # so embeds and exports carry the same attribute policy as static publish.
    extra_attributes: tuple[str, ...] = ()
    # Which family draws code, and which of its styles the document declares — the
    # counterpart of RenderOptions.mono_font / mono_weights. A host that publishes
    # without the vendored mono face has to be able to embed without it too.
    mono_font: MonoFont = "planetaire"
    mono_weights: tuple[MonoWeight, ...] = DEFAULT_MONO_WEIGHTS
    # Which fences draw as diagrams — the dynamic-path counterpart of
    # RenderOptions.diagrams. A host showing GitHub content passes "mermaid", which
    # leaves ```svg fences as highlighted code, as GitHub does. Validated as a
    # closed choice.
    diagrams: DiagramMode = "auto"


@dataclass(frozen=True)
class KPressExportRequest:
    """Request to render a KPress document into a publishable artifact."""

    path: str
    kind: str
    view: str
    source_text: str | None = None
    print_profile: PrintProfile = "document"
    theme_mode: ThemeMode = "system"
    export_mode: Literal["page", "single-file", "static-hosted", "hashed-static-hosted", "pdf"] = (
        "page"
    )
    asset_mode: Literal["linked", "inline", "hashed"] = "linked"
    optimize: bool = False
    destination: str | Path | None = None
    # Whitelist of additional pass-through HTML/XML tag names — same contract as
    # KPressRenderRequest.extra_tags, so a single-document export admits the same
    # tags as the host's static builds and embeds.
    extra_tags: tuple[str, ...] = ()
    # Extra inert attribute names admitted on whitelist-only pass-through tags —
    # the counterpart of RenderOptions.extra_attributes / format.html.extra_attributes,
    # so embeds and exports carry the same attribute policy as static publish.
    extra_attributes: tuple[str, ...] = ()
    # Which family draws code, and which of its styles the document declares — the
    # counterpart of RenderOptions.mono_font / mono_weights. Without these an export
    # (`--pdf` included) always shipped the vendored face with no way to decline it,
    # while a static publish of the same document could set format.mono_font: system.
    mono_font: MonoFont = "planetaire"
    mono_weights: tuple[MonoWeight, ...] = DEFAULT_MONO_WEIGHTS
