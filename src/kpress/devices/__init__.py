"""Labeled structural blocks with icons: the opt-in, alpha ``devices`` module.

Enable it per render::

    from kpress.devices import DevicesModule
    from kpress.format import RenderOptions, render_page

    page = render_page(document, RenderOptions(modules=(DevicesModule(),)))

See ``docs/modules/design-devices-module.md``. The surface is pinned in
``kpress.devices.contract``.
"""

from __future__ import annotations

from kpress.devices.catalog import DEFAULT_DEVICE_KINDS, DEVICE_ICONS, DEVICE_TONES, DeviceKind
from kpress.devices.module import (
    DeviceBlock,
    DevicesModule,
    device_attribute_line,
    device_blocks,
    device_markdown,
)

__all__ = [
    "DEFAULT_DEVICE_KINDS",
    "DEVICE_ICONS",
    "DEVICE_TONES",
    "DeviceBlock",
    "DeviceKind",
    "DevicesModule",
    "device_attribute_line",
    "device_blocks",
    "device_markdown",
]
