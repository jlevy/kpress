"""Core KPress document format primitives."""

from __future__ import annotations

from kpress.format.assets import (
    AssetManifest,
    AssetRef,
    materialize_package_assets,
    read_package_text,
)
from kpress.format.markdown import parse_markdown
from kpress.format.model import (
    AssetMode,
    AssetPolicy,
    Diagnostic,
    DiagramMode,
    DocumentInput,
    DocumentProfile,
    DocumentTree,
    Footnote,
    Heading,
    MathMode,
    MathTextFont,
    MonoFont,
    MonoWeight,
    RenderedDocument,
    RenderedPage,
    RenderOptions,
    RenderResult,
    TocEntry,
    TocMode,
    TocOutlineMode,
    TocRail,
    TrustMode,
)
from kpress.format.render import render_document_from_text, render_fragment, render_page
from kpress.format.theme import FontSpec, ResolvedTheme, ThemeSpec, normalize_theme_mode

__all__ = [
    "AssetManifest",
    "AssetMode",
    "AssetPolicy",
    "AssetRef",
    "Diagnostic",
    "DiagramMode",
    "DocumentInput",
    "DocumentProfile",
    "DocumentTree",
    "FontSpec",
    "Footnote",
    "Heading",
    "MathMode",
    "MathTextFont",
    "MonoFont",
    "MonoWeight",
    "RenderedDocument",
    "RenderedPage",
    "RenderOptions",
    "RenderResult",
    "ResolvedTheme",
    "ThemeSpec",
    "TocEntry",
    "TocMode",
    "TocOutlineMode",
    "TocRail",
    "TrustMode",
    "materialize_package_assets",
    "normalize_theme_mode",
    "parse_markdown",
    "read_package_text",
    "render_document_from_text",
    "render_fragment",
    "render_page",
]
