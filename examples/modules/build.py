"""Publish the maintained KPress docs and runnable fixtures as a reading site."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, replace
from functools import partial
from html import escape, unescape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from mimetypes import guess_type
from pathlib import Path
from posixpath import relpath
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import quote, unquote, urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from pygments import highlight
from pygments.formatters.html import HtmlFormatter
from pygments.lexers import get_lexer_by_name  # pyright: ignore[reportUnknownVariableType]

from kpress.format import DocumentInput, DocumentTree, RenderedPage, RenderOptions, render_page
from kpress.format.assets import content_hash, package_asset_output_path, read_package_bytes
from kpress.output import write_bytes_atomic
from kpress.publish import load_config
from kpress.publish.frontmatter import read_document_source

if TYPE_CHECKING:
    from collections.abc import Iterator
    from importlib.resources.abc import Traversable

    from jinja2 import Template

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
READING_URL = "index.html"
ASSET_DIR = "_kpress/assets"
VERSIONED_ASSET = re.compile(rf"^{re.escape(ASSET_DIR)}/[0-9a-f]{{16}}/")
UI_FONT = "source-sans-3-latin-wght-normal.woff2"
READING_FONTS = (
    "pt-serif-latin-400-normal.woff2",
    "pt-serif-latin-400-italic.woff2",
    "pt-serif-latin-700-normal.woff2",
)
SOURCE_FONT = "planetaire-mono-text-latin-400-normal.woff2"
REPO_URL = "https://github.com/jlevy/kpress"
SOURCE_MARKER = "KPRESS_EXPLAINER_SOURCE_CONTENT"
DOCUMENT_LINK = re.compile(r'(<(?P<kind>a|img)\b[^>]*?\s(?:href|src)=")([^"]+)("[^>]*>)')
DOCUMENT_TITLE = re.compile(r"<h1\b[^>]*>.*?</h1>", re.DOTALL)
HEADER_WIDGETS = ("doc-actions", "settings")
WIDGET_MOUNT = re.compile(r'<div [^>]*\bdata-kpress-widget="(?P<name>[^"]+)"[^>]*></div>')
SOURCE_HEADER = '<header class="kpress-source-header">'
SOURCE_FORMATTER: Any = cast(Any, HtmlFormatter(nowrap=True, classprefix="kpress-token-"))
SAMPLE_LINK = re.compile(
    r'<p><a href="(?P<route>samples/[^"/]+\.html)" data-explainer-doc-link>'
    r"(?P<label>[^<]+)</a></p>"
)


@dataclass(frozen=True)
class Page:
    label: str
    route: str
    source: str


FEATURES = Page("Features", "features.html", "docs/kpress-features.md")
DIAGRAMS = Page("Diagrams", "samples/diagrams.html", "examples/modules/content/diagrams.md")
EXTENSIONS = Page(
    "Extensions", "samples/extensions.html", "examples/static-site/content/extensions.md"
)
CORE = (
    Page("Overview", READING_URL, "README.md"),
    FEATURES,
    Page("Design", "design.html", "docs/kpress-design.md"),
)
MODULE_DESIGNS = (
    Page("Devices", "devices.html", "src/kpress/devices/design-devices-module.md"),
    Page("Definitions", "definitions.html", "src/kpress/definitions/design-definitions-module.md"),
)
SAMPLES = (
    Page("Plain Markdown", "samples/plain.html", "examples/modules/content/plain.md"),
    Page(
        "Reading and Print", "samples/presentation.html", "examples/modules/content/presentation.md"
    ),
    Page("Math", "samples/math.html", "examples/modules/content/math.md"),
    DIAGRAMS,
    Page("Devices", "samples/index.html", "examples/modules/content/index.md"),
    Page("Icon Gallery", "samples/icons.html", "examples/modules/content/icons.md"),
    Page("Glossary", "samples/glossary.html", "examples/modules/content/glossary.md"),
    Page("Combined", "samples/combined.html", "examples/modules/content/combined.md"),
    EXTENSIONS,
)
REFERENCES = (
    Page("Documentation", "documentation.html", "docs/README.md"),
    Page("Publication Design", "publication-design.html", "docs/design-publication-system.md"),
    Page("Module Composition", "modules.html", "docs/modules/README.md"),
    Page("Static Publishing", "static-publishing.html", "docs/kpress-static-publish.runbook.md"),
    Page(
        "Host Integration",
        "host-integration.html",
        "docs/kpress-operations-and-host-integration.md",
    ),
    Page("Running the Examples", "examples.html", "examples/modules/README.md"),
)
PAGES = (*CORE, *MODULE_DESIGNS, *SAMPLES, *REFERENCES)
ROUTES = {REPO / page.source: page.route for page in PAGES}
ROUTES.update({(REPO / page.source).with_suffix(".html"): page.route for page in SAMPLES})


def _relative(origin: str, destination: str) -> str:
    return relpath(destination, Path(origin).parent.as_posix())


def _embed_route(route: str) -> str:
    sample = Path(route)
    return sample.with_name(f"embed-{sample.name}").as_posix()


def _embed_samples(page: RenderedPage, chrome: Template) -> RenderedPage:
    """Present authored standalone sample links as inline reading previews."""
    remaining = {sample.route for sample in SAMPLES}

    def embed(match: re.Match[str]) -> str:
        route = match["route"]
        if route not in remaining:
            raise ValueError(f"Unknown or duplicate Features sample: {route}")
        remaining.remove(route)
        return chrome.render(
            part="sample", label=unescape(match["label"]), href=route, frame=_embed_route(route)
        )

    html = SAMPLE_LINK.sub(embed, page.html)
    if remaining:
        raise ValueError(f"Missing Features sample previews: {', '.join(sorted(remaining))}")
    return replace(page, html=html)


def _asset_directory() -> str:
    """Version the asset tree without changing relative references inside it."""

    def entries(directory: Traversable, prefix: str) -> Iterator[str]:
        for child in sorted(directory.iterdir(), key=lambda item: item.name):
            path = f"{prefix}{child.name}"
            if child.is_dir():
                yield from entries(child, f"{path}/")
            elif child.is_file():
                yield f"{path}:{content_hash(child.read_bytes())}"

    static = resources.files("kpress").joinpath("format", "static")
    revision = content_hash("\n".join(entries(static, "")).encode())
    return f"{ASSET_DIR}/{revision}"


def _publication_assets(asset_dir: str) -> tuple[dict[str, bytes], str]:
    """Identify the stylesheet and its glyphs by the bytes the browser receives."""
    assets: dict[str, bytes] = {}
    css = (HERE / "explainer.css").read_text(encoding="utf-8")
    css = css.replace(f"./{ASSET_DIR}/", f"./{asset_dir}/")
    for name in ("contrast-icon", "document-icon", "github-icon"):
        data = (HERE / f"{name}.svg").read_bytes()
        output = f"{name}.{content_hash(data)}.svg"
        assets[output] = data
        css = css.replace(f"./{name}.svg", f"./{output}")
    stylesheet = css.encode()
    output = f"explainer.{content_hash(stylesheet)}.css"
    assets[output] = stylesheet
    return assets, output


def _add_publication_asset(files: dict[str, bytes], source: Path) -> str:
    data = source.read_bytes()
    name = f"{source.stem}.{content_hash(data)}{source.suffix}"
    files[name] = data
    return name


def _rebase_links(tree: DocumentTree, page: Page, *, embedded: bool = False) -> DocumentTree:
    """Resolve authored repository-relative links against the mounted document."""
    source = REPO / page.source

    def rebase(match: re.Match[str]) -> str:
        prefix, _, original, suffix = match.groups()
        url = urlsplit(unescape(original))
        if embedded and match["kind"] == "a" and (url.netloc or url.path):
            suffix = suffix.removesuffix(">") + ' target="_top">'
        if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
            return prefix + original + suffix
        target = (source.parent / unquote(url.path)).resolve()
        if not target.is_relative_to(REPO):
            return prefix + original + suffix

        if target.is_dir() and target / "README.md" in ROUTES:
            target /= "README.md"
        if target in ROUTES:
            href = _relative(page.route, ROUTES[target])
            if match["kind"] == "a" and " data-kpress-term=" not in match[0]:
                suffix = suffix.removesuffix(">") + " data-explainer-doc-link>"
        elif page in SAMPLES and url.path.endswith(".html") and target.parent == source.parent:
            return prefix + original + suffix
        else:
            path = quote(target.relative_to(REPO).as_posix())
            kind = "tree" if target.is_dir() else "blob"
            href = f"{REPO_URL}/{kind}/main/{path}"
        if url.query:
            href += f"?{url.query}"
        if url.fragment:
            href += f"#{url.fragment}"
        return prefix + escape(href, quote=True) + suffix

    return replace(tree, html=DOCUMENT_LINK.sub(rebase, tree.html))


def _add_page(files: dict[str, bytes], route: str, page: RenderedPage, asset_dir: str) -> None:
    if page.diagnostics:
        raise ValueError(f"{route}: received KPress diagnostics {page.diagnostics!r}")
    files[route] = page.html.encode()
    for asset in page.assets.assets:
        if asset.kind != "package" or not asset.output_path:
            raise ValueError(f"{route}: unsupported demo asset {asset.path!r}")
        dest = f"{asset_dir}/{asset.output_path}"
        if dest in files:
            if content_hash(files[dest]) != asset.content_hash:
                raise ValueError(f"{route}: conflicting KPress asset {dest!r}")
            continue
        data = read_package_bytes(asset.path)
        if content_hash(data) != asset.content_hash:
            raise ValueError(f"{route}: KPress asset hash mismatch for {asset.path!r}")
        files[dest] = data


def _highlight_source(page: RenderedPage, source: str, language: str) -> RenderedPage:
    """Add server-rendered syntax tokens inside KPress's native source viewer."""
    lexer = get_lexer_by_name(language, stripnl=False, ensurenl=False)
    code = cast(str, highlight(source, lexer, SOURCE_FORMATTER))
    # Pygments adds a final line break to formatted text without one.
    if not source.endswith("\n"):
        code = code.removesuffix("\n")
    marker = f'<code class="language-text">{SOURCE_MARKER}</code>'
    if page.html.count(marker) != 1:
        raise ValueError("KPress source viewer did not emit its code content")
    return replace(
        page, html=page.html.replace(marker, f'<code class="language-{language}">{code}</code>', 1)
    )


def _add_publication_chrome(page: RenderedPage, chooser: str, preloads: str) -> RenderedPage:
    """Assemble the header, early font hints, and title with its format chooser."""
    shell, article, remainder = page.html.partition('<article class="kpress ')
    attributes, close, content = remainder.partition(">")
    heading = DOCUMENT_TITLE.search(content)
    if heading is None:
        raise ValueError("The KPress publication requires a visible document title")
    shell = _place_header_widgets(shell)
    shell = shell.replace('<link rel="stylesheet"', f'{preloads}<link rel="stylesheet"', 1)
    before, after = content[: heading.start()], content[heading.end() :]
    # The explainer's source views omit the pathname, so this header holds only
    # the heading. Reading views retain the body heading's rendered text and id.
    if before.endswith(SOURCE_HEADER) and after.startswith("</header>"):
        before = before.removesuffix(SOURCE_HEADER)
        after = after.removeprefix("</header>")
    title = f'<header class="explainer-title">{heading[0]}{chooser}</header>'
    return replace(page, html=f"{shell}{article}{attributes}{close}{title}{before}{after}")


def _place_header_widgets(shell: str) -> str:
    """Place the renderer's own widget mounts into the site's header slots."""
    header, end, mounts = shell.rpartition("</header>")
    widgets = {match["name"]: match[0] for match in WIDGET_MOUNT.finditer(mounts)}
    for name in HEADER_WIDGETS:
        slot = f"<!-- explainer widget: {name} -->"
        if name not in widgets or header.count(slot) != 1:
            raise ValueError(f"The publication requires a header slot and one mount for {name}")
        mount = widgets[name]
        header = header.replace(slot, mount, 1)
        mounts = mounts.replace(mount, "", 1)
    return header + end + mounts


def _render_reading(
    document: DocumentInput, options: RenderOptions, diagram: str | None
) -> RenderedPage:
    rendered = render_page(document, options)
    if diagram is None:
        return rendered
    source = '<pre class="kpress-diagram-source">'
    if rendered.html.count(source) != 1:
        raise ValueError("The Mermaid sample requires exactly one diagram source figure")
    return replace(rendered, html=rendered.html.replace(source, diagram + source, 1))


def render_site() -> dict[str, bytes]:
    """Render original Markdown, its exact source, HTML, and the package asset closure."""
    templates = Environment(
        loader=FileSystemLoader(HERE / "templates"),
        autoescape=select_autoescape(("html",)),
        undefined=StrictUndefined,
    )
    config = load_config(HERE / "kpress.yml")
    defaults = RenderOptions(
        asset_mode=config.publish.resolved_asset_mode(),
        palette=config.format.palette,
        content_card=False,
        include_toc="auto",
        toc_min_headings=3,
        toc_min_words=0,
        show_frontmatter=False,
        widgets={
            "settings": {"choosers": ["theme", "reading-font"]},
            "doc-actions": {"markdown": False},
        },
    )
    asset_dir = _asset_directory()
    files, stylesheet = _publication_assets(asset_dir)
    files[".nojekyll"] = b""
    chrome = templates.get_template("explainer.html")
    extension_assets = {
        kind: _add_publication_asset(
            files, (REPO / EXTENSIONS.source).with_name("demo") / f"extensions.{kind}"
        )
        for kind in ("css", "js")
    }
    preferences = _add_publication_asset(files, HERE / "sample-preferences.js")
    flowchart = _add_publication_asset(files, HERE / "mermaid-flow.svg")
    fonts = {
        face: f"{asset_dir}/{package_asset_output_path(f'fonts/{face}', mode=defaults.asset_mode)}"
        for face in (UI_FONT, *READING_FONTS, SOURCE_FONT)
    }
    for page in PAGES:
        doc = read_document_source(REPO / page.source)
        markdown = (REPO / page.source).read_bytes().decode("utf-8")
        first_line = doc.body.lstrip().partition("\n")[0]
        title = (
            first_line[2:]
            if first_line.startswith("# ")
            else str(doc.metadata.get("title") or page.label)
        )
        stem = page.route.removesuffix(".html")
        source_routes = (page.route, f"{stem}-source.html", f"{stem}-html.html")
        parent = FEATURES.route if page in (*SAMPLES, *MODULE_DESIGNS) else page.route
        samples = (
            [(p.label, _relative(page.route, p.route), page == p) for p in SAMPLES]
            if page in SAMPLES
            else []
        )
        options = replace(defaults, asset_url_prefix=f"./{_relative(page.route, asset_dir)}/")
        document = DocumentInput(
            title=title,
            source_text=markdown,
            body_markdown=doc.body,
            source_path=page.source,
            logical_path=f"/{page.route}",
            trust_mode="sanitized",
            frontmatter=doc.frontmatter,
            sidematter=doc.sidematter,
        )
        reading_options = replace(
            options,
            modules=config.format.modules if page in SAMPLES else (),
            transform_tree=partial(_rebase_links, page=page),
        )
        if page == EXTENSIONS:
            reading_options = replace(
                reading_options,
                widgets={**options.widgets, "minimap": "on", "theme-toggle": "on"},
            )

        extensions = (
            {kind: _relative(page.route, asset) for kind, asset in extension_assets.items()}
            if page == EXTENSIONS
            else None
        )
        diagram = (
            chrome.render(part="diagram", src=_relative(page.route, flowchart))
            if page == DIAGRAMS
            else None
        )

        if page in SAMPLES:
            route = _embed_route(page.route)
            embedded = _render_reading(
                replace(document, logical_path=f"/{route}"),
                replace(
                    reading_options,
                    widgets={**reading_options.widgets, "settings": "off", "doc-actions": "off"},
                    transform_tree=partial(_rebase_links, page=page, embedded=True),
                    head_extra_html=chrome.render(
                        part="head",
                        stylesheet=_relative(route, stylesheet),
                        extensions=extensions,
                        source_view=False,
                        embedded=True,
                        preference_sync=_relative(route, preferences),
                    ),
                ),
                diagram,
            )
            _add_page(files, route, embedded, asset_dir)
        sources = (markdown, "")
        for index, route in enumerate(source_routes):
            nav = [
                (
                    p.label,
                    _relative(page.route, p.route),
                    "page" if p.route == route else "true" if p.route == parent else None,
                )
                for p in CORE
            ]
            formats = [
                (label, _relative(page.route, dest), i == index)
                for i, (label, dest) in enumerate(
                    zip(("Rendered", "Source", "HTML"), source_routes, strict=True)
                )
            ]
            view_options = replace(
                reading_options if index == 0 else options,
                head_extra_html=chrome.render(
                    part="head",
                    stylesheet=_relative(route, stylesheet),
                    extensions=extensions if index == 0 else None,
                    source_view=index != 0,
                    embedded=False,
                    preference_sync=preferences if page == FEATURES and index == 0 else None,
                ),
                header_html=chrome.render(
                    part="navigation",
                    nav=nav,
                    samples=samples,
                    reading=index == 0,
                    repository=REPO_URL,
                ),
            )
            if index == 0:
                rendered = _render_reading(document, view_options, diagram)
                if page == FEATURES:
                    rendered = _embed_samples(rendered, chrome)
            else:
                rendered = render_page(
                    DocumentInput(
                        title=title,
                        source_text=SOURCE_MARKER,
                        source_path="",
                        logical_path=f"/{route}",
                        trust_mode="sanitized",
                    ),
                    replace(view_options, print_profile="source"),
                )
                rendered = _highlight_source(
                    rendered, sources[index - 1], "markdown" if index == 1 else "html"
                )
            chooser = chrome.render(part="formats", formats=formats)
            static_faces = (UI_FONT,) if index == 0 else (UI_FONT, SOURCE_FONT)
            reading_faces = READING_FONTS if index == 0 else ()
            preloads = chrome.render(
                part="preloads",
                fonts=[_relative(route, fonts[face]) for face in static_faces],
                reading_fonts=[_relative(route, fonts[face]) for face in reading_faces],
            )
            rendered = _add_publication_chrome(rendered, chooser, preloads)
            if index == 0:
                sources = (markdown, rendered.html)
            _add_page(files, route, rendered, asset_dir)
    for font in fonts.values():
        if font not in files:
            raise ValueError(f"KPress publication font is missing: {font}")
    return files


def build(output_dir: Path) -> Path:
    """Write the static edition and return the entry page."""
    for name, content in render_site().items():
        write_bytes_atomic(output_dir / name, content)
    return output_dir / READING_URL


def preview_server(files: dict[str, bytes], port: int) -> ThreadingHTTPServer:
    """Serve a generated or unpacked Pages payload with browser cache validators."""
    digests = {route: content_hash(data) for route, data in files.items()}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self) -> None:
            self._send_file(write_body=True)

        def do_HEAD(self) -> None:
            self._send_file(write_body=False)

        def _send_file(self, *, write_body: bool) -> None:
            route = unquote(urlsplit(self.path).path).removeprefix("/kpress/").lstrip("/")
            route = route or READING_URL
            if route not in files:
                self.send_error(404)
                return
            data = files[route]
            digest = digests[route]
            etag = f'"{digest}"'
            immutable = VERSIONED_ASSET.match(route) is not None or Path(route).stem.endswith(
                f".{digest}"
            )
            cache_control = "private, max-age=31536000, immutable" if immutable else "no-cache"
            validators = self.headers.get("If-None-Match", "").split(",")
            unchanged = any(value.strip().removeprefix("W/") in (etag, "*") for value in validators)
            self.send_response(304 if unchanged else 200)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache_control)
            if unchanged:
                self.end_headers()
                return
            media = guess_type(route)[0] or "application/octet-stream"
            self.send_header("Content-Type", media)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if write_body:
                self.wfile.write(data)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port: int, output_dir: Path | None = None) -> None:
    """Serve the current build or an unpacked artifact under its Pages subpath."""
    if output_dir is None:
        files = render_site()
    else:
        if not (output_dir / READING_URL).is_file():
            raise ValueError(f"No {READING_URL} in the unpacked Pages directory: {output_dir}")
        files = {
            path.relative_to(output_dir).as_posix(): path.read_bytes()
            for path in output_dir.rglob("*")
            if path.is_file()
        }
    with preview_server(files, port) as server:
        print(f"KPress at http://127.0.0.1:{server.server_port}/kpress/", flush=True)
        server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, nargs="?")
    parser.add_argument(
        "--serve", action="store_true", help="Serve the edition or an unpacked archive"
    )
    parser.add_argument("--port", type=int, default=8000, help="Loopback port for --serve")
    args = parser.parse_args()
    if args.serve:
        serve(args.port, args.output_dir)
    else:
        print(build(args.output_dir or HERE / "public"))


if __name__ == "__main__":
    main()
