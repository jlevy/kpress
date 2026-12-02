"""The alpha public surface of the ``devices`` module.

``kpress.devices`` is an opt-in module. Its surface is pinned here, apart from the
stable ``kpress.contract``, and enforced by ``tests/modules/test_devices_contract.py``.
An alpha surface can change in a minor release; the release notes say how.
"""

from __future__ import annotations

MODULE_ID = "devices"
STABILITY = "alpha"

PUBLIC_API = (
    "DEFAULT_DEVICE_KINDS",
    "DEVICE_ICONS",
    "DEVICE_TONES",
    "DeviceBlock",
    "DeviceKind",
    "DevicesModule",
    "device_attribute_line",
    "device_blocks",
    "device_markdown",
)

DEVICE_STYLESHEET = "modules/devices/devices.css"
DEVICE_ICONS_STYLESHEET = "modules/devices/device-icons.css"
DEVICE_FOLD_SCRIPT = "modules/devices/fold.js"
PUBLIC_ASSETS = (DEVICE_STYLESHEET, DEVICE_ICONS_STYLESHEET, DEVICE_FOLD_SCRIPT)

# The browser behavior id fold.js registers with the KPress runtime.
FOLD_BEHAVIOR_ID = "device-fold"

PUBLIC_CSS_CLASSES = (
    "kpress-device",
    "kpress-device-body",
    "kpress-device-chevron",
    "kpress-device-inline",
    "kpress-device-inline-kind",
    "kpress-device-kind",
    "kpress-device-label",
    "kpress-device-separator",
    "kpress-device-title",
    "kpress-device-toggle",
)

PUBLIC_CSS_VARIABLES = (
    "--kpress-device-accent",
    "--kpress-device-chroma",
    "--kpress-device-hue",
    "--kpress-device-icon",
    "--kpress-device-icon-size",
    "--kpress-device-lightness",
)

PUBLIC_DATA_ATTRIBUTES = (
    "data-kpress-device",
    "data-kpress-device-fold",
    "data-kpress-device-icon",
    "data-kpress-device-tone",
)

PUBLIC_DIAGNOSTIC_TYPES = ("invalid_device", "invalid_device_attributes", "unknown_device_kind")

__all__ = [
    "DEVICE_FOLD_SCRIPT",
    "DEVICE_ICONS_STYLESHEET",
    "DEVICE_STYLESHEET",
    "FOLD_BEHAVIOR_ID",
    "MODULE_ID",
    "PUBLIC_API",
    "PUBLIC_ASSETS",
    "PUBLIC_CSS_CLASSES",
    "PUBLIC_CSS_VARIABLES",
    "PUBLIC_DATA_ATTRIBUTES",
    "PUBLIC_DIAGNOSTIC_TYPES",
    "STABILITY",
]
