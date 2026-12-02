"""Alpha contract for the opt-in ``kpress.definitions`` module.

Everything named here is an alpha surface. It may change in a minor KPress release,
and it is deliberately not part of the stable surface pinned in ``kpress.contract``.
The constants below still pin the alpha surface for tests, so a change to it is a
deliberate edit here rather than an accident elsewhere.
"""

from __future__ import annotations

MODULE_ID = "definitions"
STABILITY = "alpha"

# The JSON interchange version this module reads and writes.
SCHEMA_VERSION = 1

PUBLIC_API = (
    "DIAGNOSTIC_CODES",
    "MODULE_ID",
    "SCHEMA_VERSION",
    "STABILITY",
    "Alternate",
    "DefinitionDiagnostic",
    "DefinitionEntry",
    "DefinitionGroup",
    "DefinitionSet",
    "DefinitionsModule",
    "KPressDefinitionsError",
    "SourceRef",
    "check_definitions",
    "check_definitions_file",
    "expected_defined_forms",
    "load_definitions",
    "parse_definitions",
)

# Every diagnostic code the loader and checker can emit, grouped by the stage that
# emits it. Codes are stable kebab-case identifiers; messages are not.
LOAD_DIAGNOSTIC_CODES = (
    "invalid-json",
    "duplicate-key",
    "unsupported-version",
    "invalid-shape",
    "missing-field",
    "unknown-field",
)
SEMANTIC_DIAGNOSTIC_CODES = (
    "invalid-id",
    "duplicate-id",
    "duplicate-group",
    "unknown-group",
    "unknown-related",
    "self-related",
    "empty-text",
    "invalid-alternate",
    "invalid-url",
)
EMPHASIS_DIAGNOSTIC_CODES = (
    "emphasis-format",
    "emphasis-missing",
    "emphasis-extra",
    "emphasis-mismatch",
    "raw-html-emphasis",
)
DIAGNOSTIC_CODES = (
    *LOAD_DIAGNOSTIC_CODES,
    *SEMANTIC_DIAGNOSTIC_CODES,
    *EMPHASIS_DIAGNOSTIC_CODES,
)

# Entry, group, and related ids: lowercase ASCII words joined by single hyphens.
ID_PATTERN = r"[a-z0-9]+(?:-[a-z0-9]+)*"

# Alternate kinds, in the order the defining sentence lists them.
ALTERNATE_KINDS = ("abbreviation", "alias")

# --- Rendering (DefinitionsModule) -------------------------------------------------------

DEFINITIONS_STYLESHEET = "modules/definitions/definitions.css"
PREVIEW_SCRIPT = "modules/definitions/preview.js"
PUBLIC_ASSETS = (DEFINITIONS_STYLESHEET, PREVIEW_SCRIPT)

# The browser behavior id preview.js registers with the KPress runtime.
PREVIEW_BEHAVIOR_ID = "definition-preview"

PUBLIC_CSS_CLASSES = (
    "kpress-glossary",
    "kpress-term",
    "kpress-term-definition",
    "kpress-term-link",
    "kpress-term-preview",
    "kpress-term-preview-actions",
    "kpress-term-preview-anchor",
    "kpress-term-preview-text",
    "kpress-term-previews",
    "kpress-term-related",
    "kpress-term-sources",
    "kpress-term-teaching",
)

PUBLIC_DATA_ATTRIBUTES = (
    "data-kpress-term",
    "data-kpress-term-href",
    "data-kpress-term-label",
    "data-kpress-term-preview",
    "data-kpress-term-previews",
)

# Render diagnostics (DocumentTree / RenderedDocument ``diagnostics`` types), distinct
# from the checker's DIAGNOSTIC_CODES above.
RENDER_DIAGNOSTIC_TYPES = (
    "invalid_definition_block",
    "term_anchor_collision",
    "term_entry_missing",
    "unknown_glossary_group",
    "unknown_term",
)
