---
name: using-kpress
description: Integrate KPress into a host site or publishing pipeline using its typed Python API, rendering hooks, theme tokens, and opt-in modules. Use when embedding Markdown pages or fragments, adding structural devices or a glossary, configuring theme or chrome, or pinning a KPress release or source commit.
---
# Using KPress

Use KPress as a neutral Markdown-to-HTML library and static publisher.
Keep site semantics, content preprocessing, navigation, and deployment in the host.

## Pin the Dependency

Install the exact reviewed release from PyPI for reproducible publication.
Pin an exact source commit when evaluating an unreleased feature.
Verify the pin in the host’s build and use the documentation for that revision.

## Configure the Typed API

Build sites with `KPressConfig`, `FormatConfig`, `PublishConfig`, and `build_site` from
`kpress.publish`. Use YAML only when the application is deliberately exposing a
file-based configuration surface.

Keep host concepts outside kpress configuration.
Use the documented extension seams for ordered build-pipeline stages, tree transforms,
page transforms, chrome slots, admitted custom tags/attributes, and widget
configuration.

## Customize Through Public Hooks

- Override documented `--kpress-*` custom properties; do not copy internal CSS.
- Drive theme, palette, and font state through documented `data-kpress-*` attributes.
- Import only JavaScript exports pinned by the public contract.
- Treat unlisted Python names, CSS tokens, selectors, and JavaScript exports as private.

A rendered fragment leaves theme and palette attributes to its host.
Standalone pages stamp the document’s `<html>` element.
An embedding host stamps `data-kpress-resolved-theme` (and optionally
`data-kpress-palette`) on one chosen scope and updates it on toggle.
Fragment manifests omit `theme.js` and page-default widgets; set
`include_theme_resolver=True` only when KPress should own root theme state, persistence,
and OS-theme tracking.
The explicit `asset_policy="all"` includes the resolver by definition; use `auto` or
`none` for host-owned fragments.
Explicit settings controls remain host-safe: handle their `theme:request`, apply host
state, then emit `theme:change`. An element-level attribute deliberately wins over an
ancestor scope (a stamped element is a coherent theme island); body-portaled tooltips
escape non-`:root` wrapper scopes, so wrapper-scoped hosts stamp `:root` too.

## Keep Startup and Print Predictable

Use the standard standalone shell when KPress owns the page.
It resolves the saved theme in the head and paints the built-in palette’s canvas color
before linked CSS arrives. For embedded fragments, supply the resolved color scheme
and the final canvas color in the host’s head and load the reader styles in manifest
order. Use a local system font for shared navigation so it stays stable as webfonts load.
Keep fixed scrolling and host chrome out of print, and use KPress’s print styles and PDF
workflow.
[Web Page Startup and Print](https://github.com/jlevy/kpress/blob/main/docs/kpress-operations-and-host-integration.md#web-page-startup-and-print)
·
[Rendering Review](https://github.com/jlevy/kpress/blob/main/docs/design-publication-system.md#rendering-review)
·
[Cache Policy](https://github.com/jlevy/kpress/blob/main/docs/design-publication-system.md#cache-policy)

## Enable Opt-In Modules

Enable only the modules the host uses via `RenderOptions(modules=(...))` in Python or
`format.modules` in YAML. The devices and definitions modules begin with the 0.4.0
alpha. Check the installed version and the module’s `contract.py` before using a seam.
Pages that leave a module unused keep identical output.

- Use `kpress.devices` for block and inline devices with visible or accessible kind
  labels, decorative Lucide icons, and optional folds.
  Resolve source dialects in the host and use `device_markdown` to generate paired
  `<k-block>` tags.
- Use `kpress.definitions` for checked JSON records, `<k-block kind="glossary">` and
  `<k-block kind="term" ref="id">` placements, native `term:` links, and previews.
  Keep authored IDs stable and run `kpress definitions check FILE` before publishing.

Publish the matching module configuration with the content that uses it.
Run the module demo to verify the rendered pages, links, and fallbacks.
Use the file paths in the index at the version or commit you pinned.
[KPress Modules](https://github.com/jlevy/kpress/tree/main/docs/modules)

## Keep Markup in Templates

Do not assemble HTML, CSS, or JavaScript in Python string literals.
Put generated markup in template or asset files and keep Python responsible for
orchestration and data.

When using Jinja directly, configure autoescaping and strict undefined values.
Mark trusted pre-rendered markup explicitly; escape ordinary data by default.

## Typography

Prefer the pinned host font hooks when replacing the default families.
Override related weight tokens when the replacement face does not support the same
variable-font axis.

Size the document through the one base knob: set `--kpress-host-font-size-base` (any
length, e.g. `17px`) once on `:root` and every kpress font size, bullet, and label
scales proportionally, independent of the browser root font size.
Never scale by overriding ramp tokens; override a public ramp/label/bullet token only
for a deliberate design divergence from its derived ratio (e.g. aligning mono or label
sizes with host chrome).
The `:root` hook also reaches body-appended tooltips; a `.kpress`-scoped override does
not, and a redeclared base also overrides kpress’s print re-rooting.

Use root-absolute URLs for webfonts injected into pages at different route depths, and
ensure the host copies those files into the published tree.
Verify actual computed families in a browser; a declared `@font-face` does not prove
that the page uses it.

## Validate the Integration

For a released dependency, test installation and the documented quickstart in a clean
project outside the source checkout.
For a source pin, run the same host suite against the exact commit.

For visual or runtime changes, check light, dark, and custom palettes; narrow and wide
layouts; print; browser console/network failures; and the host’s injected behaviors.
Run KPress’s public-contract tests whenever a host begins consuming a new seam.
For a module, also check the host’s pages that do not use it are unchanged, the module’s
diagnostics are empty, and print and script-free output keep labels, entries, and links.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
