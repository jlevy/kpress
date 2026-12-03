"""The ``devices`` render module: labeled structural blocks with optional icons.

The shared ``k-block`` grammar is activated when the host enables a render module::

    <k-block kind="tip" title="A *faster* path">

    Cache the parsed catalog for repeated renders.

    </k-block>

A kind selects the catalog entry. A title contains inline Markdown. Paired tags support
nested blocks and inline devices while named attributes carry host metadata.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from markdown_it.token import Token

from kpress.devices.catalog import DeviceElement, DeviceKind, resolve_kinds
from kpress.devices.contract import (
    DEVICE_FOLD_SCRIPT,
    DEVICE_ICONS_STYLESHEET,
    DEVICE_STYLESHEET,
    MODULE_ID,
)
from kpress.format.kblock import configure_kblocks, serialize_kblock_attrs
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
    from markdown_it.rules_core import StateCore

    from kpress.format.assets import AssetLoading, AssetManifest
    from kpress.format.model import AssetMode

_KIND_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
_STACK_ENV_KEY = "kpress_devices_open"
_TITLE_TOKEN_META = "kpress_device_title_token"
_DATA_ATTR_RE = re.compile(r"data-[a-z][a-z0-9-]*")
_ATTR_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_:-]*")
_DEFINITION_KINDS = frozenset({"term", "glossary"})


@dataclass(frozen=True)
class DevicesModule:
    """Enable catalog-backed ``k-block`` devices for a render.

    ``kinds`` adds kinds or replaces built-in kinds by id. ``include_default_kinds=False``
    limits a document to the host's own kinds. ``icons=False`` renders labels without
    icons and never selects the icon stylesheet.
    """

    kinds: tuple[DeviceKind, ...] = ()
    include_default_kinds: bool = True
    icons: bool = True
    _resolved: dict[str, DeviceKind] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "_resolved",
            resolve_kinds(self.kinds, include_defaults=self.include_default_kinds),
        )

    @property
    def module_id(self) -> str:
        return MODULE_ID

    @property
    def resolved_kinds(self) -> dict[str, DeviceKind]:
        """The kinds a document may use: defaults (unless disabled) plus host kinds."""

        return dict(self._resolved)

    def configure_markdown(self, md: MarkdownIt, context: ModuleRenderContext) -> None:
        configure_kblocks(md)
        host_controls = "k-block" in context.extra_tags

        def render(
            _renderer: object,
            tokens: list[Token],
            idx: int,
            _options: object,
            env: MutableMapping[str, Any],
        ) -> str:
            token = tokens[idx]
            stack = cast("list[str]", env.setdefault(_STACK_ENV_KEY, []))
            if token.nesting == 1:
                element, html = self._open_block(md, token, env)
                stack.append(element)
                return html
            element = stack.pop() if stack else "div"
            return f"</div>\n</{element}>\n"

        md.core.ruler.after(
            "kpress_kblock_blocks",
            "kpress_device_blocks",
            lambda state: self._block_devices(state, host_controls=host_controls),
        )
        md.core.ruler.after(
            "kpress_kblock_inline",
            "kpress_inline_devices",
            lambda state: self._inline_devices(state, host_controls=host_controls),
        )
        md.core.ruler.before("inline", "kpress_device_titles", _add_title_tokens)
        md.core.ruler.push("kpress_device_title_cleanup", _remove_title_tokens)
        md.add_render_rule("kpress_device_open", render)
        md.add_render_rule("kpress_device_close", render)
        md.add_render_rule("kpress_device_inline_open", _render_inline_tag)
        md.add_render_rule("kpress_device_inline_close", _render_inline_tag)

    def _block_devices(self, state: StateCore, *, host_controls: bool) -> None:
        owned: set[object] = set()
        for token in state.tokens:
            key = token.meta.get("kblock_id")
            kind = str(token.attrGet("kind") or "")
            if token.type == "kblock_open" and host_controls and kind not in self._resolved:
                continue
            if token.type == "kblock_open" and token.attrGet("kind") not in _DEFINITION_KINDS:
                token.type = "kpress_device_open"
                owned.add(key)
            elif token.type == "kblock_close" and key in owned:
                token.type = "kpress_device_close"

    def _inline_devices(self, state: StateCore, *, host_controls: bool) -> None:
        """Render paired inline ``k-block`` tags through the catalog."""

        for block in state.tokens:
            if block.type != "inline" or not block.children:
                continue
            children = block.children
            owned: set[object] = set()
            index = 0
            while index < len(children):
                token = children[index]
                key = token.meta.get("kblock_id")
                kind = str(token.attrGet("kind") or "")
                if (
                    token.type == "kblock_inline_open"
                    and token.attrGet("kind") not in _DEFINITION_KINDS
                    and (not host_controls or kind in self._resolved)
                ):
                    token.type = "kpress_device_inline_open"
                    token.tag = "span"
                    owned.add(key)
                    added = self._open_inline(token, state.env, block)
                    if added is not None:
                        children.insert(index + 1, added)
                        index += 1
                elif token.type == "kblock_inline_close" and key in owned:
                    token.type = "kpress_device_inline_close"
                    token.tag = "span"
                index += 1

    def _open_inline(
        self, token: Token, env: MutableMapping[str, Any], block: Token
    ) -> Token | None:
        kind_id = str(token.attrGet("kind") or "")
        author_id, author_classes, author_data = _author_attrs(token)
        attrs: dict[str, str | int | float] = dict(author_data)
        if author_id:
            attrs["id"] = author_id
        if author_classes:
            attrs["class"] = " ".join(author_classes)
        line = block.map[0] + 1 if block.map else None
        if token.attrGet("title") is not None or token.attrGet("fold") is not None:
            record_module_diagnostic(
                env,
                Diagnostic(
                    type="invalid_device_attributes",
                    message="Inline devices carry their title in their body and cannot fold.",
                    location=f"line {line}" if line is not None else None,
                ),
            )
        kind = self._resolved.get(kind_id)
        if kind is None:
            record_module_diagnostic(
                env,
                Diagnostic(
                    type="unknown_device_kind",
                    message=f"Unknown inline device kind {kind_id!r}; the text renders plainly.",
                    location=f"line {line}" if line is not None else None,
                ),
            )
            token.attrs = attrs
            return None
        usage = module_usage(env, MODULE_ID)
        usage.add("kinds", kind.id)
        new_attrs: dict[str, str | int | float] = {
            "class": " ".join(("kpress-device-inline", *author_classes)),
            "data-kpress-device": kind.id,
            "data-kpress-device-tone": kind.tone,
        }
        if self.icons and kind.icon is not None:
            new_attrs["data-kpress-device-icon"] = kind.icon
            usage.add("icons", kind.icon)
        if author_id:
            new_attrs["id"] = author_id
        new_attrs.update(author_data)
        token.attrs = new_attrs
        label = Token("html_inline", "", 0)
        label.content = f'<span class="kpress-device-inline-kind">{escape(kind.label)}: </span>'
        return label

    def _open_block(
        self, md: MarkdownIt, token: Token, env: MutableMapping[str, Any]
    ) -> tuple[str, str]:
        kind_id = str(token.attrGet("kind") or "")
        fold = token.attrGet("fold")
        if fold not in {None, "open", "closed"}:
            record_module_diagnostic(
                env,
                Diagnostic(
                    type="invalid_device_attributes",
                    message=f"Invalid device fold {fold!r}; use 'open' or 'closed'.",
                    location=f"line {token.map[0] + 1}" if token.map else None,
                ),
            )
            fold = None
        line = token.map[0] + 1 if token.map else None
        location = f"line {line}" if line is not None else None
        usage = module_usage(env, MODULE_ID)

        kind = self._resolved.get(kind_id)
        if kind is None:
            if not _KIND_RE.fullmatch(kind_id):
                record_module_diagnostic(
                    env,
                    Diagnostic(
                        type="invalid_device",
                        message=(
                            "A device block needs a lowercase kind attribute, "
                            f'such as <k-block kind="note">; got {kind_id!r}.'
                        ),
                        location=location,
                    ),
                )
                kind_id = ""
            else:
                record_module_diagnostic(
                    env,
                    Diagnostic(
                        type="unknown_device_kind",
                        message=(
                            f"Unknown device kind {kind_id!r}; it renders as a plain "
                            "labeled block. Add it to DevicesModule(kinds=...) or use "
                            "a built-in kind."
                        ),
                        location=location,
                    ),
                )
            label = kind_id.replace("-", " ").capitalize() or "Note"
            kind = DeviceKind(id=kind_id or "device", label=label)

        usage.add("kinds", kind.id)
        author_id, author_classes, author_data = _author_attrs(token)
        attrs: list[tuple[str, str]] = [("class", " ".join(("kpress-device", *author_classes)))]
        if author_id:
            attrs.append(("id", author_id))
        if kind_id:
            attrs.append(("data-kpress-device", kind_id))
        attrs.append(("data-kpress-device-tone", kind.tone))
        if self.icons and kind.icon is not None and kind_id in self._resolved:
            attrs.append(("data-kpress-device-icon", kind.icon))
            usage.add("icons", kind.icon)
        if fold is not None:
            attrs.append(("data-kpress-device-fold", fold))
            usage.add("folds", fold)
        attrs.extend(author_data)
        # The kind's label always shows, so the passage's role survives print, PDF, and
        # assistive technology (the icon is decorative). A title follows it.
        label_html = f'<span class="kpress-device-kind">{escape(kind.label)}</span>'
        title = cast("Token | None", token.meta.get(_TITLE_TOKEN_META))
        if title is not None:
            label_html += (
                '<span class="kpress-device-separator">: </span>'
                f'<span class="kpress-device-title">{_render_title(md, title, env)}</span>'
            )
        open_tag = serialize_kblock_attrs(dict(attrs))
        html = (
            f"<{kind.element}{open_tag}>\n"
            f'<p class="kpress-device-label">{label_html}</p>\n'
            '<div class="kpress-device-body">\n'
        )
        return kind.element, html

    def finalize_html(self, html: str, usage: Any, context: ModuleRenderContext) -> str:
        del usage, context
        return html

    def asset_manifest(self, usage: Any, *, mode: AssetMode, prefix: str) -> AssetManifest:
        files: list[tuple[str, AssetLoading, bool]] = [(DEVICE_STYLESHEET, "stylesheet", True)]
        if self.icons and cast("ModuleUsage", usage).values("icons"):
            files.append((DEVICE_ICONS_STYLESHEET, "stylesheet", True))
        core: tuple[str, ...] = ()
        if cast("ModuleUsage", usage).values("folds"):
            files.append((DEVICE_FOLD_SCRIPT, "module", True))
            core = ("js/runtime.js",)
        return module_package_manifest(files, mode=mode, prefix=prefix, core_modules=core)


def _render_inline_tag(
    _renderer: object, tokens: list[Token], index: int, _options: object, _env: object
) -> str:
    token = tokens[index]
    if token.nesting == -1:
        return "</span>"
    attributes = {name: str(value) for name, value in token.attrs.items()}
    return f"<span{serialize_kblock_attrs(attributes)}>"


def _add_title_tokens(state: StateCore) -> None:
    """Put each title in reading order for inline rules and footnote numbering."""

    tokens: list[Token] = []
    for token in state.tokens:
        tokens.append(token)
        if token.type != "kpress_device_open" or _TITLE_TOKEN_META in token.meta:
            continue
        if title := str(token.attrGet("title") or "").strip():
            inline = Token("inline", "", 0, map=token.map, content=title)
            inline.meta[_TITLE_TOKEN_META] = True
            token.meta[_TITLE_TOKEN_META] = inline
            tokens.append(inline)
    state.tokens = tokens


def _remove_title_tokens(state: StateCore) -> None:
    # The opener renders the already-parsed title in its label.
    state.tokens = [
        token for token in state.tokens if token.meta.get(_TITLE_TOKEN_META) is not True
    ]


def _render_title(md: MarkdownIt, title: Token, env: MutableMapping[str, Any]) -> str:
    renderer = cast("RendererHTML", md.renderer)
    return renderer.renderInline(title.children or [], md.options, env).strip()


def _author_attrs(
    token: Token,
) -> tuple[str | None, tuple[str, ...], tuple[tuple[str, str], ...]]:
    """The author attributes carried by a ``k-block`` opener.

    Host ``data-*`` attributes ride through to the device element so a host adapter can
    carry its own state (a fold, a source spelling) for its own enhancement. The
    module's ``data-kpress-*`` names are reserved and never taken from the author.
    """

    attrs = token.attrs or {}
    element_id = attrs.get("id")
    classes = tuple(
        name for name in str(attrs.get("class") or "").split() if name != "kpress-device"
    )
    data = tuple(
        (str(name), str(value).replace("\r\n", "\n").replace("\r", "\n"))
        for name, value in sorted(attrs.items())
        if _DATA_ATTR_RE.fullmatch(str(name)) and not str(name).startswith("data-kpress")
    )
    return (str(element_id) if element_id else None), classes, data


def device_markdown(
    kind: str,
    body: str,
    *,
    title: str | None = None,
    fold: str | None = None,
    anchor: str | None = None,
    classes: tuple[str, ...] = (),
    attrs: Mapping[str, str] | None = None,
) -> str:
    """Return a paired ``k-block`` for a host dialect adapter.

    The body remains Markdown. Titles use inline Markdown and may include escaped
    punctuation. Host metadata is serialized as HTML attributes, so quotes, braces,
    backslashes and line breaks round-trip without a separate attribute grammar.
    """

    if not _KIND_RE.fullmatch(kind) or kind in _DEFINITION_KINDS:
        msg = f"Invalid device kind {kind!r}; expected a non-reserved lowercase kebab-case id"
        raise ValueError(msg)
    if title is not None and ("\n" in title or "\r" in title):
        msg = "A device title must be a single line"
        raise ValueError(msg)
    if fold not in {None, "open", "closed"}:
        msg = f"Invalid device fold {fold!r}; expected 'open', 'closed' or None"
        raise ValueError(msg)
    attributes = {"kind": kind}
    if title and title.strip():
        attributes["title"] = title.strip()
    if fold is not None:
        attributes["fold"] = fold
    if anchor:
        if not _ATTR_TOKEN_RE.fullmatch(anchor):
            msg = f"Invalid device anchor {anchor!r}; use letters, digits, '-', '_' or ':'"
            raise ValueError(msg)
        attributes["id"] = anchor
    for name in classes:
        if not _ATTR_TOKEN_RE.fullmatch(name):
            msg = f"Invalid device class {name!r}"
            raise ValueError(msg)
    if classes:
        attributes["class"] = " ".join(classes)
    for name, value in (attrs or {}).items():
        if not _DATA_ATTR_RE.fullmatch(name) or name.startswith("data-kpress"):
            msg = f"Invalid host attribute {name!r}; expected data-* outside data-kpress-*"
            raise ValueError(msg)
        attributes[name] = value
    opening = f"<k-block{serialize_kblock_attrs(attributes)}>"
    return f"{opening}\n\n{body.rstrip()}\n\n</k-block>\n"


def devices_module_from_config(
    settings: Mapping[str, object], *, base_dir: Path | None = None
) -> DevicesModule:
    """Build a DevicesModule from ``format.modules.devices`` in kpress.yml.

    Keys: ``icons`` (bool), ``include_default_kinds`` (bool), and ``kinds``, a mapping
    of kind id to ``{label, icon, tone, element}``.
    """

    del base_dir
    from kpress.errors import KPressPublishError

    unknown = set(settings) - {"icons", "include_default_kinds", "kinds"}
    if unknown:
        msg = f"Unknown format.modules.devices keys: {', '.join(sorted(unknown))}"
        raise KPressPublishError(msg)
    icons = settings.get("icons", True)
    include_defaults = settings.get("include_default_kinds", True)
    if not isinstance(icons, bool) or not isinstance(include_defaults, bool):
        msg = "format.modules.devices icons and include_default_kinds must be booleans"
        raise KPressPublishError(msg)
    raw_kinds: object = settings.get("kinds") or {}
    if not isinstance(raw_kinds, Mapping):
        msg = "format.modules.devices.kinds must map kind ids to settings"
        raise KPressPublishError(msg)
    kinds: list[DeviceKind] = []
    for raw_id, raw_kind in cast("Mapping[object, object]", raw_kinds).items():
        if not isinstance(raw_kind, Mapping):
            msg = f"format.modules.devices.kinds.{raw_id} must be a mapping"
            raise KPressPublishError(msg)
        spec = {str(key): value for key, value in cast("Mapping[object, object]", raw_kind).items()}
        extra = set(spec) - {"label", "icon", "tone", "element"}
        if extra:
            msg = f"Unknown keys for device kind {raw_id!r}: {', '.join(sorted(extra))}"
            raise KPressPublishError(msg)
        try:
            kinds.append(
                DeviceKind(
                    id=str(raw_id),
                    label=str(spec.get("label", "")),
                    icon=None if spec.get("icon") is None else str(spec["icon"]),
                    tone=str(spec.get("tone", "neutral")),
                    element=cast("DeviceElement", str(spec.get("element", "div"))),
                )
            )
        except ValueError as exc:
            raise KPressPublishError(str(exc)) from exc
    return DevicesModule(kinds=tuple(kinds), include_default_kinds=include_defaults, icons=icons)


@dataclass(frozen=True)
class DeviceBlock:
    """Where one device ``k-block`` sits in a Markdown source.

    Lines are zero-based; ``end_line`` is exclusive and includes the closing tag.
    ``depth`` is 0 for a top-level device and grows with nesting.
    """

    kind: str
    title: str
    start_line: int
    end_line: int
    depth: int


def device_blocks(markdown: str) -> list[DeviceBlock]:
    """List the device blocks KPress would render in ``markdown``, in source order.

    The parse uses KPress's own Markdown configuration, so tags inside code blocks,
    tabs, and other containers are classified exactly as rendering classifies them. A
    host adapter uses this to leave existing devices alone when it rewrites a dialect.
    """

    from kpress.format.markdown import (
        _markdown_it,  # pyright: ignore[reportPrivateUsage]
    )

    md = _markdown_it(trust_mode="trusted", diagrams="off", math="auto")
    configure_kblocks(md)
    blocks: list[DeviceBlock] = []
    owned: set[object] = set()
    depth = 0
    for token in md.parse(markdown, {}):
        if token.type == "kblock_open" and token.attrGet("kind") not in _DEFINITION_KINDS:
            owned.add(token.meta.get("kblock_id"))
            start, end = (token.map[0], token.map[1]) if token.map else (0, 0)
            blocks.append(
                DeviceBlock(
                    kind=str(token.attrGet("kind") or ""),
                    title=str(token.attrGet("title") or ""),
                    start_line=start,
                    end_line=end,
                    depth=depth,
                )
            )
            depth += 1
        elif token.type == "kblock_close" and token.meta.get("kblock_id") in owned:
            depth -= 1
    return blocks
