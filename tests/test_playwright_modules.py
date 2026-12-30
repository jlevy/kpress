"""Exercise the published module demo with real browser assets and interactions."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path
from runpy import run_path
from threading import Thread
from typing import TYPE_CHECKING, Any, cast

import pytest

from kpress.publish import BuildOptions, build_site
from tests.test_examples import EXAMPLES, serve_example

if TYPE_CHECKING:
    from collections.abc import Callable
    from http.server import ThreadingHTTPServer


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


@pytest.fixture
def explainer_preview() -> Iterator[str]:
    builder = run_path(str(EXAMPLES / "modules" / "build.py"))
    render_site = cast("Callable[[], dict[str, bytes]]", builder["render_site"])
    preview_server = cast(
        "Callable[[dict[str, bytes], int], ThreadingHTTPServer]", builder["preview_server"]
    )
    with preview_server(render_site(), 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/kpress/"
        finally:
            server.shutdown()
            thread.join()


def test_explainer_first_paint_is_styled_before_toc_enhancement(explainer_preview: str) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        browser = _browser(playwright.chromium, sync_api)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.add_init_script('localStorage.setItem("kpress.theme", "dark")')
            css: list[Any] = []
            toc_module: list[Any] = []
            prose_font: list[Any] = []

            def hold_stylesheet(route: Any) -> None:
                css.append(route)

            def hold_toc(route: Any) -> None:
                toc_module.append(route)

            def hold_prose_font(route: Any) -> None:
                prose_font.append(route)

            page.route(re.compile(r"/explainer\.[0-9a-f]+\.css$"), hold_stylesheet)
            page.route(re.compile(r"/js/toc\.[0-9a-f]+\.js$"), hold_toc)
            page.route("**/pt-serif-latin-400-normal.woff2", hold_prose_font)
            page.goto(f"{explainer_preview}design.html", wait_until="commit")
            title = page.locator(".explainer-title h1")
            title.wait_for(state="attached")
            # Give Chromium time to paint while the publication stylesheet is still held.
            page.evaluate("new Promise((resolve) => setTimeout(resolve, 120))")
            assert page.evaluate("performance.getEntriesByType('paint').length") == 0
            (stylesheet,) = css
            stylesheet.continue_()

            page.wait_for_function("performance.getEntriesByName('first-contentful-paint').length")
            sync_api.expect(title).to_have_css("font-size", "28.5px")
            sync_api.expect(page.locator("html")).to_have_css("color-scheme", "dark")
            toc = page.get_by_role("navigation", name="Table of contents")
            outline = toc.locator(".toc-list li")
            visible_rows = """rows => rows.flatMap((row, index) =>
              getComputedStyle(row).visibility === 'visible' && row.offsetHeight ? [index] : [])"""
            expected_rows = outline.evaluate_all(
                """rows => {
                    let section = 0;
                    return rows.flatMap((row, index) => {
                        const root = row.classList.contains('kpress-toc-level-1');
                        if (root) section += 1;
                        return root || section === 1 ? [index] : [];
                    });
                }"""
            )
            assert 0 < len(expected_rows) < outline.count()
            assert outline.evaluate_all(visible_rows) == expected_rows
            paragraph = page.locator(".kpress-prose p").filter(
                has_text="KPress provides the same document renderer"
            )
            first_height = paragraph.evaluate("p => p.getBoundingClientRect().height")
            (script,) = toc_module
            script.continue_()
            sync_api.expect(toc).to_have_attribute("data-kpress-toc-bound", "true")
            sync_api.expect(toc.locator('[data-active="true"]')).to_have_count(1)
            assert outline.evaluate_all(visible_rows) == expected_rows
            (face,) = prose_font
            face.continue_()
            page.evaluate("document.fonts.ready.then(() => null)")
            assert paragraph.evaluate("p => p.getBoundingClientRect().height") == first_height
            assert page.evaluate(
                """performance.getEntriesByType('resource').some(entry =>
                    entry.name.endsWith('/pt-serif-latin-400-normal.woff2')
                      && entry.initiatorType === 'link')"""
            )
        finally:
            browser.close()


@pytest.mark.parametrize("engine", ["chromium", "webkit"])
@pytest.mark.parametrize("saved_theme", ["light", "dark"])
def test_explainer_canvas_matches_its_palette_before_shared_styles(
    explainer_preview: str, engine: str, saved_theme: str
) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        browser = _browser(getattr(playwright, engine), sync_api)
        try:
            system_theme = "dark" if saved_theme == "light" else "light"
            page = browser.new_page(
                color_scheme=system_theme, viewport={"width": 1440, "height": 900}
            )
            page.add_init_script(f'localStorage.setItem("kpress.theme", "{saved_theme}")')
            page.goto(explainer_preview)
            tokens = re.compile(r"/css/style-tokens\.[0-9a-f]+\.css$")
            held: list[Any] = []

            def hold_tokens(route: Any) -> None:
                held.append(route)

            page.route(tokens, hold_tokens)
            design = page.get_by_role("navigation", name="KPress documentation").get_by_role(
                "link", name="Design", exact=True
            )
            with page.expect_request(tokens):
                design.click(no_wait_after=True)
            page.wait_for_url("**/kpress/design.html", wait_until="commit")
            page.locator(".explainer-title h1").wait_for(state="attached")
            root = page.locator("html")
            sync_api.expect(root).to_have_attribute("data-kpress-resolved-theme", saved_theme)
            sync_api.expect(root).to_have_css("color-scheme", saved_theme)
            early_color = root.evaluate("root => getComputedStyle(root).backgroundColor")
            assert early_color != "rgba(0, 0, 0, 0)"
            (stylesheet,) = held
            stylesheet.continue_()
            page.wait_for_load_state()
            assert root.evaluate(
                "root => getComputedStyle(root).getPropertyValue('--kpress-doc-bg').trim()"
            )
            sync_api.expect(root).to_have_css("color-scheme", saved_theme)
            sync_api.expect(root).to_have_css("background-color", early_color)
        finally:
            browser.close()


def test_explainer_warm_navigation_reuses_styles_and_shared_fonts(explainer_preview: str) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        browser = _browser(playwright.chromium, sync_api)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(explainer_preview)
            page.evaluate("document.fonts.ready.then(() => null)")
            warmed_fonts = page.evaluate(
                """() => performance.getEntriesByType('resource')
                  .filter(entry => entry.name.endsWith('.woff2')).map(entry => entry.name)"""
            )
            page.get_by_role("link", name="Design", exact=True).first.click()
            page.wait_for_url("**/kpress/design.html")
            page.evaluate("document.fonts.ready.then(() => null)")
            assert page.evaluate(
                """(warmedFonts) => {
                    const entries = performance.getEntriesByType('resource');
                    const styles = entries.filter(entry => entry.name.endsWith('.css'));
                    const fonts = entries.filter(entry => warmedFonts.includes(entry.name));
                    return styles.length > 0 && fonts.length >= 4
                        && [...styles, ...fonts].every(entry => entry.transferSize === 0);
                }""",
                warmed_fonts,
            )
        finally:
            browser.close()


def test_explainer_tabs_keep_their_bounds_when_the_reader_font_warms(
    explainer_preview: str,
) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    font_url = "**/source-sans-3-latin-wght-normal.woff2"
    with sync_api.sync_playwright() as playwright:
        browser = _browser(playwright.chromium, sync_api)
        try:
            page = browser.new_page(viewport={"width": 1080, "height": 680})
            held: list[Any] = []

            def hold_font(route: Any) -> None:
                held.append(route)

            page.route(font_url, hold_font)
            with page.expect_request(font_url):
                page.goto(explainer_preview, wait_until="domcontentloaded")
            tabs = page.get_by_role("navigation", name="KPress documentation")
            chooser = page.get_by_role("navigation", name="Source format")
            sync_api.expect(tabs).to_have_css("font-family", "system-ui, sans-serif")
            sync_api.expect(chooser).to_have_css("font-family", "system-ui, sans-serif")
            cold_tabs = [link.bounding_box() for link in tabs.get_by_role("link").all()]
            cold_chooser = chooser.bounding_box()
            assert cold_tabs and all(cold_tabs) and cold_chooser

            (font,) = held
            font.continue_()
            page.evaluate("document.fonts.ready.then(() => null)")
            page.unroute(font_url, hold_font)
            page.evaluate(
                "url => fetch(url).then(response => response.arrayBuffer()).then(() => null)",
                font.request.url,
            )
            tabs.get_by_role("link", name="Design", exact=True).click()
            page.wait_for_url("**/kpress/design.html")
            page.evaluate("document.fonts.ready.then(() => null)")
            assert [link.bounding_box() for link in tabs.get_by_role("link").all()] == cold_tabs
            assert chooser.bounding_box() == cold_chooser

            chooser.get_by_role("link", name="Source", exact=True).click()
            page.wait_for_url("**/kpress/design-source.html")
            page.evaluate("document.fonts.ready.then(() => null)")
            assert [link.bounding_box() for link in tabs.get_by_role("link").all()] == cold_tabs
            assert chooser.bounding_box() == cold_chooser
        finally:
            browser.close()


@pytest.mark.parametrize(
    ("example", "destination", "screen_scheme"),
    [
        ("static-site", "/guides/getting-started.html", "dark"),
        ("wrapped-site", "/docs/installation/", "light"),
    ],
)
def test_recommended_site_shells_keep_the_screen_canvas_out_of_print(
    tmp_path: Path, example: str, destination: str, screen_scheme: str
) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    build = cast(
        "Callable[[Path], object]", run_path(str(EXAMPLES / example / "build.py"))["build"]
    )
    build(tmp_path)
    palette = re.compile(r"/css/style-tokens(?:\.[0-9a-f]+)?\.css$")
    with serve_example(tmp_path) as site, sync_api.sync_playwright() as playwright:
        browser = _browser(playwright.chromium, sync_api)
        try:
            system_scheme = "light" if screen_scheme == "dark" else "dark"
            page = browser.new_page(
                color_scheme=system_scheme, viewport={"width": 1400, "height": 900}
            )
            page.add_init_script('localStorage.setItem("kpress.theme", "dark")')
            page.goto(site)
            held: list[Any] = []

            def hold_palette(route: Any) -> None:
                held.append(route)

            page.route(palette, hold_palette)
            with page.expect_request(palette):
                page.locator(f'a[href="{destination}"]').first.click(no_wait_after=True)
            page.wait_for_url(f"**{destination}", wait_until="commit")
            article = page.locator("article.kpress")
            article.wait_for(state="attached")
            root = page.locator("html")
            sync_api.expect(root).to_have_css("color-scheme", screen_scheme)
            sync_api.expect(root).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
            (stylesheet,) = held
            stylesheet.continue_()
            page.wait_for_load_state()

            page.emulate_media(media="print")
            sync_api.expect(root).to_have_css("color-scheme", "light")
            sync_api.expect(root).to_have_css("overflow-y", "visible")
            sync_api.expect(page.locator("body")).to_have_css("overflow-y", "visible")
            sync_api.expect(article).to_be_visible()
            sync_api.expect(article).to_have_css("background-color", "oklch(1 0 0)")
            if example == "static-site":
                viewport = page.locator(".kpress-page-main")
                sync_api.expect(viewport).to_have_css("color-scheme", "light")
                sync_api.expect(viewport).to_have_css("background-color", "oklch(1 0 0)")
            else:
                sync_api.expect(page.locator(".shell__sidebar")).to_be_hidden()
                sync_api.expect(page.locator(".shell__topbar")).to_be_hidden()
        finally:
            browser.close()


def test_explainer_saved_sans_skips_serif_preloads(explainer_preview: str) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        browser = _browser(playwright.chromium, sync_api)
        try:
            page = browser.new_page()
            page.add_init_script('localStorage.setItem("kpress.proseFont", "sans")')
            page.goto(f"{explainer_preview}design.html")
            sync_api.expect(page.locator("html")).to_have_attribute(
                "data-kpress-prose-font", "sans"
            )
            page.evaluate("document.fonts.ready.then(() => null)")
            assert page.evaluate(
                """performance.getEntriesByType('resource').every(entry =>
                    entry.initiatorType !== 'link' || !entry.name.includes('/fonts/pt-serif-'))"""
            )
        finally:
            browser.close()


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


def test_explainer_format_chooser_and_samples(explainer_preview: str) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    home = explainer_preview
    with sync_api.sync_playwright() as playwright:
        browser = _browser(playwright.chromium, sync_api)
        try:
            wide = browser.new_page(viewport={"width": 1440, "height": 900})
            wide.goto(home)
            navigation = wide.get_by_role("navigation", name="KPress documentation")
            sync_api.expect(navigation.get_by_role("link", name="Overview")).to_have_attribute(
                "aria-current", "page"
            )
            prose = wide.locator(".kpress-prose")
            sync_api.expect(wide.locator(".explainer-title h1")).to_have_css("font-size", "28.5px")
            sync_api.expect(prose.locator("p").first).to_have_css("font-size", "18px")
            sync_api.expect(prose.locator("h2").first).to_have_css("font-style", "italic")
            sync_api.expect(
                wide.get_by_role("navigation", name="Table of contents")
            ).to_be_visible()
            assert wide.locator(".explainer-tabs").evaluate(
                """(tabs) => {
                    const midpoint = (el) => {
                        const bounds = el.getBoundingClientRect();
                        return bounds.left + bounds.width / 2;
                    };
                    const prose = document.querySelector(".kpress-prose");
                    const rail = document.querySelector(".kpress-toc");
                    return Math.abs(midpoint(tabs) - midpoint(prose)) < 2
                        && Math.abs(midpoint(prose) - document.documentElement.clientWidth / 2) < 9
                        && rail.getBoundingClientRect().right <= prose.getBoundingClientRect().left;
                }"""
            )
            sync_api.expect(wide.locator(".kpress-toc")).to_have_css("border-top-width", "0px")
            assert wide.locator(".explainer-formats").evaluate(
                """(chooser) => {
                    const tabs = document.querySelector('.explainer-tabs').getBoundingClientRect();
                    const box = chooser.getBoundingClientRect();
                    return Math.abs((tabs.left + tabs.right) - (box.left + box.right)) < 2;
                }"""
            )
            actions = wide.locator(".explainer-header-row .explainer-actions")
            for role, name in (
                ("button", "Export PDF"),
                ("link", "KPress on GitHub"),
                ("button", "Settings"),
            ):
                sync_api.expect(actions.get_by_role(role, name=name)).to_be_visible()
            assert actions.evaluate(
                """(group) => {
                    const row = group.parentElement.getBoundingClientRect();
                    const boxes = [...group.children].map(el => el.getBoundingClientRect());
                    return boxes.every(box => box.left >= row.left && box.right <= row.right
                        && box.top >= row.top && box.bottom <= row.bottom)
                        && boxes.every((box, i) => i === 0 || boxes[i - 1].right <= box.left);
                }"""
            )

            doc_link = prose.locator('a[data-explainer-doc-link][href="documentation.html"]')
            assert doc_link.evaluate(
                """(original) => {
                    const link = original.cloneNode(false);
                    link.textContent = 'First word stays with the document icon';
                    const probe = document.createElement('p');
                    probe.style.inlineSize = '10ch';
                    probe.append('Read this ', link);
                    original.closest('.kpress-prose').append(probe);
                    const [start, ...remaining] = link.getClientRects();
                    const word = document.createRange();
                    word.setStart(link.firstChild, 0);
                    word.setEnd(link.firstChild, 5);
                    const firstWord = word.getBoundingClientRect();
                    return remaining.length > 0
                        && Math.abs(start.top - firstWord.top) < 2
                        && firstWord.left > start.left
                        && getComputedStyle(link, '::before').maskImage.includes('document-icon.');
                }"""
            )

            wide.get_by_role("navigation", name="Source format").get_by_role(
                "link", name="HTML", exact=True
            ).click()
            assert wide.locator(".kpress-source pre").evaluate(
                """(pre) => {
                    const code = pre.querySelector('code');
                    return pre.clientWidth < window.innerWidth * 0.8
                        && code.scrollWidth <= code.clientWidth + 1;
                }"""
            )
            navigation.get_by_role("link", name="Design", exact=True).click()
            toc = wide.get_by_role("navigation", name="Table of contents")
            sync_api.expect(toc.locator(".kpress-toc-collapsed").first).to_be_hidden()
            toc.get_by_role("button", name="Expand TOC").click()
            sync_api.expect(toc.locator(".kpress-toc-collapsed")).to_have_count(0)
            toc.get_by_role("button", name="Collapse TOC").click()
            sync_api.expect(toc.locator(".kpress-toc-collapsed").first).to_be_hidden()

            # Inspect navigation and header actions while the reader font is still held.
            held: list[Any] = []

            def hold_font(route: Any) -> None:
                held.append(route)

            labels_fit = """(header) => {
                const actions = [...document.querySelectorAll(
                    '.kpress-settings, .kpress-doc-actions, .explainer-github'
                )].map((action) => action.getBoundingClientRect());
                return [...header.querySelectorAll('.explainer-header nav a, .explainer-formats a')]
                    .every((link) => {
                    const bounds = link.getBoundingClientRect();
                    const text = document.createRange();
                    text.selectNodeContents(link);
                    const unobstructed = !actions.some((action) => action.bottom > bounds.top
                        && action.top < bounds.bottom && action.left < bounds.right
                        && action.right > bounds.left);
                    return unobstructed && [...text.getClientRects()].every((line) =>
                        line.left >= bounds.left - 1 && line.right <= bounds.right + 1);
                });
            }"""
            for width in (320, 390, 539, 640, 1440):
                probe = browser.new_page(viewport={"width": width, "height": 780})
                held.clear()
                probe.route("**/source-sans-3-latin-wght-normal.woff2", hold_font)
                probe.goto(f"{home}samples/plain.html", wait_until="domcontentloaded")
                probe.wait_for_function("document.fonts.status === 'loading'")
                (font_request,) = held
                header = probe.locator(".explainer-header")
                publication = probe.locator(".kpress-page-main")
                before = header.bounding_box()
                chooser_before = probe.locator(".explainer-formats").bounding_box()
                assert before and chooser_before
                assert publication.evaluate(labels_fit)
                font_request.continue_()
                probe.evaluate("document.fonts.ready.then(() => null)")
                assert header.bounding_box() == before
                assert probe.locator(".explainer-formats").bounding_box() == chooser_before
                assert publication.evaluate(labels_fit)
                probe.close()

            page = browser.new_page(viewport={"width": 390, "height": 780})
            page.goto(home)
            github = page.get_by_role("link", name="KPress on GitHub")
            sync_api.expect(github).to_be_visible()
            sync_api.expect(github).to_have_attribute("href", "https://github.com/jlevy/kpress")
            settings = page.get_by_role("button", name="Settings")
            settings.click()
            menu = page.get_by_role("menu", name="Settings")
            sync_api.expect(menu).to_be_visible()
            assert menu.evaluate(
                """(menu) => {
                    const box = menu.getBoundingClientRect();
                    const button = menu.parentElement.querySelector('button').getBoundingClientRect();
                    return box.top >= button.bottom && box.right <= innerWidth;
                }"""
            )
            page.keyboard.press("Escape")
            sync_api.expect(menu).to_be_hidden()
            pane = page.locator("[data-kpress-viewport]")
            pane.evaluate("(pane) => pane.scrollTo({ top: 600, behavior: 'instant' })")
            for control in (settings, github, page.get_by_role("button", name="Export PDF")):
                assert control.evaluate("(control) => control.getBoundingClientRect().bottom < 0")
            pane.evaluate("(pane) => pane.scrollTo({ top: 0, behavior: 'instant' })")
            chooser = page.get_by_role("navigation", name="Source format")
            sync_api.expect(chooser).to_have_css("border-radius", "999px")
            selected = chooser.get_by_role("link", name="Rendered", exact=True)
            sync_api.expect(selected).to_have_attribute("aria-current", "page")
            next_tab = chooser.get_by_role("link", name="Source", exact=True)
            next_tab.hover()
            sync_api.expect(next_tab).to_have_css("text-decoration-line", "none")
            selected.focus()
            page.keyboard.press("Tab")
            sync_api.expect(next_tab).to_be_focused()
            sync_api.expect(next_tab).to_have_css("outline-style", "solid")
            assert page.locator(".explainer-header").evaluate(
                "(header) => header.scrollWidth <= header.clientWidth"
            )
            page.get_by_role("navigation", name="KPress documentation").get_by_role(
                "link", name="Features", exact=True
            ).click()
            preview = page.locator(".explainer-sample").filter(has_text="Structural devices sample")
            preview.locator("summary").press("Enter")
            embedded_fold = (
                preview.frame_locator("iframe").locator("#closed-note").get_by_role("button")
            )
            sync_api.expect(embedded_fold).to_have_attribute("aria-expanded", "false")
            embedded_fold.press("Enter")
            sync_api.expect(embedded_fold).to_have_attribute("aria-expanded", "true")
            preview.get_by_role(
                "link", name="Open Structural devices sample and its source views"
            ).click()
            samples = page.get_by_role("navigation", name="Sample documents")
            fold = page.locator("#closed-note").get_by_role("button")
            sync_api.expect(fold).to_have_attribute("aria-expanded", "false")
            fold.press("Enter")
            sync_api.expect(fold).to_have_attribute("aria-expanded", "true")
            # Reach the native link using the keyboard while its enhancement is still pending.
            definition_module: list[Any] = []

            def hold_definition_module(route: Any) -> None:
                definition_module.append(route)

            preview_request = re.compile(r"/definitions/preview\.[0-9a-f]+\.js$")
            page.route(preview_request, hold_definition_module)
            with page.expect_request(preview_request):
                samples.get_by_role("link", name="Combined", exact=True).click(no_wait_after=True)
            page.wait_for_url("**/samples/combined.html", wait_until="commit")
            link = page.get_by_role("link", name="cache key", exact=True)
            link.focus()
            page.keyboard.press("Shift+Tab")
            page.keyboard.press("Tab")
            sync_api.expect(link).to_be_focused()
            assert link.evaluate("link => link.matches(':focus-visible')")
            (preview_script,) = definition_module
            preview_script.continue_()
            panel = page.locator(
                '[data-kpress-term="cache-key"] + .kpress-term-preview-anchor .kpress-term-preview'
            )
            sync_api.expect(panel).to_be_visible()
            link.press("Escape")
            sync_api.expect(panel).to_be_hidden()

            static = browser.new_page(
                java_script_enabled=False, viewport={"width": 390, "height": 780}
            )
            static.goto(f"{home}samples/math.html")
            formats = static.get_by_role("navigation", name="Source format")
            starting_box = formats.bounding_box()
            assert starting_box is not None
            for label in ("Source", "HTML"):
                choice = formats.get_by_role("link", name=label, exact=True)
                choice.click()
                sync_api.expect(choice).to_have_attribute("aria-current", "page")
                highlighted = static.locator('.kpress-source code [class^="kpress-token-"]').first
                sync_api.expect(highlighted).to_be_visible()
                assert static.locator(".kpress-source pre").evaluate(
                    "(pre) => pre.scrollWidth <= pre.clientWidth + 1"
                )
                box = formats.bounding_box()
                assert box is not None
                assert box["x"] == pytest.approx(starting_box["x"], abs=1)
                assert box["y"] == pytest.approx(starting_box["y"], abs=1)
            formats.get_by_role("link", name="Rendered", exact=True).click()
            equations = static.locator(".kpress-math-display .kpress-math-semantic math")
            sync_api.expect(equations).to_have_count(3)
            for equation in equations.all():
                sync_api.expect(equation).to_be_visible()
            static.emulate_media(media="print")
            sync_api.expect(formats).to_be_hidden()
        finally:
            browser.close()
