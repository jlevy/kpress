from __future__ import annotations

import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from kpress.publish import build_site


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        _ = (format, args)


def _launch_browser(playwright: Any, sync_api: Any) -> Any:
    try:
        return playwright.chromium.launch(headless=True)
    except sync_api.Error:
        try:
            return playwright.chromium.launch(headless=True, channel="chrome")
        except sync_api.Error as exc:
            message = f"No Playwright Chromium or system Chrome available: {exc}"
            if os.environ.get("CI"):
                pytest.fail(message)
            pytest.skip(message)


def test_tooltip_hover_position_and_escape_in_real_browser(tmp_path: Path) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    (tmp_path / "content").mkdir()
    (tmp_path / "content" / "index.md").write_text(
        "# Tooltip smoke\n\n[Jump to details](#details)\n\n"
        "## Details\n\nPositioned preview content.\n",
        encoding="utf-8",
    )
    config = tmp_path / "kpress.yml"
    config.write_text(
        "sources:\n  - path: content\npublish:\n  output_dir: public\n  asset_mode: linked\n",
        encoding="utf-8",
    )
    build_site(config)

    handler = partial(_QuietHandler, directory=str(tmp_path / "public"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_api.sync_playwright() as playwright:
            browser = _launch_browser(playwright, sync_api)
            try:
                page = browser.new_page(viewport={"width": 1000, "height": 700})
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/")
                page.locator('a[href="#details"]').hover()
                tooltip = page.locator(".kpress-tooltip")
                tooltip.wait_for(state="visible", timeout=3_000)

                box = tooltip.bounding_box()
                assert box is not None
                assert box["x"] >= 0 and box["y"] >= 0
                assert box["x"] + box["width"] <= 1000
                assert box["y"] + box["height"] <= 700

                page.keyboard.press("Escape")
                tooltip.wait_for(state="hidden", timeout=1_000)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_footnote_keyboard_activation_navigates_in_real_browser(tmp_path: Path) -> None:
    """Keyboard users can dismiss the preview or follow its native link."""
    sync_api = pytest.importorskip("playwright.sync_api")
    (tmp_path / "content").mkdir()
    (tmp_path / "content" / "index.md").write_text(
        "# Footnote keyboard smoke\n\nA claim with a source.[^1]\n\n"
        "[^1]: See the [reference site](https://example.com) for detail.\n",
        encoding="utf-8",
    )
    config = tmp_path / "kpress.yml"
    config.write_text(
        "sources:\n  - path: content\npublish:\n  output_dir: public\n  asset_mode: linked\n",
        encoding="utf-8",
    )
    build_site(config)

    handler = partial(_QuietHandler, directory=str(tmp_path / "public"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_api.sync_playwright() as playwright:
            browser = _launch_browser(playwright, sync_api)
            try:
                page = browser.new_page(viewport={"width": 1000, "height": 700})
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/")

                ref = page.locator('a[href^="#fn-"]').first
                ref.focus()
                tooltip = page.locator(".kpress-tooltip")
                tooltip.wait_for(state="visible", timeout=3_000)

                page.keyboard.press("Tab")
                assert page.locator(".kpress-tooltip-close").evaluate(
                    "button => document.activeElement === button"
                )
                ref.dispatch_event("mouseleave")
                page.wait_for_timeout(2_700)
                assert page.locator(".kpress-tooltip-close").evaluate(
                    "button => document.activeElement === button"
                )
                page.keyboard.press("Tab")
                jump = tooltip.get_by_role("link", name="Go to footnote")
                assert jump.evaluate("link => document.activeElement === link")
                page.keyboard.press("Escape")
                tooltip.wait_for(state="hidden", timeout=1_000)
                assert ref.evaluate("anchor => document.activeElement === anchor")

                page.keyboard.press("Shift+Tab")
                page.keyboard.press("Tab")
                tooltip.wait_for(state="visible", timeout=3_000)
                page.keyboard.press("Tab")
                page.keyboard.press("Enter")
                tooltip.wait_for(state="hidden", timeout=1_000)
                assert ref.evaluate("anchor => document.activeElement === anchor")

                # The restored trigger stays closed until it is focused again.
                page.keyboard.press("Shift+Tab")
                page.keyboard.press("Tab")
                tooltip.wait_for(state="visible", timeout=3_000)
                page.keyboard.press("Enter")
                tooltip.wait_for(state="hidden", timeout=1_000)
                assert "#fn-" in page.url

                # Focus stays on the ref after native hash navigation; the
                # footnote's real link is reachable by keyboard from there.
                page.keyboard.press("Tab")
                focused_href = page.evaluate("document.activeElement?.getAttribute('href')")
                assert focused_href == "https://example.com"
                page.keyboard.press("Tab")
                backref = page.locator(".kpress-footnote-backref")
                assert backref.evaluate("anchor => document.activeElement === anchor")
                assert not tooltip.is_visible()
                page.keyboard.press("Enter")
                assert page.url.endswith("#fnref-1")
                assert ref.evaluate("anchor => document.activeElement === anchor")
                assert not tooltip.is_visible()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_mobile_footnote_preview_has_explicit_and_tap_dismissal(tmp_path: Path) -> None:
    """The touch sheet closes from its x, a repeat tap, its body, or outside it."""
    sync_api = pytest.importorskip("playwright.sync_api")
    (tmp_path / "content").mkdir()
    (tmp_path / "content" / "index.md").write_text(
        "# Footnote touch smoke\n\nA claim with a source.[^1] Another claim.[^2]\n\n"
        + "A paragraph between the references and the full notes.\n\n" * 45
        + '[^1]: <span id="legacy-note-id">Brief note.</span>\n'
        + "[^2]: A longer footnote body with enough text to wrap onto several lines. "
        "It expands the tooltip vertically while preserving its width.\n",
        encoding="utf-8",
    )
    config = tmp_path / "kpress.yml"
    config.write_text(
        "sources:\n  - path: content\npublish:\n  output_dir: public\n  asset_mode: linked\n",
        encoding="utf-8",
    )
    build_site(config)

    handler = partial(_QuietHandler, directory=str(tmp_path / "public"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_api.sync_playwright() as playwright:
            browser = _launch_browser(playwright, sync_api)
            try:
                context = browser.new_context(
                    viewport={"width": 390, "height": 700},
                    has_touch=True,
                    is_mobile=True,
                    reduced_motion="reduce",
                )
                page = context.new_page()
                errors: list[object] = []

                def record_error(error: object) -> None:
                    errors.append(error)

                page.on("pageerror", record_error)
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/")
                ref = page.locator('a[href^="#fn-"]').first
                tooltip = page.locator(".kpress-tooltip")
                legacy_target = page.locator("#legacy-note-id")
                assert legacy_target.count() == 1

                ref.tap()
                tooltip.wait_for(state="visible", timeout=3_000)
                assert legacy_target.count() == 1
                close = tooltip.locator(".kpress-tooltip-close")
                assert close.get_attribute("aria-label") == "Close tooltip"
                assert close.text_content() == "×"
                box_style = tooltip.evaluate(
                    """node => {
                      const style = getComputedStyle(node);
                      return {
                        paddingLeft: style.paddingLeft,
                        paddingRight: style.paddingRight,
                        borderLeftWidth: style.borderLeftWidth,
                        borderRightWidth: style.borderRightWidth,
                        borderLeftColor: style.borderLeftColor,
                        borderRightColor: style.borderRightColor,
                      };
                    }"""
                )
                assert box_style["paddingLeft"] == box_style["paddingRight"] == "16px"
                assert box_style["borderLeftWidth"] == box_style["borderRightWidth"] == "1px"
                assert box_style["borderLeftColor"] == box_style["borderRightColor"]

                close.tap()
                tooltip.wait_for(state="hidden", timeout=1_000)

                ref.tap()
                tooltip.wait_for(state="visible", timeout=3_000)
                ref.tap()
                tooltip.wait_for(state="hidden", timeout=1_000)

                ref.tap()
                tooltip.wait_for(state="visible", timeout=3_000)
                tooltip.locator(".kpress-tooltip-content").tap(position={"x": 8, "y": 8})
                tooltip.wait_for(state="hidden", timeout=1_000)

                ref.tap()
                tooltip.wait_for(state="visible", timeout=3_000)
                page.get_by_role("heading", name="Footnote touch smoke").tap()
                tooltip.wait_for(state="hidden", timeout=1_000)

                footprints: list[tuple[float, float, float]] = []
                for trigger in (ref, page.locator("#fnref-2")):
                    trigger.tap()
                    tooltip.wait_for(state="visible", timeout=3_000)
                    box = tooltip.bounding_box()
                    jump_box = tooltip.get_by_role("link", name="Go to footnote").bounding_box()
                    close_box = close.bounding_box()
                    assert box and jump_box and close_box
                    assert jump_box["x"] < close_box["x"]
                    for dimension in ("y", "width", "height"):
                        assert jump_box[dimension] == pytest.approx(close_box[dimension])
                    footprints.append((box["x"], box["width"], box["y"] + box["height"]))
                    tooltip.locator(".kpress-tooltip-close").tap()
                assert footprints[0] == pytest.approx(footprints[1])
                assert footprints[0] == pytest.approx((10, 370, 690))

                # An immediate tap on another note can overlap the close transition.
                ref.tap()
                tooltip.wait_for(state="visible", timeout=3_000)
                tooltip.locator(".kpress-tooltip-close").tap()
                page.locator("#fnref-2").tap()
                tooltip.wait_for(state="visible", timeout=3_000)
                assert "A longer footnote body" in tooltip.inner_text()
                tooltip.locator(".kpress-tooltip-close").tap()
                tooltip.wait_for(state="hidden", timeout=1_000)

                ref.tap()
                tooltip.wait_for(state="visible", timeout=3_000)
                tooltip.get_by_role("link", name="Go to footnote").tap()
                sync_api.expect(page).to_have_url(
                    f"http://127.0.0.1:{server.server_address[1]}/#fn-1"
                )
                backref = page.locator("#fn-1 .kpress-footnote-backref")
                backref.tap()
                sync_api.expect(page).to_have_url(
                    f"http://127.0.0.1:{server.server_address[1]}/#fnref-1"
                )
                sync_api.expect(ref).to_be_in_viewport()
                assert not tooltip.is_visible()
                assert not errors
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
