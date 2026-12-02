"""Exercise the published module demo with real browser assets and interactions."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path
from runpy import run_path
from typing import TYPE_CHECKING, Any, cast

import pytest

from kpress.publish import BuildOptions, build_site
from tests.test_examples import EXAMPLES, serve_example

if TYPE_CHECKING:
    from collections.abc import Callable


@pytest.fixture
def module_demo(tmp_path: Path) -> Iterator[str]:
    build_site(EXAMPLES / "modules" / "kpress.yml", BuildOptions(output_dir=tmp_path))
    with serve_example(tmp_path) as url:
        yield url


def _browser(engine: Any, sync_api: Any) -> Any:
    try:
        return engine.launch()
    except sync_api.Error as exc:
        if os.environ.get("KPRESS_REQUIRE_BROWSER") == "1":
            pytest.fail(str(exc))
        pytest.skip(str(exc))


def test_device_demo_icons_and_native_fold(module_demo: str) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        browser = _browser(playwright.chromium, sync_api)
        try:
            page = browser.new_page(viewport={"width": 360, "height": 720})
            page.goto(module_demo)
            device = page.locator("#closed-note")
            button = device.get_by_role("button")
            body = device.locator(".kpress-device-body")
            sync_api.expect(button).to_have_attribute("aria-expanded", "false")
            body_id = body.get_attribute("id")
            assert isinstance(body_id, str) and body_id
            sync_api.expect(button).to_have_attribute("aria-controls", body_id)
            sync_api.expect(body).to_be_hidden()
            button.press("Enter")
            sync_api.expect(button).to_have_attribute("aria-expanded", "true")
            sync_api.expect(body).to_be_visible()
            button.press("Space")
            sync_api.expect(body).to_be_hidden()
            page.emulate_media(media="print")
            sync_api.expect(body).to_be_visible()

            page.goto(f"{module_demo}/icons.html")
            label = page.locator('[data-kpress-device="tip"] .kpress-device-label')
            sync_api.expect(label).to_have_text("Tip")
            mask = label.evaluate("label => getComputedStyle(label, '::before').maskImage")
            assert "data:image/svg+xml" in mask

            page.goto(f"{module_demo}/plain.html")
            sync_api.expect(page.locator(".kpress-footnote-ref")).to_have_count(1)
            sync_api.expect(page.locator('link[href*="/modules/"]')).to_have_count(0)

            plain = browser.new_page(java_script_enabled=False)
            plain.goto(module_demo)
            sync_api.expect(plain.locator("#closed-note .kpress-device-body")).to_be_visible()
            sync_api.expect(plain.locator("#closed-note button")).to_have_count(0)
        finally:
            browser.close()


@pytest.mark.parametrize("engine", ["chromium", "firefox", "webkit"])
def test_definition_demo_preview_and_glossary_navigation(module_demo: str, engine: str) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        browser = _browser(getattr(playwright, engine), sync_api)
        try:
            page = browser.new_page()
            page.goto(f"{module_demo}/combined.html")
            example = page.locator("#build-a-cache-key")
            sync_api.expect(example.locator("#term-schema-version")).to_have_count(1)
            sync_api.expect(example.locator(".kpress-footnote-ref")).to_have_count(1)
            link = page.get_by_role("link", name="cache key", exact=True)
            panel = page.locator(
                '[data-kpress-term="cache-key"] + .kpress-term-preview-anchor .kpress-term-preview'
            )
            panel.wait_for(state="attached")
            link.focus()
            sync_api.expect(panel).to_be_visible()
            sync_api.expect(panel).to_contain_text("identifies a stored result")
            action = panel.get_by_role("link", name="Full entry")
            page.keyboard.press("Tab")
            sync_api.expect(action).to_be_focused()
            page.keyboard.press("Escape")
            sync_api.expect(panel).to_be_hidden()
            sync_api.expect(link).to_be_focused()
            link.press("Enter")
            page.wait_for_url("**/glossary.html#term-cache-key")
            sync_api.expect(page.locator("#term-cache-key")).to_have_text("cache key")

            if engine == "chromium":
                plain = browser.new_page(java_script_enabled=False)
                plain.goto(f"{module_demo}/combined.html")
                plain.get_by_role("link", name="cache key", exact=True).click()
                plain.wait_for_url("**/glossary.html#term-cache-key")
                sync_api.expect(plain.locator("#term-cache-key")).to_be_visible()
        finally:
            browser.close()


def test_explainer_format_chooser_and_live_examples(tmp_path: Path) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    build = cast(
        "Callable[[Path], Path]", run_path(str(EXAMPLES / "modules" / "build.py"))["build"]
    )
    build(tmp_path / "demo")
    with serve_example(tmp_path) as site, sync_api.sync_playwright() as playwright:
        reading_url = f"{site}/demo/"
        browser = _browser(playwright.chromium, sync_api)
        try:
            page = browser.new_page(viewport={"width": 390, "height": 780})
            page.goto(reading_url)
            chooser = page.get_by_role("navigation", name="Source format")
            selected = chooser.get_by_role("link", name="Read")
            sync_api.expect(selected).to_have_attribute("aria-current", "page")
            next_tab = chooser.get_by_role("link", name=re.compile(r"^Markdown$", re.I))
            next_tab.hover()
            sync_api.expect(next_tab).to_have_css("text-decoration-line", "none")
            sync_api.expect(selected).to_have_css("text-decoration-line", "none")
            assert next_tab.evaluate("(tab) => getComputedStyle(tab).backgroundColor") != (
                selected.evaluate("(tab) => getComputedStyle(tab).backgroundColor")
            )
            selected.focus()
            page.keyboard.press("Tab")
            sync_api.expect(next_tab).to_be_focused()
            sync_api.expect(next_tab).to_have_css("outline-style", "solid")
            assert page.locator(".explainer-header").evaluate(
                "(header) => header.scrollWidth <= header.clientWidth"
            )
            prose = page.locator(".kpress-prose")
            intro = prose.locator("p").first
            article_body = prose.locator("#kpress-core + p")
            body_font = article_body.evaluate("(node) => getComputedStyle(node).fontFamily")
            sync_api.expect(intro).to_have_css("font-family", body_font)
            sync_api.expect(intro).to_have_css("font-size", "18px")
            sync_api.expect(prose.locator("h1:first-child")).to_have_css("font-size", "28.5px")
            sync_api.expect(prose.locator("#kpress-core")).to_have_css("font-style", "italic")
            fold = page.locator("#closed-note").get_by_role("button")
            sync_api.expect(fold).to_have_attribute("aria-expanded", "false")
            fold.press("Enter")
            sync_api.expect(fold).to_have_attribute("aria-expanded", "true")
            link = page.get_by_role("link", name="cache key", exact=True)
            link.focus()
            panel = page.locator(
                '[data-kpress-term="cache-key"] + .kpress-term-preview-anchor .kpress-term-preview'
            )
            sync_api.expect(panel).to_be_visible()
            link.press("Escape")
            sync_api.expect(panel).to_be_hidden()

            # Source selectors also work when JavaScript is unavailable.
            static = browser.new_page(
                java_script_enabled=False, viewport={"width": 390, "height": 780}
            )
            static.goto(reading_url)
            formats = static.get_by_role("navigation", name="Source format")
            for label in ("Markdown", "HTML", "YAML", "JSON"):
                selected = formats.get_by_role("link", name=re.compile(f"^{label}$", re.I))
                selected.click()
                sync_api.expect(selected).to_have_attribute("aria-current", "page")
                sync_api.expect(
                    static.locator('[data-kpress-profile="source"] code')
                ).to_be_visible()
            formats.get_by_role("link", name="Read").click()
            sync_api.expect(static.locator("#closed-note .kpress-device-body")).to_be_visible()
        finally:
            browser.close()
