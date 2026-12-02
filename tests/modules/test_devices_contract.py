"""The devices module's alpha surface matches its shipped files and markup."""

from __future__ import annotations

import re
from pathlib import Path

import kpress.devices
from devtools import build_device_icons
from kpress.devices import DEFAULT_DEVICE_KINDS, DEVICE_ICONS, DEVICE_TONES, DevicesModule, contract
from kpress.format import DocumentInput, RenderOptions, render_fragment
from kpress.format.assets import read_package_text

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "src" / "kpress" / "format" / "static"


def _css() -> str:
    return "\n".join(
        read_package_text(path) for path in contract.PUBLIC_ASSETS if path.endswith(".css")
    )


def test_public_api_is_the_package_exports() -> None:
    assert tuple(sorted(kpress.devices.__all__)) == tuple(sorted(contract.PUBLIC_API))
    for name in contract.PUBLIC_API:
        assert hasattr(kpress.devices, name)
    assert contract.STABILITY == "alpha"
    assert contract.MODULE_ID == DevicesModule().module_id == "devices"


def test_css_classes_variables_and_attributes_are_in_css_and_markup() -> None:
    css = _css()
    markdown = """<k-block kind="tip" title="A title" fold="closed">

Body.

</k-block>

- <k-block kind="note">Inline</k-block> item
"""
    html = render_fragment(
        DocumentInput(title="D", source_text=markdown, source_path="d.md", body_markdown=markdown),
        RenderOptions(modules=(DevicesModule(),)),
    ).html
    script = read_package_text(contract.DEVICE_FOLD_SCRIPT)
    for css_class in contract.PUBLIC_CSS_CLASSES:
        assert f".{css_class}" in css, css_class
        assert css_class in html or css_class in script, css_class
    for variable in contract.PUBLIC_CSS_VARIABLES:
        assert variable in css
    for attribute in contract.PUBLIC_DATA_ATTRIBUTES:
        assert f"[{attribute}" in css or attribute in script, attribute
        assert f"{attribute}=" in html


def _top_level_selectors(block: str) -> list[str]:
    """Split a selector list on commas outside parentheses."""

    selectors: list[str] = []
    depth = 0
    current = ""
    for char in block:
        depth += char == "("
        depth -= char == ")"
        if char == "," and depth == 0:
            selectors.append(current)
            current = ""
        else:
            current += char
    return [*selectors, current]


def test_module_css_is_scoped_below_the_document_root() -> None:
    for path in (path for path in contract.PUBLIC_ASSETS if path.endswith(".css")):
        css = re.sub(r"/\*.*?\*/", "", read_package_text(path), flags=re.DOTALL)
        for selector_block in re.findall(r"([^{}@]+)\{", css):
            for selector in _top_level_selectors(selector_block):
                selector = selector.strip()
                if not selector or selector.startswith(("media", "supports")):
                    continue
                assert ".kpress" in selector, f"{path}: unscoped selector {selector!r}"


def test_every_tone_is_styled_and_every_icon_is_vendored() -> None:
    css = read_package_text(contract.DEVICE_STYLESHEET)
    for tone in DEVICE_TONES:
        if tone != "neutral":
            assert f'[data-kpress-device-tone="{tone}"]' in css
    icon_files = {path.stem for path in (STATIC / "modules/devices/icons").glob("*.svg")}
    assert icon_files == set(DEVICE_ICONS)
    for kind in DEFAULT_DEVICE_KINDS:
        assert kind.icon in DEVICE_ICONS
        assert kind.tone in DEVICE_TONES


def test_icon_stylesheet_is_generated_from_the_vendored_svgs() -> None:
    assert read_package_text(contract.DEVICE_ICONS_STYLESHEET) == (
        build_device_icons.render_stylesheet()
    )
    assert build_device_icons.main(["--check"]) == 0


def test_icon_provenance_is_recorded() -> None:
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "modules/devices/icons" in notice


def test_fold_script_registers_its_pinned_behavior_id() -> None:
    script = read_package_text(contract.DEVICE_FOLD_SCRIPT)
    assert f'"{contract.FOLD_BEHAVIOR_ID}"' in script
    assert 'from "../../js/runtime.js"' in script
