"""The ``devices`` render module: labeled structural blocks with optional icons.

Syntax, registered only when a host enables the module::

    ::: device tip A *faster* path
    Cache the parsed catalog for repeated renders.
    :::

The info string is ``device``, a kind id, and an optional title in inline Markdown. A
``{#anchor}`` line before the fence gives the block a stable id. Nest devices by making
the outer fence longer (``::::``) than the inner one.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from markdown_it.token import Token
from mdit_py_plugins.container import container_plugin

from kpress.devices.catalog import DeviceElement, DeviceKind, resolve_kinds
from kpress.devices.contract import (
    DEVICE_FOLD_SCRIPT,
    DEVICE_ICONS_STYLESHEET,
    DEVICE_STYLESHEET,
    MODULE_ID,
)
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
_DATA_ATTR_RE = re.compile(r"data-[a-z][a-z0-9-]*")
_ATTR_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_:-]*")
# A paragraph that is only `{...}`: an attribute line the attrs plugin could not parse.
_LITERAL_ATTR_LINE_RE = re.compile(r"\{[^\n]*\}")
_FENCE_RE = re.compile(r"^[ \t]{0,3}(:{3,})", re.MULTILINE)


@dataclass(frozen=True)
class DevicesModule:
    """Enable ``::: device`` blocks for a render (``RenderOptions(modules=(...,))``).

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
        del context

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
                _check_attribute_line(tokens, idx, env)
                element, html = self._open_block(md, token, env)
                stack.append(element)
                return html
            element = stack.pop() if stack else "div"
            return f"</div>\n</{element}>\n"

        md.use(container_plugin, name="device", render=render)
        md.core.ruler.after("inline", "kpress_inline_devices", self._inline_devices)

    def _inline_devices(self, state: StateCore) -> None:
        """Turn `[text]{device=kind}` spans into inline devices.

        The span keeps its inline Markdown. A visually hidden kind label leads it, so the
        role is announced and copied even though the inline icon is decorative.
        """

        for block in state.tokens:
            if block.type != "inline" or not block.children:
                continue
            children = block.children
            index = 0
            while index < len(children):
                token = children[index]
                if token.type == "span_open" and token.attrGet("device") is not None:
                    added = self._open_inline(token, state.env, block)
                    if added is not None:
                        children.insert(index + 1, added)
                        index += 1
                index += 1

    def _open_inline(
        self, token: Token, env: MutableMapping[str, Any], block: Token
    ) -> Token | None:
        kind_id = str(token.attrGet("device") or "")
        attrs = {
            name: value
            for name, value in token.attrs.items()
            if name != "device" and not name.lower().startswith("data-kpress")
        }
        kind = self._resolved.get(kind_id)
        line = block.map[0] + 1 if block.map else None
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
        classes = [name for name in str(attrs.pop("class", "")).split() if name]
        new_attrs: dict[str, str | int | float] = {
            "class": " ".join(("kpress-device-inline", *classes)),
            "data-kpress-device": kind.id,
            "data-kpress-device-tone": kind.tone,
        }
        if self.icons and kind.icon is not None:
            new_attrs["data-kpress-device-icon"] = kind.icon
            usage.add("icons", kind.icon)
        new_attrs.update(attrs)
        token.attrs = new_attrs
        label = Token("html_inline", "", 0)
        label.content = f'<span class="kpress-device-inline-kind">{escape(kind.label)}: </span>'
        return label

    def _open_block(
        self, md: MarkdownIt, token: Token, env: MutableMapping[str, Any]
    ) -> tuple[str, str]:
        parts = token.info.strip().split(None, 2)
        kind_id = parts[1] if len(parts) > 1 else ""
        title = parts[2].strip() if len(parts) > 2 else ""
        fold = None
        if kind_id.endswith(("+", "-")):
            fold = "open" if kind_id.endswith("+") else "closed"
            kind_id = kind_id[:-1]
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
                            "A device block needs a kind id after `device`, "
                            f"such as `::: device note`; got {token.info.strip()!r}."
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
        if title:
            label_html += (
                '<span class="kpress-device-separator">: </span>'
                f'<span class="kpress-device-title">{_render_title(md, title, env)}</span>'
            )
        open_tag = "".join(f' {name}="{escape(value, quote=True)}"' for name, value in attrs)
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


def _check_attribute_line(tokens: list[Token], idx: int, env: MutableMapping[str, Any]) -> None:
    """Report a `{...}` line before a device fence that stayed text instead of attributes.

    The line may sit directly above the fence or one blank line above it, the form that
    survives paragraph-rewrapping formatters.
    """

    if idx < 3:
        return
    opener, inline, closer = tokens[idx - 3 : idx]
    fence_map = tokens[idx].map
    if (
        opener.type == "paragraph_open"
        and inline.type == "inline"
        and closer.type == "paragraph_close"
        and _LITERAL_ATTR_LINE_RE.fullmatch(inline.content.strip())
        and opener.map is not None
        and fence_map is not None
        and 0 <= fence_map[0] - opener.map[1] <= 1
    ):
        record_module_diagnostic(
            env,
            Diagnostic(
                type="invalid_device_attributes",
                message=(
                    "The attribute line before this device could not be parsed and renders "
                    "as text; values cannot contain quotes, braces, or backslashes."
                ),
                location=f"line {opener.map[0] + 1}",
            ),
        )


def _render_title(md: MarkdownIt, title: str, env: MutableMapping[str, Any]) -> str:
    """Render a one-line title as inline Markdown.

    The title is parsed apart from the document's env, so core rules that finish a whole
    document (the footnote list) do not run inside a label, then rendered with the
    document's env, so inline math still marks the page as needing math assets.
    """

    parsed = md.parseInline(title, {})
    children = parsed[0].children if parsed else None
    renderer = cast("RendererHTML", md.renderer)
    return renderer.renderInline(children or [], md.options, env).strip()


def _author_attrs(
    token: Token,
) -> tuple[str | None, tuple[str, ...], tuple[tuple[str, str], ...]]:
    """The ``{#id .class data-x=y}`` attributes an author put before the fence.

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
        (str(name), str(value))
        for name, value in sorted(attrs.items())
        if _DATA_ATTR_RE.fullmatch(str(name)) and not str(name).startswith("data-kpress")
    )
    return (str(element_id) if element_id else None), classes, data


def device_markdown(
    kind: str,
    body: str,
    *,
    title: str | None = None,
    anchor: str | None = None,
    classes: tuple[str, ...] = (),
    attrs: Mapping[str, str] | None = None,
) -> str:
    """Return ``::: device`` Markdown for a host adapter that translates another dialect.

    The fence is one colon longer than any container fence inside ``body``, so nested
    devices, tabs, and other containers keep their structure. ``title`` is inline
    Markdown on the opening line and must be a single line. ``anchor``, ``classes``, and
    host ``data-*`` ``attrs`` go on the attribute line before the fence; a value the
    attribute syntax cannot carry (a quote, brace, backslash, or line break) raises
    ``ValueError`` rather than producing a line that would render as text.
    """

    if not _KIND_RE.fullmatch(kind):
        msg = f"Invalid device kind {kind!r}; expected lowercase kebab-case"
        raise ValueError(msg)
    if title is not None and ("\n" in title or "\r" in title):
        msg = "A device title must be a single line"
        raise ValueError(msg)
    inner = max((len(match.group(1)) for match in _FENCE_RE.finditer(body)), default=2)
    fence = ":" * max(3, inner + 1)
    head = f"{fence} device {kind}" + (f" {title.strip()}" if title and title.strip() else "")
    attribute_line = device_attribute_line(anchor=anchor, classes=classes, attrs=attrs)
    return f"{attribute_line}{head}\n{body.rstrip()}\n{fence}\n"


def device_attribute_line(
    *,
    anchor: str | None = None,
    classes: tuple[str, ...] = (),
    attrs: Mapping[str, str] | None = None,
) -> str:
    """The ``{#anchor .class data-x="y"}`` line for a device, or ``""`` when empty."""

    parts: list[str] = []
    if anchor:
        if not _ATTR_TOKEN_RE.fullmatch(anchor):
            msg = f"Invalid device anchor {anchor!r}; use letters, digits, '-', '_' or ':'"
            raise ValueError(msg)
        parts.append(f"#{anchor}")
    for name in classes:
        if not _ATTR_TOKEN_RE.fullmatch(name):
            msg = f"Invalid device class {name!r}"
            raise ValueError(msg)
        parts.append(f".{name}")
    for name, value in (attrs or {}).items():
        if not _DATA_ATTR_RE.fullmatch(name) or name.startswith("data-kpress"):
            msg = f"Invalid host attribute {name!r}; expected data-* outside data-kpress-*"
            raise ValueError(msg)
        if any(char in value for char in '"{}\\\n\r'):
            msg = (
                f"The value of {name} cannot be carried on a Markdown attribute line: "
                f"{value!r} contains a quote, brace, backslash, or line break"
            )
            raise ValueError(msg)
        parts.append(f'{name}="{value}"')
    return "{" + " ".join(parts) + "}\n" if parts else ""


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
    """Where one ``::: device`` block sits in a Markdown source.

    Lines are zero-based; ``end_line`` is exclusive and includes the closing fence.
    ``depth`` is 0 for a top-level device and grows with nesting.
    """

    kind: str
    title: str
    start_line: int
    end_line: int
    depth: int


def device_blocks(markdown: str) -> list[DeviceBlock]:
    """List the device blocks KPress would render in ``markdown``, in source order.

    The parse uses KPress's own Markdown configuration, so fences inside code blocks,
    tabs, and other containers are classified exactly as rendering classifies them. A
    host adapter uses this to leave existing devices alone when it rewrites a dialect.
    """

    from kpress.format.markdown import (
        _markdown_it,  # pyright: ignore[reportPrivateUsage]
    )

    md = _markdown_it(trust_mode="trusted", diagrams="off", math="auto")
    DevicesModule().configure_markdown(md, ModuleRenderContext(trust_mode="trusted", math="auto"))
    blocks: list[DeviceBlock] = []
    depth = 0
    for token in md.parse(markdown, {}):
        if token.type == "container_device_open":
            parts = token.info.strip().split(None, 2)
            # The container map ends at the closing fence's line; include that fence.
            start, end = (token.map[0], token.map[1] + 1) if token.map else (0, 0)
            blocks.append(
                DeviceBlock(
                    kind=parts[1] if len(parts) > 1 else "",
                    title=parts[2].strip() if len(parts) > 2 else "",
                    start_line=start,
                    end_line=end,
                    depth=depth,
                )
            )
            depth += 1
        elif token.type == "container_device_close":
            depth -= 1
    return blocks
