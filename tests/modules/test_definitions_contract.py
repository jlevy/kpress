"""The definitions module's rendering surface matches its shipped files and markup."""

from __future__ import annotations

import inspect

import kpress.definitions
import kpress.definitions.render as render_module
from kpress.definitions import contract, parse_definitions
from kpress.definitions.render import DefinitionsModule
from kpress.format import DocumentInput, RenderOptions, render_fragment
from kpress.format.assets import read_package_text
from tests.modules.test_definitions_render import RECORDS


def _rendered_html() -> str:
    markdown = 'A [DAG](term:directed-acyclic-graph).\n\n<k-block kind="glossary">\n\n</k-block>\n'
    module = DefinitionsModule(definitions=parse_definitions(RECORDS), previews=True)
    return render_fragment(
        DocumentInput(title="D", source_text=markdown, source_path="d.md", body_markdown=markdown),
        RenderOptions(modules=(module,)),
    ).html


def test_definitions_module_is_exported_lazily() -> None:
    assert kpress.definitions.DefinitionsModule is DefinitionsModule
    assert DefinitionsModule(definitions=parse_definitions(RECORDS)).module_id == contract.MODULE_ID


def test_css_classes_and_attributes_are_in_the_shipped_files_or_markup() -> None:
    css = read_package_text(contract.DEFINITIONS_STYLESHEET)
    script = read_package_text(contract.PREVIEW_SCRIPT)
    html = _rendered_html()
    for css_class in contract.PUBLIC_CSS_CLASSES:
        assert css_class in html or css_class in script, css_class
    # Every class the stylesheet styles is a pinned hook (some hooks are host-only).
    styled = {name for name in contract.PUBLIC_CSS_CLASSES if f".{name}" in css}
    assert styled >= {"kpress-term", "kpress-term-link", "kpress-term-preview"}
    for attribute in contract.PUBLIC_DATA_ATTRIBUTES:
        assert attribute in html, attribute
        assert attribute in script, attribute


def test_preview_registers_its_pinned_behavior_id() -> None:
    script = read_package_text(contract.PREVIEW_SCRIPT)
    assert f'"{contract.PREVIEW_BEHAVIOR_ID}"' in script
    assert 'from "../../js/runtime.js"' in script


def test_render_diagnostic_types_are_pinned() -> None:
    text = inspect.getsource(render_module)
    for kind in contract.RENDER_DIAGNOSTIC_TYPES:
        assert f'"{kind}"' in text, kind
