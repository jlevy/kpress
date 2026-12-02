"""The device kinds, icons, and tones KPress ships.

A *kind* is what a device means to a reader: a note, a warning, a worked example. Each
kind has a visible label, an icon from a fixed vetted set, a tone from a fixed palette,
and a choice of HTML element. Hosts add or replace kinds as data; they never supply
CSS, SVG, or markup, so every kind renders through the same stylesheet.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal, cast

from kpress.errors import KPressInvalidRequestError

DeviceElement = Literal["aside", "div"]

#: Lucide icons vendored under ``format/static/modules/devices/icons/`` (ISC, see
#: NOTICE.md). ``devtools/build_device_icons.py`` turns each into a CSS mask in
#: ``device-icons.css``; a kind names one of these keys or ``None`` for no icon.
DEVICE_ICONS: tuple[str, ...] = (
    "badge-alert",
    "badge-question-mark",
    "book-open",
    "bug",
    "circle-check",
    "circle-question-mark",
    "circle-x",
    "clipboard-list",
    "construction",
    "flask-conical",
    "info",
    "key-round",
    "lightbulb",
    "link",
    "list-checks",
    "message-circle",
    "microscope",
    "newspaper",
    "notebook-pen",
    "octagon-alert",
    "pencil-ruler",
    "quote",
    "shield-alert",
    "sigma",
    "skull",
    "tornado",
    "triangle-alert",
    "variable",
)

#: The tone palette. Each tone is one hue at a shared lightness and chroma, so every
#: device reads as one family in light, dark, and print. ``neutral`` uses the document
#: border and muted text colors.
DEVICE_TONES: tuple[str, ...] = (
    "neutral",
    "red",
    "orange",
    "amber",
    "green",
    "teal",
    "cyan",
    "blue",
    "indigo",
    "purple",
    "magenta",
    "rose",
)

_KIND_ID_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class DeviceKind:
    """One device kind: its id, visible label, icon, tone, and element.

    ``element="aside"`` marks supplementary content (HTML ``aside``); ``"div"`` keeps
    the block in the main flow, for content such as a warning that the surrounding
    text depends on.
    """

    id: str
    label: str
    icon: str | None = None
    tone: str = "neutral"
    element: DeviceElement = "div"

    def __post_init__(self) -> None:
        if not _KIND_ID_RE.fullmatch(self.id):
            msg = f"Invalid device kind id {self.id!r}; expected lowercase kebab-case"
            raise KPressInvalidRequestError(msg)
        if self.id in {"term", "glossary"}:
            msg = f"Device kind {self.id!r} is reserved for the definitions module"
            raise KPressInvalidRequestError(msg)
        if not self.label.strip():
            msg = f"Device kind {self.id!r} needs a visible label"
            raise KPressInvalidRequestError(msg)
        if self.icon is not None and self.icon not in DEVICE_ICONS:
            msg = (
                f"Unknown icon {self.icon!r} for device kind {self.id!r}; "
                f"expected one of: {', '.join(DEVICE_ICONS)}"
            )
            raise KPressInvalidRequestError(msg)
        if self.tone not in DEVICE_TONES:
            msg = (
                f"Unknown tone {self.tone!r} for device kind {self.id!r}; "
                f"expected one of: {', '.join(DEVICE_TONES)}"
            )
            raise KPressInvalidRequestError(msg)
        if self.element not in ("aside", "div"):
            msg = f"Invalid element {self.element!r} for device kind {self.id!r}"
            raise KPressInvalidRequestError(msg)


def _kind(
    kind_id: str, label: str, icon: str, tone: str, element: DeviceElement = "div"
) -> DeviceKind:
    return DeviceKind(id=kind_id, label=label, icon=icon, tone=tone, element=element)


#: The general catalog. The first five match GitHub's alert names; the rest cover the
#: callouts common to technical and explanatory writing, ending with the explainer
#: devices (pitfall, worked example, definition, notation, key point). Supplementary kinds render as
#: ``aside``; kinds a reader must not skip stay in the main flow.
DEFAULT_DEVICE_KINDS: tuple[DeviceKind, ...] = (
    _kind("note", "Note", "notebook-pen", "blue", "aside"),
    _kind("tip", "Tip", "lightbulb", "green", "aside"),
    _kind("important", "Important", "badge-alert", "purple"),
    _kind("warning", "Warning", "triangle-alert", "amber"),
    _kind("caution", "Caution", "octagon-alert", "orange"),
    _kind("danger", "Danger", "skull", "red"),
    _kind("info", "Info", "info", "blue", "aside"),
    _kind("abstract", "Abstract", "clipboard-list", "cyan"),
    _kind("todo", "To do", "list-checks", "cyan"),
    _kind("success", "Success", "circle-check", "green"),
    _kind("question", "Question", "circle-question-mark", "teal", "aside"),
    _kind("failure", "Failure", "circle-x", "red"),
    _kind("bug", "Bug", "bug", "magenta"),
    _kind("example", "Example", "flask-conical", "purple"),
    _kind("quote", "Quote", "quote", "indigo", "aside"),
    _kind("confusion", "Common confusion", "badge-question-mark", "magenta"),
    _kind("controversy", "Controversy", "tornado", "orange", "aside"),
    _kind("technical", "Technical", "sigma", "indigo", "aside"),
    _kind("scientific", "Scientific", "microscope", "teal", "aside"),
    _kind("new", "New", "newspaper", "teal", "aside"),
    _kind("story", "Story", "message-circle", "rose", "aside"),
    _kind("resources", "Resources", "link", "magenta", "aside"),
    _kind("incomplete", "Under construction", "construction", "amber"),
    # Explainer devices: the passages a technical explanation is built from.
    _kind("pitfall", "Pitfall", "shield-alert", "rose"),
    _kind("worked-example", "Worked example", "pencil-ruler", "purple"),
    _kind("definition", "Definition", "book-open", "teal"),
    _kind("notation", "Notation", "variable", "indigo", "aside"),
    _kind("key-point", "Key point", "key-round", "blue"),
)


def resolve_kinds(
    kinds: Iterable[DeviceKind] | Mapping[str, DeviceKind] | None = None,
    *,
    include_defaults: bool = True,
) -> dict[str, DeviceKind]:
    """Merge host kinds over the default catalog; a host kind replaces one of the same id."""

    resolved = {kind.id: kind for kind in DEFAULT_DEVICE_KINDS} if include_defaults else {}
    if kinds is None:
        return resolved
    values: Iterable[object] = (
        cast("Mapping[str, object]", kinds).values() if isinstance(kinds, Mapping) else kinds
    )
    for kind in values:
        if not isinstance(kind, DeviceKind):
            msg = f"Expected a DeviceKind, got {kind!r}"
            raise KPressInvalidRequestError(msg)
        resolved[kind.id] = kind
    return resolved
