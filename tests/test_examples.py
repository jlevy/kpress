"""End-to-end tests for the bundled examples under ``examples/``.

These run each example's ``build.py`` into a scratch directory and assert the
Markdown-to-many-URLs output, so the examples stay runnable as the public API
evolves.
"""

from __future__ import annotations

import contextlib
import functools
import importlib.util
import re
import sys
import threading
import urllib.request
import zipfile
from collections.abc import Generator
from html import unescape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from types import ModuleType

import pytest

from kpress.format.assets import content_hash

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def _load(name: str, path: Path) -> ModuleType:
    """Load an example's build.py under a unique module name."""

    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    # Register before exec so dataclass annotation resolution (which looks the
    # module up in sys.modules) works under `from __future__ import annotations`.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_static_site_example_builds_multiple_urls(tmp_path: Path) -> None:
    build_mod = _load("example_static_build", EXAMPLES / "static-site" / "build.py")
    report = build_mod.build(tmp_path)

    # One Markdown tree -> several published URLs, including a frontmatter
    # `public_path` override (/reference/api/).
    assert report.routes == {
        "/": "index.html",
        "/extensions.html": "extensions.html",
        "/guides/getting-started.html": "guides/getting-started.html",
        "/guides/markdown-features.html": "guides/markdown-features.html",
        "/reference/api/": "reference/api/index.html",
    }
    for output_path in report.routes.values():
        assert (tmp_path / output_path).is_file()

    # KPress owns the whole page: a complete <html> doc with its asset bundle.
    home = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "<!doctype html>" in home.lower()
    assert 'class="kpress' in home
    assert (tmp_path / "_kpress" / "kpress-manifest.json").is_file()
    assert any((tmp_path / "_kpress").rglob("*.css"))
    assert any((tmp_path / "_kpress").rglob("*.woff2"))

    # Extension-model demo (content/extensions.md + demo/extensions.{js,css}):
    # the site's widgets get mounts, the demo JS/CSS ship verbatim, the page
    # model carries the opaque widget config, and the head slot injects both.
    assert (tmp_path / "demo" / "extensions.js").is_file()
    assert (tmp_path / "demo" / "extensions.css").is_file()
    for widget_id in ("settings", "minimap", "theme-toggle"):
        assert f'data-kpress-widget="{widget_id}"' in home, widget_id
    assert '"choosers": ["theme", "reading-font", "font-set"]' in home
    assert '<script type="module" src="/demo/extensions.js"></script>' in home
    assert '<link rel="stylesheet" href="/demo/extensions.css">' in home
    # The demo page itself carries the injected-HTML glossary markup.
    extensions = (tmp_path / "extensions.html").read_text(encoding="utf-8")
    assert "data-gloss=" in extensions

    # Build-pipeline demo stage: every published JS asset carries the banner
    # the host stage stamped, and the manifest records the stage name.
    js_assets = list((tmp_path / "_kpress" / "assets" / "js").glob("*.js"))
    assert js_assets
    for asset in js_assets:
        assert asset.read_text(encoding="utf-8").startswith("/*!"), asset.name
    assert report.pipeline == ["license-banner"]


def test_wrapped_site_example_embeds_fragments(tmp_path: Path) -> None:
    build_mod = _load("example_wrapped_build", EXAMPLES / "wrapped-site" / "build.py")
    routes = build_mod.build(tmp_path)

    assert set(routes) == {
        "/",
        "/docs/installation/",
        "/docs/configuration/",
        "/blog/announcing/",
    }

    for url, output_path in routes.items():
        page = (tmp_path / output_path).read_text(encoding="utf-8")
        # Every page carries BOTH the outer shell and an embedded KPress
        # fragment. That is the wrapper pattern.
        assert "shell__sidebar" in page, f"{url} missing outer chrome"
        assert 'class="kpress' in page, f"{url} missing embedded KPress fragment"

    # KPress's asset bundle is self-hosted by the wrapper, fonts included.
    assert any((tmp_path / "assets" / "kpress" / "fonts").glob("*.woff2"))

    # Per-page asset sets: only the page with math pulls in KaTeX.
    announce = (tmp_path / "blog" / "announcing" / "index.html").read_text(encoding="utf-8")
    home = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "katex" in announce
    assert "katex" not in home

    # No dangling asset links anywhere in the built site.
    for html in tmp_path.rglob("*.html"):
        for ref in re.findall(r'(?:href|src)="(/assets/kpress/[^"]+)"', html.read_text()):
            assert (tmp_path / ref.lstrip("/")).is_file(), f"broken asset link {ref}"

    # Fragment defaults omit page-only settings and theme modules. The wrapper
    # serves the feature-selected closure without unrelated modules.
    js_dir = tmp_path / "assets" / "kpress" / "js"
    assert (js_dir / "icons.js").is_file(), "transitive module icons.js not copied"
    assert not (js_dir / "menu.js").exists(), "unused menu.js was copied"
    assert not (js_dir / "settings-widget.js").exists(), "unused settings widget was copied"
    assert not (js_dir / "theme.js").exists(), "unused theme resolver was copied"
    assert not (js_dir / "overlay.js").exists(), "unused overlay.js was copied"
    for module in js_dir.glob("*.js"):
        for spec in _ESM_IMPORT_RE.findall(module.read_text(encoding="utf-8")):
            if spec.startswith((".", "/")) and not spec.startswith(("http", "data:")):
                target = (module.parent / spec).resolve()
                assert target.is_file(), f"{module.name} imports missing module {spec}"


_ESM_IMPORT_RE = re.compile(r"""(?:\bfrom\b|\bimport\b)\s*\(?\s*['"]([^'"]+)['"]""")


def test_wrapped_site_zip_bundles_transitive_assets(tmp_path: Path) -> None:
    """The uploadable --zip archive must contain the full asset graph, not just
    the injected top-level modules."""

    build_mod = _load("example_wrapped_zip", EXAMPLES / "wrapped-site" / "build.py")
    build_mod.build(tmp_path)
    archive = build_mod.package_zip(tmp_path, tmp_path.parent / "wrapped-zip-test.zip")

    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
    # Transitive ESM modules and fonts must ride along in the archive.
    assert "assets/kpress/js/icons.js" in names
    assert "assets/kpress/js/menu.js" not in names
    assert "assets/kpress/js/settings-widget.js" not in names
    assert "assets/kpress/js/theme.js" not in names
    assert "assets/kpress/js/overlay.js" not in names
    assert "assets/kpress/js/toc.js" not in names
    assert any(n.startswith("assets/kpress/fonts/") and n.endswith(".woff2") for n in names)
    # Every relative import inside a bundled module must also be in the archive.
    js_modules = [n for n in names if n.startswith("assets/kpress/js/") and n.endswith(".js")]
    with zipfile.ZipFile(archive) as zf:
        for name in js_modules:
            source = zf.read(name).decode("utf-8")
            base = PurePosixPath(name).parent
            for spec in _ESM_IMPORT_RE.findall(source):
                if spec.startswith(".") and not spec.startswith(("http", "data:")):
                    resolved = (base / spec).as_posix()
                    # Normalize any ./ or ../ segments.
                    parts: list[str] = []
                    for segment in PurePosixPath(resolved).parts:
                        if segment == "..":
                            parts.pop()
                        elif segment != ".":
                            parts.append(segment)
                    assert "/".join(parts) in names, f"{name} imports unbundled {spec}"


def test_explainer_mounts_original_docs_and_highlights_exact_source() -> None:
    builder = _load("example_modules_explainer", EXAMPLES / "modules" / "build.py")
    files: dict[str, bytes] = builder.render_site()
    assert files[".nojekyll"] == b""
    assert (
        b'"selector_matches": ":is(.explainer-header nav, .explainer-formats) a[href]:not([aria-current])"'
        in files["index.html"]
    )
    stylesheets: set[str] = set()
    for name in ("index.html", "index-source.html", "samples/plain.html"):
        head = files[name].partition(b"</head>")[0]
        fonts = re.findall(rb'<link rel="preload" href="([^\"]+)" as="font"', head)
        assert len(fonts) == (2 if name.endswith("-source.html") else 1)
        assert all(font.decode().removeprefix("../") in files for font in fonts)
        assert all(re.search(rb"_kpress/assets/[0-9a-f]{16}/fonts/", font) for font in fonts)
        assert all(head.index(font) < head.index(b'<link rel="stylesheet"') for font in fonts)
        assert any(b"source-sans-3-latin-wght-normal" in font for font in fonts)
        if name.endswith("-source.html"):
            assert any(b"planetaire-mono-text-latin-400-normal" in font for font in fonts)
        else:
            serif_hints = re.findall(rb'"([^\"]*/fonts/pt-serif[^\"]+\.woff2)"', head)
            assert len(serif_hints) == 3
            for hint in serif_hints:
                assert hint.decode().removeprefix("../") in files
                assert head.index(b"root.dataset.kpressProseFont") < head.index(hint)
                assert head.index(hint) < head.index(b'<link rel="stylesheet"')
        links = re.findall(
            rb'<link rel="stylesheet" href="((?:\.\./)?explainer\.[0-9a-f]+\.css)" blocking="render">',
            head,
        )
        assert len(links) == 1
        stylesheets.add(links[0].decode().removeprefix("../"))
        assert links[0].startswith(b"../") == name.startswith("samples/")
    (stylesheet,) = stylesheets
    css = files[stylesheet]
    assert stylesheet == f"explainer.{content_hash(css)}.css"
    for name in ("contrast-icon", "document-icon", "github-icon"):
        (asset,) = re.findall(rf"\./({name}\.[0-9a-f]+\.svg)", css.decode())
        assert asset == f"{name}.{content_hash(files[asset])}.svg"
    assert b"explainer-yaml.html" not in files["index.html"]
    assert b"explainer-json.html" not in files["index.html"]
    assert b'href="features.html" data-explainer-doc-link' in files["index.html"]
    assert b'id="core-principles"' in files["index.html"]
    features = files["features.html"]
    assert re.search(
        rb'<nav class="explainer-tabs"[^>]*>\s*<a[^>]*>Overview</a>\s*'
        rb'<a href="features.html" aria-current="page">Features</a>\s*<a[^>]*>Design</a>',
        features,
    )
    assert b'href="https://github.com/jlevy/kpress" aria-label="KPress on GitHub"' in features
    for route in ("features.html", "features-source.html", "features-html.html"):
        html = files[route]
        actions = re.search(rb'<div class="explainer-actions">(.*?)\n    </div>', html, re.S)
        assert actions
        for widget in (b"doc-actions", b"settings"):
            mount = b'data-kpress-widget="' + widget + b'"'
            assert mount in actions[1]
            assert html.count(mount) == 1
    for sample in builder.SAMPLES:
        embed_route = builder._embed_route(sample.route)  # pyright: ignore[reportPrivateUsage]
        assert f'<iframe src="{embed_route}"'.encode() in features
        assert f'<a href="{sample.route}" data-explainer-doc-link'.encode() in features
        embed = files[embed_route]
        assert b'<meta name="robots" content="noindex, follow">' in embed
        assert b'class="explainer-tabs"' not in embed
        assert b'data-kpress-profile="document"' in embed
    assert b'class="kpress-diagram-image"' in files["samples/embed-diagrams.html"]
    assert b'class="kpress-diagram-source"' in files["samples/embed-diagrams.html"]
    assert b'id="kpress-minimap"' in files["samples/embed-extensions.html"]
    assert re.search(
        rb'href="glossary\.html#term-cache-key"[^>]* target="_top"',
        files["samples/embed-combined.html"],
    )
    assert b'href="index.html#worked-example"' in files["samples/glossary.html"]
    assert b'href="glossary.html#term-cache-key"' in files["samples/combined.html"]
    assert b'href="design.html" data-explainer-doc-link' in files["index.html"]
    assert b'href="plain.html">Plain Markdown</a>' in files["samples/combined.html"]
    assert b'href="plain.html" data-explainer-doc-link' not in files["samples/combined.html"]
    assert (
        b'href="glossary.html#term-cache-key" data-explainer-doc-link'
        not in files["samples/combined.html"]
    )
    assert b"data-kpress-term-previews" in files["samples/combined.html"]
    assert b"closed-note" in files["samples/index.html"]
    assert b"kpress-footnote-ref" in files["samples/plain.html"]
    assert b"<mtable" in files["samples/math.html"]
    assert b"<msqrt" in files["samples/math.html"]
    for suffix in ("", "-source", "-html"):
        html = files[f"samples/math{suffix}.html"]
        assert b"<title>Packing Unit Squares</title>" in html
        assert re.search(rb"</h1>\s*<div class=\"explainer-view-tools", html)

    original_paths = {
        "index": "README.md",
        "features": "docs/kpress-features.md",
        "design": "docs/kpress-design.md",
        "devices": "src/kpress/devices/design-devices-module.md",
        "definitions": "src/kpress/definitions/design-definitions-module.md",
        "samples/combined": "examples/modules/content/combined.md",
        "samples/math": "examples/modules/content/math.md",
    }
    for stem, path in original_paths.items():
        reading = files[f"{stem}.html"]
        assert b'data-kpress-profile="document"' in reading
        assert b'class="explainer-tabs"' in reading
        assert b'<meta name="robots" content="noindex, follow">' not in reading
        original = (EXAMPLES.parent / path).read_bytes()
        for suffix, content in (("source", original), ("html", reading)):
            view = files[f"{stem}-{suffix}.html"].decode()
            assert "kpress-source-truncation-warning" not in view
            assert '<meta name="robots" content="noindex, follow">' in view
            assert '<p class="kpress-source-meta">' not in view
            visible = re.search(r'<pre class="kpress-code"><code[^>]*>(.*?)</code>', view, re.S)
            assert visible and "kpress-token-" in visible[1]
            text = re.sub(r"</?span[^>]*>", "", visible[1])
            assert unescape(text).encode() == content

    assert b'id="block-language"' in files["design.html"]
    assert b'href="design.html#block-language" data-explainer-doc-link' in files["devices.html"]
    assert b'href="design.html#block-language" data-explainer-doc-link' in files["definitions.html"]
    for name in ("devices.html", "definitions.html"):
        assert b">Live example</a>" not in files[name]


@contextlib.contextmanager
def serve_example(directory: Path) -> Generator[str, None, None]:
    """Serve ``directory`` on an ephemeral port for the duration of the block."""

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(directory))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _get(base_url: str, path: str) -> tuple[int, bytes]:
    with urllib.request.urlopen(base_url + path, timeout=5) as response:
        return response.status, response.read()


@pytest.mark.parametrize(
    ("module_name", "build_path"),
    [
        ("example_static_nav", EXAMPLES / "static-site" / "build.py"),
        ("example_wrapped_nav", EXAMPLES / "wrapped-site" / "build.py"),
    ],
)
def test_built_site_is_navigable_over_http(
    tmp_path: Path, module_name: str, build_path: Path
) -> None:
    """End to end: serve the built site and crawl every internal link + asset."""

    build_mod = _load(module_name, build_path)
    build_mod.build(tmp_path)

    with serve_example(tmp_path) as base_url:
        status, home = _get(base_url, "/")
        assert status == 200
        assert b'class="kpress' in home, "home page is missing the rendered document"

        # Follow every site-absolute reference on the home page (navigation
        # links, cross-page links, and asset URLs) and require each to load.
        refs = sorted(set(re.findall(rb'(?:href|src)="(/[^"#]*)"', home)))
        assert refs, "home page has no internal links to navigate"
        for ref in refs:
            ref_status, _ = _get(base_url, ref.decode())
            assert ref_status == 200, f"{ref!r} did not serve (status {ref_status})"


def test_single_doc_example_publishes_programmatically(tmp_path: Path) -> None:
    """The library-call exemplar: one doc, a typed KPressConfig, no YAML file."""

    build_mod = _load("example_single_doc_build", EXAMPLES / "single-doc" / "build.py")
    report = build_mod.build(tmp_path)

    assert report.routes == {"/": "index.html"}
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    # The injected title (frontmatter staged by the host) drives <title>.
    assert "<title>A Single Published Document</title>" in html
    # Chrome slots arrived as plain strings.
    assert "&larr; back home" in html
    assert "--kpress-host-settings-inset-block: 1rem" in html
    # Widget selection rode through to the page model.
    assert '"choosers": ["theme", "reading-font"]' in html
    # No kpress.yml anywhere in the example (the point of the exemplar).
    assert not (EXAMPLES / "single-doc" / "kpress.yml").exists()
