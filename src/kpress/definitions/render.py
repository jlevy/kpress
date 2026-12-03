"""The ``definitions`` render module: glossary entries, term links, and previews.

Syntax, registered only when a host enables the module with a ``DefinitionSet``::

    <k-block kind="glossary">

    </k-block>

    <k-block kind="glossary" group="graphs">

    </k-block>

    <k-block kind="term" ref="directed-acyclic-graph">

    </k-block>

    A [DAG](term:directed-acyclic-graph) is ...   a term link
    A [](term:vertex) is ...                       link text from the record

Entries are generated as Markdown and parsed with the document, so their headings get
the document's slugs and TOC entries, their Markdown gets the document's trust policy,
and each entry heading carries the record's authored id as its stable anchor.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from collections.abc import Mapping, MutableMapping, Sequence
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from markdown_it.rules_core import StateCore
from markdown_it.token import Token

from kpress.definitions.check import url_problem
from kpress.definitions.contract import DEFINITIONS_STYLESHEET, MODULE_ID, PREVIEW_SCRIPT
from kpress.definitions.records import DefinitionEntry, DefinitionSet
from kpress.format.kblock import serialize_kblock_attrs
from kpress.format.markdown import HEADING_ID_META
from kpress.format.model import Diagnostic
from kpress.format.modules import (
    ModuleRenderContext,
    ModuleUsage,
    module_package_manifest,
    module_usage,
    record_module_diagnostic,
)

if TYPE_CHECKING:
    from markdown_it import MarkdownIt
    from markdown_it.renderer import RendererHTML

    from kpress.format.assets import AssetLoading, AssetManifest
    from kpress.format.model import AssetMode

_PREVIEW_CORE_MODULES = ("js/runtime.js", "js/overlay.js", "js/viewport.js")

_SNIPPET_ENV_KEY = "kpress_definitions_snippet"
_PREVIEW_ENV_KEY = "kpress_definitions_preview_document_env"
_RENDERED_ENV_KEY = "kpress_definitions_rendered"
_TERM_SCHEME = "term:"
_ANCHOR_PREFIX_RE = re.compile(r"(?:[a-z][a-z0-9-]*)?")
_ASCII_PUNCTUATION = re.compile(r"([!-/:-@\[-`{-~])")
_ID_ATTR_RE = re.compile(r'\s(?:id|aria-labelledby|aria-describedby)="[^"]*"')


@dataclass(frozen=True)
class DefinitionsModule:
    """Enable glossary entries and ``term:`` links for a render.

    ``glossary_href`` is the page that holds the full entries, such as
    ``"glossary.html"``. A term link resolves to the entry on the same page when the
    document renders it, otherwise to ``glossary_href``. ``anchor_prefix`` precedes each
    authored id in the entry's anchor (``""`` keeps ids already published bare).
    ``previews`` adds the optional, script-enhanced preview of a term's short definition;
    ``preview_ids`` limits it to the records a host selected (``None`` means all).
    """

    definitions: DefinitionSet
    glossary_href: str | None = None
    anchor_prefix: str = "term-"
    heading_level: int = 3
    previews: bool = False
    preview_ids: frozenset[str] | None = None
    related_label: str = "Related"
    sources_label: str = "Sources"
    teaching_label: str = "Where this is explained"

    def __post_init__(self) -> None:
        from kpress.errors import KPressInvalidRequestError

        if not _ANCHOR_PREFIX_RE.fullmatch(self.anchor_prefix):
            msg = f"Invalid anchor_prefix {self.anchor_prefix!r}; expected lowercase kebab-case"
            raise KPressInvalidRequestError(msg)
        if not 2 <= self.heading_level <= 6:
            msg = f"Invalid heading_level {self.heading_level!r}; expected 2 through 6"
            raise KPressInvalidRequestError(msg)
        if self.glossary_href is not None and (
            "#" in self.glossary_href
            or url_problem(self.glossary_href, allow_relative=True) is not None
        ):
            msg = (
                f"Invalid glossary_href {self.glossary_href!r}. Use a relative path, site-root "
                "path, or HTTP(S) URL without a fragment."
            )
            raise KPressInvalidRequestError(msg)

    @classmethod
    def from_file(
        cls, path: str | os.PathLike[str], *, check: bool = True, **options: Any
    ) -> DefinitionsModule:
        """Load records from a JSON file and, by default, check them first.

        ``path`` is a filesystem path (a ``str`` here is a path, unlike
        ``load_definitions``, which reads a ``str`` as JSON text). With ``check`` on,
        any error-severity diagnostic raises ``KPressDefinitionsError`` carrying the
        checker's diagnostics, the same gate a ``kpress.yml`` build applies.
        ``options`` are the module's other settings.
        """

        from kpress.definitions.check import check_definitions
        from kpress.definitions.records import KPressDefinitionsError, load_definitions

        definitions = load_definitions(Path(path))
        if check:
            errors = [d for d in check_definitions(definitions) if d.severity == "error"]
            if errors:
                raise KPressDefinitionsError(errors)
        return cls(definitions=definitions, **options)

    @property
    def module_id(self) -> str:
        return MODULE_ID

    def anchor(self, entry_id: str) -> str:
        """The fragment id of an entry: ``anchor_prefix`` followed by its authored id."""

        return f"{self.anchor_prefix}{entry_id}"

    # -- Markdown ------------------------------------------------------------------

    def configure_markdown(self, md: MarkdownIt, context: ModuleRenderContext) -> None:
        del context
        md.core.ruler.after(
            "kpress_kblock_blocks", "kpress_definitions_entries", self._expand_entries(md)
        )
        md.core.ruler.after(
            "kpress_kblock_inline", "kpress_definitions_inline", self._check_inline_entries
        )
        md.core.ruler.after("inline", "kpress_definitions_links", self._resolve_links(md))
        rules = cast("Any", md.renderer).rules
        rules["kpress_term_open"] = self._render_term_open
        rules["kpress_term_close"] = _render_close("section")
        rules["kpress_glossary_open"] = _render_glossary_open
        rules["kpress_glossary_close"] = _render_close("div")

    def _render_term_open(
        self, tokens: list[Token], idx: int, _options: object, _env: object
    ) -> str:
        entry_id = str(tokens[idx].meta["entry_id"])
        attrs = _wrapper_attrs(tokens[idx], "kpress-term")
        attrs["data-kpress-term"] = entry_id
        return f"<section{serialize_kblock_attrs(attrs)}>\n"

    def _expand_entries(self, md: MarkdownIt) -> Any:
        by_id = self.definitions.by_id()

        def rule(state: StateCore) -> None:
            if state.env.get(_SNIPPET_ENV_KEY):
                return
            rendered = cast("list[str]", state.env.setdefault(_RENDERED_ENV_KEY, []))

            def expand(tokens: list[Token]) -> list[Token]:
                out: list[Token] = []
                idx = 0
                while idx < len(tokens):
                    token = tokens[idx]
                    kind = str(token.attrGet("kind") or "")
                    if token.type != "kblock_open" or kind not in {"term", "glossary"}:
                        out.append(token)
                        idx += 1
                        continue
                    close = _matching_close(tokens, idx)
                    body = expand(tokens[idx + 1 : close])
                    line = token.map[0] + 1 if token.map else None
                    attrs = _definition_attrs(token, kind, state.env, line)
                    if attrs is None:
                        out.extend(body)
                    elif kind == "term":
                        entry_id = str(token.attrGet("ref") or "")
                        entry = by_id.get(entry_id)
                        if entry is None:
                            _diagnose(
                                state.env,
                                "unknown_term",
                                f"Definition block ref={entry_id!r} names no record."
                                if entry_id
                                else 'A <k-block kind="term"> needs a definition ref.',
                                line,
                            )
                            out.extend(body)
                        else:
                            entry_tokens = self._entry_tokens(md, entry, state.env)
                            entry_tokens[0].attrs.update(attrs)
                            out.extend(entry_tokens)
                            out.extend(body)
                            out.append(Token("kpress_term_close", "section", -1))
                            rendered.append(entry.id)
                            module_usage(state.env, MODULE_ID).add("entries", entry.id)
                    else:
                        group = str(token.attrGet("group") or "")
                        entries, group_headings = self._glossary_selection(group, state.env, line)
                        opener = Token("kpress_glossary_open", "div", 1)
                        opener.attrs.update(attrs)
                        out.append(opener)
                        out.extend(body)
                        current_group: str | None = None
                        for entry in entries:
                            if group_headings and entry.group != current_group:
                                current_group = entry.group
                                title = self._group_title(current_group)
                                if title:
                                    out.extend(
                                        _parse_snippet(
                                            md,
                                            f"{'#' * (self.heading_level - 1)} {_escape_md(title)}",
                                            state.env,
                                        )
                                    )
                            out.extend(self._entry_tokens(md, entry, state.env))
                            out.append(Token("kpress_term_close", "section", -1))
                            rendered.append(entry.id)
                            module_usage(state.env, MODULE_ID).add("entries", entry.id)
                        out.append(Token("kpress_glossary_close", "div", -1))
                    idx = close + 1
                return out

            state.tokens = expand(state.tokens)

        return rule

    def _check_inline_entries(self, state: StateCore) -> None:
        for token in state.tokens:
            if token.type != "inline" or not token.children:
                continue
            for child in token.children:
                if child.type == "kblock_inline_open" and child.attrGet("kind") in {
                    "term",
                    "glossary",
                }:
                    _diagnose(
                        state.env,
                        "invalid_definition_block",
                        "Definition entries and glossaries need block-level <k-block> elements.",
                        token.map[0] + 1 if token.map else None,
                    )

    def _glossary_selection(
        self, group: str, env: MutableMapping[str, Any], line: int | None
    ) -> tuple[list[DefinitionEntry], bool]:
        entries = list(self.definitions.entries)
        if group:
            if group not in {item.id for item in self.definitions.groups}:
                _diagnose(env, "unknown_glossary_group", f"No definition group {group!r}.", line)
                return [], False
            return [entry for entry in entries if entry.group == group], False
        if not self.definitions.groups:
            return entries, False
        order = {item.id: index for index, item in enumerate(self.definitions.groups)}
        entries.sort(key=lambda entry: order.get(entry.group or "", len(order)))
        return entries, True

    def _group_title(self, group: str | None) -> str | None:
        for item in self.definitions.groups:
            if item.id == group:
                return item.title
        return None

    def _entry_tokens(
        self,
        md: MarkdownIt,
        entry: DefinitionEntry,
        env: MutableMapping[str, Any],
    ) -> list[Token]:
        opener = Token("kpress_term_open", "section", 1)
        opener.meta["entry_id"] = entry.id
        body = _parse_snippet(md, self.entry_markdown(entry), env)
        # The entry heading carries the authored anchor, reserved ahead of every slug, so
        # a heading rename never moves it and no ordinary heading can take it.
        heading = next(token for token in body if token.type == "heading_open")
        heading.meta[HEADING_ID_META] = self.anchor(entry.id)
        return [opener, *body]

    def entry_markdown(self, entry: DefinitionEntry) -> str:
        """The Markdown body of a full entry (heading, definition, and details).

        Exposed so a host can check exactly what a glossary page will say, for example
        in a raw Markdown twin of the page.
        """

        by_id = self.definitions.by_id()
        blocks = [
            f"{'#' * self.heading_level} {_escape_md(entry.term)}",
            "{.kpress-term-definition}\n" + entry.short_definition.strip(),
        ]
        if entry.notation:
            blocks.append(entry.notation.strip())
        if entry.detail:
            blocks.append(entry.detail.strip())
        related = [by_id[item] for item in entry.related if item in by_id]
        if related:
            links = ", ".join(f"[{_escape_md(item.term)}](term:{item.id})" for item in related)
            blocks.append(f"{{.kpress-term-related}}\n{self.related_label}: {links}.")
        if entry.sources:
            parts: list[str] = []
            for source in entry.sources:
                text = _escape_md(
                    f"{source.label}, {source.locator}" if source.locator else source.label
                )
                parts.append(_markdown_link(text, source.url) if source.url else text)
            blocks.append(f"{{.kpress-term-sources}}\n{self.sources_label}: {'; '.join(parts)}.")
        if entry.teaching_href:
            label = _escape_md(entry.teaching_label or self.teaching_label)
            blocks.append(
                f"{{.kpress-term-teaching}}\n{_markdown_link(label, entry.teaching_href)}"
            )
        return "\n\n".join(blocks) + "\n"

    def _resolve_links(self, md: MarkdownIt) -> Any:
        by_id = self.definitions.by_id()

        def rule(state: StateCore) -> None:
            preview_env = cast("MutableMapping[str, Any] | None", state.env.get(_PREVIEW_ENV_KEY))
            if preview_env is None and state.env.get(_SNIPPET_ENV_KEY):
                return
            env = state.env if preview_env is None else preview_env
            rendered = set(cast("list[str]", env.get(_RENDERED_ENV_KEY, [])))
            for block in state.tokens:
                if block.type != "inline" or not block.children:
                    continue
                children = block.children
                index = 0
                while index < len(children):
                    token = children[index]
                    href = str(token.attrGet("href") or "")
                    if token.type == "link_open" and href.startswith(_TERM_SCHEME):
                        self._resolve_link(
                            md,
                            children,
                            index,
                            by_id,
                            rendered,
                            env,
                            block,
                            collect_usage=preview_env is None,
                        )
                    index += 1

        return rule

    def _resolve_link(
        self,
        md: MarkdownIt,
        children: list[Token],
        index: int,
        by_id: Mapping[str, DefinitionEntry],
        rendered: set[str],
        env: MutableMapping[str, Any],
        block: Token,
        *,
        collect_usage: bool,
    ) -> None:
        token = children[index]
        entry_id = str(token.attrGet("href"))[len(_TERM_SCHEME) :]
        close = _matching_link_close(children, index)
        line = block.map[0] + 1 if block.map else None
        entry = by_id.get(entry_id)
        if entry is None:
            _diagnose(env, "unknown_term", f"Term link `term:{entry_id}` names no record.", line)
            token.hidden = True
            if close is not None:
                children[close].hidden = True
            return
        if close == index + 1:
            text = Token("text", "", 0)
            text.content = entry.term
            children.insert(index + 1, text)
        anchor = self.anchor(entry.id)
        if entry.id in rendered:
            href = f"#{anchor}"
        elif self.glossary_href is not None:
            href = f"{self.glossary_href}#{anchor}"
        else:
            href = f"#{anchor}"
            _diagnose(
                env,
                "term_entry_missing",
                f"Term link `term:{entry_id}` has no entry on this page and no glossary_href.",
                line,
            )
        token.attrSet("href", href)
        token.attrSet(
            "class", " ".join(filter(None, (str(token.attrGet("class") or ""), "kpress-term-link")))
        )
        token.attrSet("data-kpress-term", entry.id)
        # Preview links use the same destinations, but do not make more previews.
        if not collect_usage:
            return
        usage = module_usage(env, MODULE_ID)
        usage.add("links", entry.id)
        if self.previews and (self.preview_ids is None or entry.id in self.preview_ids):
            token.attrSet("data-kpress-no-tooltip", "")
            previews = cast("dict[str, dict[str, str]]", usage.facts.setdefault("previews", {}))
            if entry.id not in previews:
                previews[entry.id] = {
                    "href": href,
                    "label": entry.term,
                    "html": _render_inline(md, entry.short_definition, env),
                }

    # -- After sanitization --------------------------------------------------------

    def finalize_html(self, html: str, usage: Any, context: ModuleRenderContext) -> str:
        facts = cast("ModuleUsage", usage)
        entries = facts.values("entries")
        if entries:
            parser = _IdAttributeCounter()
            parser.feed(html)
            parser.close()
            for entry_id in entries:
                anchor = self.anchor(entry_id)
                count = parser.ids[anchor]
                if count > 1:
                    facts.diagnostics.append(
                        Diagnostic(
                            type="term_anchor_collision",
                            message=(
                                f"The entry anchor #{anchor} appears {count} times on this page; "
                                "rename the colliding heading or id, or set anchor_prefix."
                            ),
                            location=f"#{anchor}",
                        )
                    )
        previews = cast("dict[str, dict[str, str]]", facts.facts.get("previews", {}))
        if not self.previews or not previews:
            return html
        items: list[str] = []
        for entry_id in sorted(previews):
            preview = previews[entry_id]
            body = _ID_ATTR_RE.sub("", context.sanitize(preview["html"]))
            items.append(
                f'<div data-kpress-term-preview="{escape(entry_id, quote=True)}" '
                f'data-kpress-term-href="{escape(preview["href"], quote=True)}" '
                f'data-kpress-term-label="{escape(preview["label"], quote=True)}">'
                f"{body}</div>"
            )
        pool = (
            '<template class="kpress-term-previews" data-kpress-term-previews>'
            + "".join(items)
            + "</template>"
        )
        return f"{html}\n{pool}"

    def asset_manifest(self, usage: Any, *, mode: AssetMode, prefix: str) -> AssetManifest:
        facts = cast("ModuleUsage", usage)
        files: list[tuple[str, AssetLoading, bool]] = [(DEFINITIONS_STYLESHEET, "stylesheet", True)]
        core: Sequence[str] = ()
        if self.previews and facts.facts.get("previews"):
            files.append((PREVIEW_SCRIPT, "module", True))
            core = _PREVIEW_CORE_MODULES
        return module_package_manifest(files, mode=mode, prefix=prefix, core_modules=core)


def definitions_module_from_config(
    settings: Mapping[str, object], *, base_dir: Path | None = None
) -> DefinitionsModule:
    """Build a DefinitionsModule from ``format.modules.definitions`` in kpress.yml.

    Keys: ``file`` (required; the normalized definitions JSON, relative to the config),
    ``glossary_href``, ``anchor_prefix``, ``heading_level``, ``previews``, and the three
    label settings. The file is checked when the config loads, and any error fails the
    build with the checker's diagnostics.
    """

    from kpress.definitions.records import KPressDefinitionsError
    from kpress.errors import KPressPublishError

    allowed = {
        "file",
        "preview_ids",
        "glossary_href",
        "anchor_prefix",
        "heading_level",
        "previews",
        "related_label",
        "sources_label",
        "teaching_label",
    }
    unknown = set(settings) - allowed
    if unknown:
        msg = f"Unknown format.modules.definitions keys: {', '.join(sorted(unknown))}"
        raise KPressPublishError(msg)
    raw_file = settings.get("file")
    if not isinstance(raw_file, str) or not raw_file:
        msg = "format.modules.definitions.file must name the definitions JSON file"
        raise KPressPublishError(msg)
    path = Path(raw_file)
    if not path.is_absolute() and base_dir is not None:
        path = base_dir / path
    try:
        definitions = DefinitionsModule.from_file(path).definitions
    except KPressDefinitionsError as exc:
        lines = "\n".join(
            f"  {d.location or d.entry_id or path.name}: {d.code}: {d.message}"
            for d in exc.diagnostics
        )
        msg = f"Definitions file {path} failed its check:\n{lines}"
        raise KPressPublishError(msg) from exc
    except OSError as exc:
        msg = f"Cannot read definitions file {path}: {exc}"
        raise KPressPublishError(msg) from exc
    options: dict[str, Any] = {}
    for key in ("glossary_href", "anchor_prefix", "related_label", "sources_label"):
        if key in settings:
            options[key] = _str_setting(settings[key], key)
    if "teaching_label" in settings:
        options["teaching_label"] = _str_setting(settings["teaching_label"], "teaching_label")
    if "heading_level" in settings:
        level = settings["heading_level"]
        if not isinstance(level, int) or isinstance(level, bool):
            msg = "format.modules.definitions.heading_level must be an integer"
            raise KPressPublishError(msg)
        options["heading_level"] = level
    if "previews" in settings:
        previews = settings["previews"]
        if not isinstance(previews, bool):
            msg = "format.modules.definitions.previews must be a boolean"
            raise KPressPublishError(msg)
        options["previews"] = previews
    if "preview_ids" in settings:
        raw_ids: object = settings["preview_ids"]
        if not isinstance(raw_ids, list) or not all(
            isinstance(item, str) for item in cast("list[object]", raw_ids)
        ):
            msg = "format.modules.definitions.preview_ids must be a list of record ids"
            raise KPressPublishError(msg)
        options["preview_ids"] = frozenset(cast("list[str]", raw_ids))
    try:
        return DefinitionsModule(definitions=definitions, **options)
    except ValueError as exc:
        raise KPressPublishError(str(exc)) from exc


def _str_setting(value: object, key: str) -> str:
    from kpress.errors import KPressPublishError

    if not isinstance(value, str):
        msg = f"format.modules.definitions.{key} must be a string"
        raise KPressPublishError(msg)
    return value


def _escape_md(text: str) -> str:
    """Escape every ASCII punctuation character so record text renders literally."""

    return _ASCII_PUNCTUATION.sub(r"\\\1", text)


def _markdown_link(label: str, href: str) -> str:
    """Emit an escaped label and a destination that can contain parentheses."""

    return f"[{label}](<{escape(href, quote=False)}>)"


def _parse_snippet(md: MarkdownIt, markdown: str, env: MutableMapping[str, Any]) -> list[Token]:
    """Run block rules for generated content in the document's parser environment."""

    state = StateCore(markdown, md, env)
    env[_SNIPPET_ENV_KEY] = True
    try:
        # The outer parse resolves references and collects footnotes once, after both
        # authored and generated blocks have contributed their definitions.
        for name, rule in zip(
            md.core.ruler.get_active_rules(), md.core.ruler.getRules(), strict=True
        ):
            if name == "inline":
                break
            rule(state)
    finally:
        del env[_SNIPPET_ENV_KEY]
    return state.tokens


def _render_inline(md: MarkdownIt, markdown: str, env: MutableMapping[str, Any]) -> str:
    parsed = md.parseInline(markdown, {_SNIPPET_ENV_KEY: True, _PREVIEW_ENV_KEY: env})
    children = parsed[0].children if parsed else None
    renderer = cast("RendererHTML", md.renderer)
    return renderer.renderInline(children or [], md.options, env).strip()


class _IdAttributeCounter(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: Counter[str] = Counter()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name == "id" and value is not None:
                self.ids[value] += 1
                break


def _matching_close(tokens: list[Token], idx: int) -> int:
    block_id = tokens[idx].meta["kblock_id"]
    return next(
        position
        for position in range(idx + 1, len(tokens))
        if tokens[position].type == "kblock_close"
        and tokens[position].meta.get("kblock_id") == block_id
    )


def _definition_attrs(
    token: Token, kind: str, env: MutableMapping[str, Any], line: int | None
) -> dict[str, str] | None:
    argument = "ref" if kind == "term" else "group"
    allowed = {"kind", argument, "id", "class"}
    invalid = [
        name
        for name in token.attrs
        if name not in allowed and (not name.startswith("data-") or name.startswith("data-kpress"))
    ]
    if invalid:
        _diagnose(
            env,
            "invalid_definition_block",
            f"A {kind} block cannot use these attributes: {', '.join(sorted(invalid))}.",
            line,
        )
        return None
    return {
        name: str(value) for name, value in token.attrs.items() if name not in {"kind", argument}
    }


def _wrapper_attrs(token: Token, css_class: str) -> dict[str, str]:
    classes = str(token.attrGet("class") or "").split()
    attrs = {"class": " ".join((css_class, *classes))}
    attrs.update({name: str(value) for name, value in token.attrs.items() if name != "class"})
    return attrs


def _matching_link_close(children: list[Token], idx: int) -> int | None:
    depth = 0
    for position in range(idx, len(children)):
        if children[position].type == "link_open":
            depth += 1
        elif children[position].type == "link_close":
            depth -= 1
            if depth == 0:
                return position
    return None


def _diagnose(env: MutableMapping[str, Any], kind: str, message: str, line: int | None) -> None:
    record_module_diagnostic(
        env,
        Diagnostic(
            type=kind, message=message, location=f"line {line}" if line is not None else None
        ),
    )


def _render_close(tag: str) -> Any:
    def render(_tokens: list[Token], _idx: int, _options: object, _env: object) -> str:
        return f"</{tag}>\n"

    return render


def _render_glossary_open(tokens: list[Token], idx: int, _options: object, _env: object) -> str:
    return f"<div{serialize_kblock_attrs(_wrapper_attrs(tokens[idx], 'kpress-glossary'))}>\n"
