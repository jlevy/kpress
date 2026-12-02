"""Assemble the KPress explainer from the current docs and the module fixture site."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markdown_it import MarkdownIt

from kpress.definitions import DefinitionsModule
from kpress.format import DocumentInput, RenderedPage, RenderOptions, render_page
from kpress.format.assets import content_hash, read_package_bytes
from kpress.publish import load_config
from kpress.publish.frontmatter import read_document_source

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
READING_URL = "index.html"
ASSET_DIR = "_kpress/assets"
REFERENCES = {
    "getting-started.md": REPO / "README.md",
    "kpress-design.md": REPO / "docs/kpress-design.md",
    "kpress-block-language.md": REPO / "docs/kpress-block-language.md",
    "kpress-static-publish.runbook.md": REPO / "docs/kpress-static-publish.runbook.md",
    "kpress-operations-and-host-integration.md": REPO
    / "docs/kpress-operations-and-host-integration.md",
    "design-publication-system.md": REPO / "docs/design-publication-system.md",
    "modules.md": REPO / "docs/modules/README.md",
    "design-devices-module.md": REPO / "src/kpress/devices/design-devices-module.md",
    "design-definitions-module.md": REPO / "src/kpress/definitions/design-definitions-module.md",
}
SECTIONS = (
    ("kpress-core", "KPress Core"),
    ("structural-devices", "Structural Devices"),
    ("definitions", "Definitions"),
)
FOOTER_MARKER = "<!-- This document follows common-doc-guidelines.md."


@dataclass(frozen=True)
class View:
    route: str
    label: str
    source_name: str


VIEWS = (
    View(READING_URL, "Read", "explainer.md"),
    View("explainer-markdown.html", "Markdown", "explainer.md"),
    View("explainer-html.html", "HTML", READING_URL),
    View("explainer-yaml.html", "YAML config", "kpress.yml"),
    View("explainer-json.html", "Glossary JSON", "glossary.json"),
)


def _excerpt(path: Path, heading: str, *, first_paragraph: bool = False) -> str:
    """Select Markdown by heading, retaining the source lines within the section."""
    source = read_document_source(path).body
    body, marker, footer = source.rpartition(FOOTER_MARKER)
    if marker and footer.rstrip().endswith("-->"):
        source = body
    tokens = MarkdownIt("commonmark", {"html": True}).parse(source)
    headings = [
        (index, token.tag, token.map, tokens[index + 1].content)
        for index, token in enumerate(tokens)
        if token.type == "heading_open" and token.map is not None
    ]
    matches = [row for row in headings if row[3] == heading]
    if len(matches) != 1:
        raise ValueError(f"{path}: expected one heading named {heading!r}, found {len(matches)}")
    index, level, span, _ = matches[0]
    next_heading = next(
        (
            (i, other_span[0])
            for i, other, other_span, _ in headings
            if i > index and other <= level
        ),
        (len(tokens), len(source.splitlines())),
    )
    end_index, end_line = next_heading
    start_line = span[1]
    if first_paragraph:
        paragraph = next(
            (
                token.map
                for token in tokens[index + 3 : end_index]
                if token.type == "paragraph_open" and token.level == 0 and token.map is not None
            ),
            None,
        )
        if paragraph is None:
            raise ValueError(f"{path}: heading {heading!r} has no introductory paragraph")
        start_line, end_line = paragraph
    return "\n".join(source.splitlines()[start_line:end_line]).strip()


def explainer_markdown(templates: Environment) -> str:
    """Build the reading source from the wrapper and its maintained excerpts."""
    return templates.get_template("explainer.md.jinja").render(
        purpose=_excerpt(REFERENCES["kpress-design.md"], "Purpose"),
        lifecycle=_excerpt(REFERENCES["kpress-design.md"], "Data Model Lifecycle"),
        devices=_excerpt(
            REFERENCES["design-devices-module.md"], "Devices Module Design", first_paragraph=True
        ),
        definitions=_excerpt(
            REFERENCES["design-definitions-module.md"],
            "Definitions Module Design",
            first_paragraph=True,
        ),
        plain_example=_excerpt(HERE / "content/plain.md", "Publication Checklist"),
        device_example=_excerpt(HERE / "content/index.md", "Devices in Use"),
        combined_example=_excerpt(HERE / "content/combined.md", "Choose the Inputs"),
    )


def _add_page(files: dict[str, bytes], route: str, page: RenderedPage) -> None:
    if page.diagnostics:
        raise ValueError(f"{route}: received KPress diagnostics {page.diagnostics!r}")
    files[route] = page.html.encode()
    for asset in page.assets.assets:
        if asset.kind != "package" or not asset.output_path:
            raise ValueError(f"{route}: unsupported demo asset {asset.path!r}")
        dest = f"{ASSET_DIR}/{asset.output_path}"
        if dest in files:
            if content_hash(files[dest]) != asset.content_hash:
                raise ValueError(f"{route}: conflicting KPress asset {dest!r}")
            continue
        data = read_package_bytes(asset.path)
        if content_hash(data) != asset.content_hash:
            raise ValueError(f"{route}: KPress asset hash mismatch for {asset.path!r}")
        files[dest] = data


def render_site() -> dict[str, bytes]:
    """Render the explainer, existing demo pages, source views, and their assets."""
    templates = Environment(
        loader=FileSystemLoader(HERE / "templates"),
        autoescape=select_autoescape(("html",)),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    config = load_config(HERE / "kpress.yml")
    options = RenderOptions(
        modules=config.format.modules,
        asset_mode=config.publish.resolved_asset_mode(),
        asset_url_prefix=f"./{ASSET_DIR}/",
    )
    sample_options = replace(options, asset_url_prefix=f"../{ASSET_DIR}/")
    files = {f"reference/{name}": path.read_bytes() for name, path in REFERENCES.items()}
    for source in sorted((HERE / "content").glob("*.md")):
        doc = read_document_source(source)
        route = f"samples/{source.stem}.html"
        _add_page(
            files,
            route,
            render_page(
                DocumentInput(
                    title=str(doc.metadata.get("title") or source.stem),
                    source_text=doc.body,
                    source_path=source.name,
                    logical_path=f"/{route}",
                    body_markdown=doc.body,
                    frontmatter=doc.metadata,
                    sidematter=doc.sidematter,
                    trust_mode="sanitized",
                ),
                sample_options,
            ),
        )

    header = templates.get_template("explainer-header.html")
    chrome = replace(
        options,
        modules=tuple(
            replace(module, glossary_href=f"samples/{module.glossary_href}")
            if isinstance(module, DefinitionsModule) and module.glossary_href
            else module
            for module in options.modules
        ),
        palette="warm",
        content_card=False,
        include_toc="off",
        show_frontmatter=False,
        head_extra_html=templates.get_template("explainer-head.html").render(),
        widgets={
            "settings": {"choosers": ["theme", "reading-font"]},
            "doc-actions": {"markdown": False},
        },
    )
    markdown = explainer_markdown(templates)
    sources = {
        "explainer.md": markdown,
        "kpress.yml": (HERE / "kpress.yml").read_text(encoding="utf-8"),
        "glossary.json": (HERE / "glossary.json").read_text(encoding="utf-8"),
    }
    for view in VIEWS:
        reading = view.route == READING_URL
        view_options = replace(
            chrome,
            print_profile="document" if reading else "source",
            modules=chrome.modules if reading else (),
            header_html=header.render(
                sections=SECTIONS, views=VIEWS, current=view.route, reading_url=READING_URL
            ),
        )
        text = sources[view.source_name]
        page = render_page(
            DocumentInput(
                title="KPress" if reading else f"KPress · {view.label}",
                source_text=text,
                source_path=view.source_name,
                logical_path=f"/{view.route}",
                trust_mode="sanitized",
            ),
            view_options,
        )
        _add_page(files, view.route, page)
        if reading:
            sources[view.route] = page.html

    files["explainer.md"] = markdown.encode()
    files["explainer.css"] = (HERE / "explainer.css").read_bytes()
    files[".nojekyll"] = b""
    return files


def build(output_dir: Path) -> Path:
    """Write the static edition and return the entry page."""
    for name, content in render_site().items():
        path = output_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return output_dir / READING_URL


def serve(port: int) -> None:
    """Serve the generated edition on loopback without writing build artifacts."""
    files = render_site()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            route = urlsplit(self.path).path.lstrip("/") or READING_URL
            if route not in files:
                self.send_error(404)
                return
            data = files[route]
            media = guess_type(route)[0] or "application/octet-stream"
            if route.endswith(".md"):
                media = "text/plain; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", media)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(
            f"KPress Explainer at http://127.0.0.1:{server.server_port}/{READING_URL}", flush=True
        )
        server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, nargs="?", default=HERE / "public")
    parser.add_argument("--serve", action="store_true", help="Serve the edition without writing it")
    parser.add_argument("--port", type=int, default=8000, help="Loopback port for --serve")
    args = parser.parse_args()
    if args.serve:
        serve(args.port)
    else:
        print(build(args.output_dir))


if __name__ == "__main__":
    main()
