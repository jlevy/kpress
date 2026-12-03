"""The seam between the KPress document renderer and its opt-in modules.

A module is an optional, separately documented feature such as ``kpress.devices`` or
``kpress.definitions``. The core renderer knows nothing about any module's syntax,
markup, or assets. It offers a module four narrow hooks and nothing else:

1. ``configure_markdown`` registers the module's Markdown syntax on the per-render
   parser. A document that never uses that syntax renders exactly as it would without
   the module.
2. While rendering, the module records *usage facts* with :func:`module_usage`. A fact
   is data the renderer produced from parsed syntax. A word in prose, code, a comment,
   or author-written raw HTML never records one.
3. ``finalize_html`` sees the document body after sanitization, so markup the module
   generates from trusted data, such as a preview pool, is added once and is not
   subject to the author's trust policy a second time.
4. ``asset_manifest`` returns the module's page-scoped assets. The renderer asks only
   for a module with usage facts, so a page that does not use a module carries none of
   its HTML, CSS, scripts, preloads, or import-map entries.

The seam is alpha and internal to the KPress package. Modules ship in this package and
move with it; the protocol is not a third-party plugin API.
"""

from __future__ import annotations

import mimetypes
from collections.abc import Iterable, Mapping, MutableMapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol, cast

from kpress.format.model import Diagnostic

if TYPE_CHECKING:
    from markdown_it import MarkdownIt

    from kpress.format.assets import AssetLoading, AssetManifest
    from kpress.format.model import AssetMode, MathMode, TrustMode

# Where a module's usage facts and diagnostics live in the markdown-it ``env`` of one
# render. ``parse_markdown`` copies both out onto the DocumentTree.
_USAGE_ENV_KEY = "kpress_module_usage"
_DIAGNOSTICS_ENV_KEY = "kpress_module_diagnostics"


@dataclass(frozen=True)
class ModuleRenderContext:
    """Per-render facts a module needs to generate safe markup."""

    trust_mode: TrustMode
    math: MathMode
    extra_tags: tuple[str, ...] = ()
    extra_attributes: tuple[str, ...] = ()

    def sanitize(self, html: str) -> str:
        """Sanitize module-generated HTML under the document's trust policy.

        Markup a module builds from author-supplied Markdown, such as a term's short
        definition, gets the same policy as the body it came from.
        """

        if self.trust_mode == "trusted":
            return html
        from kpress.format.sanitize import sanitize_raw_html

        return sanitize_raw_html(
            html,
            self.trust_mode,
            extra_tags=self.extra_tags,
            extra_attributes=self.extra_attributes,
        )[0]


class RenderModule(Protocol):
    """What the renderer asks of an opt-in module. See the module docstring."""

    @property
    def module_id(self) -> str:
        """Stable kebab-case id: the usage key, the config key, and the docs name."""
        ...

    def configure_markdown(self, md: MarkdownIt, context: ModuleRenderContext) -> None:
        """Register the module's syntax and render rules on this render's parser."""
        ...

    def finalize_html(self, html: str, usage: Any, context: ModuleRenderContext) -> str:
        """Return the sanitized body, adding trusted module markup where needed."""
        ...

    def asset_manifest(self, usage: Any, *, mode: AssetMode, prefix: str) -> AssetManifest:
        """Return the page-scoped assets for a document that used the module."""
        ...


@dataclass
class ModuleUsage:
    """Mutable usage record for one module during one render."""

    facts: dict[str, Any] = field(default_factory=dict)
    # Diagnostics found after rendering, in ``finalize_html``, where the render env is
    # gone. ``parse_markdown`` reports them with the document's other diagnostics.
    diagnostics: list[Diagnostic] = field(default_factory=list)

    def add(self, key: str, value: str) -> None:
        """Add ``value`` to the ordered, de-duplicated list under ``key``."""

        values = cast("list[str]", self.facts.setdefault(key, []))
        if value not in values:
            values.append(value)

    def values(self, key: str) -> tuple[str, ...]:
        return tuple(cast("list[str]", self.facts.get(key, ())))


def module_usage(env: MutableMapping[str, Any], module_id: str) -> ModuleUsage:
    """Return (creating on first use) the usage record of ``module_id`` in a render env."""

    usages = cast("dict[str, ModuleUsage]", env.setdefault(_USAGE_ENV_KEY, {}))
    usage = usages.get(module_id)
    if usage is None:
        usage = ModuleUsage()
        usages[module_id] = usage
    return usage


def record_module_diagnostic(env: MutableMapping[str, Any], diagnostic: Diagnostic) -> None:
    """Record a module diagnostic for the current render."""

    cast("list[Diagnostic]", env.setdefault(_DIAGNOSTICS_ENV_KEY, [])).append(diagnostic)


def collected_usage(env: MutableMapping[str, Any]) -> dict[str, ModuleUsage]:
    return dict(cast("dict[str, ModuleUsage]", env.get(_USAGE_ENV_KEY, {})))


def collected_diagnostics(env: MutableMapping[str, Any]) -> list[Diagnostic]:
    return list(cast("list[Diagnostic]", env.get(_DIAGNOSTICS_ENV_KEY, [])))


def validate_modules(modules: Sequence[object]) -> None:
    """Refuse a module list the renderer cannot treat as a set of distinct ids."""

    from kpress.errors import KPressInvalidRequestError

    seen: set[str] = set()
    for module in modules:
        module_id = getattr(module, "module_id", None)
        if not isinstance(module_id, str) or not module_id:
            msg = f"Invalid KPress render module {module!r}: it has no module_id"
            raise KPressInvalidRequestError(msg)
        if module_id in seen:
            msg = f"KPress render module {module_id!r} is configured more than once"
            raise KPressInvalidRequestError(msg)
        seen.add(module_id)


def module_package_manifest(
    files: Iterable[tuple[str, AssetLoading, bool]],
    *,
    mode: AssetMode,
    prefix: str,
    core_modules: Iterable[str] = (),
) -> AssetManifest:
    """Resolve a module's own package files plus any core ES modules they import.

    ``files`` lists ``(path, loading, entry_point)`` under the package static root,
    normally below ``modules/<module_id>/``. ``core_modules`` names the shipped core
    ES modules the module's scripts import, such as ``js/runtime.js``; they join the
    manifest as non-entry dependencies with their own closure, so a hashed build gets
    the import-map entries its imports need.
    """

    from kpress.format.assets import (
        AssetManifest,
        AssetRef,
        content_hash,
        package_asset_output_path,
        package_asset_url,
        read_package_bytes,
        resolve_package_asset_manifest,
    )

    refs: list[AssetRef] = []
    import_map: dict[str, str] = {}
    base = prefix.rstrip("/") + "/"
    for path, loading, entry_point in files:
        data = read_package_bytes(path)
        media_type, _ = mimetypes.guess_type(path)
        output_path = package_asset_output_path(path, mode=mode)
        refs.append(
            AssetRef(
                id=path,
                kind="package",
                path=path,
                media_type=media_type or "application/octet-stream",
                content_hash=content_hash(data),
                output_path=output_path,
                public_url=package_asset_url(output_path, prefix=prefix),
                entry_point=entry_point,
                loading=loading,
                mode=mode,
            )
        )
        if mode == "hashed" and loading == "module":
            import_map[base + path] = base + output_path
    manifest = AssetManifest(assets=refs, import_map=import_map)
    core = set(core_modules)
    if not core:
        return manifest
    dependencies = resolve_package_asset_manifest(
        core, mode=mode, prefix=prefix, include_base=False
    )
    return manifest.merged(
        AssetManifest(
            assets=[replace(asset, entry_point=False) for asset in dependencies.assets],
            import_map=dependencies.import_map,
        )
    )


# The modules KPress ships, by id, as ``package:factory``. Each factory turns a YAML
# ``format.modules.<id>`` mapping into a configured module. Imported lazily, so a site
# that enables no module never imports one.
KNOWN_MODULES: dict[str, str] = {
    "devices": "kpress.devices.module:devices_module_from_config",
    "definitions": "kpress.definitions.render:definitions_module_from_config",
}


def modules_from_config(value: object, *, base_dir: Path | None = None) -> tuple[RenderModule, ...]:
    """Build modules from a ``format.modules`` mapping of module id to settings.

    A setting of ``true``, ``"on"``, or a mapping enables the module (the mapping is
    its configuration); ``false`` or ``"off"`` leaves it out. Unknown ids and invalid
    settings fail loudly, like the rest of ``format``.
    """

    from importlib import import_module

    from kpress.errors import KPressPublishError

    if value is None:
        return ()
    if not isinstance(value, Mapping):
        msg = f"Invalid format.modules value {value!r}; expected a mapping of module ids"
        raise KPressPublishError(msg)
    modules: list[RenderModule] = []
    for raw_id, raw_settings in cast("Mapping[object, object]", value).items():
        module_id = str(raw_id)
        target = KNOWN_MODULES.get(module_id)
        if target is None:
            msg = (
                f"Unknown format.modules entry {module_id!r}; "
                f"expected one of: {', '.join(sorted(KNOWN_MODULES))}"
            )
            raise KPressPublishError(msg)
        if raw_settings is False or raw_settings == "off":
            continue
        if raw_settings is True or raw_settings == "on":
            settings: Mapping[str, object] = {}
        elif isinstance(raw_settings, Mapping):
            settings = {
                str(key): item
                for key, item in cast("Mapping[object, object]", raw_settings).items()
            }
        else:
            msg = (
                f"Invalid format.modules.{module_id} value {raw_settings!r}; "
                "expected true, false, 'on', 'off', or a mapping"
            )
            raise KPressPublishError(msg)
        module_path, _, factory_name = target.partition(":")
        factory = getattr(import_module(module_path), factory_name)
        modules.append(factory(settings, base_dir=base_dir))
    return tuple(modules)
