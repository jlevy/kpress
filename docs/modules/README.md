---
title: KPress Modules
description: How opt-in alpha modules extend KPress without changing documents that do not use them, and how to enable, disable, and graduate one.
---
# KPress Modules

A module is an optional KPress feature with its own semantic kinds, rendered markup,
styles, scripts, contract, and tests.
The modules use the same [KPress block language](../kpress-design.md#block-language).
A site enables only the modules it wants.
A page that does not use an enabled module renders byte for byte as it would without it.

| Module | Package | What it adds | Stability |
| --- | --- | --- | --- |
| [Devices](../../src/kpress/devices/design-devices-module.md) | `kpress.devices` | Catalog kinds for labeled passages, inline treatment, decorative icons, and folds | Alpha |
| [Definitions](../../src/kpress/definitions/design-definitions-module.md) | `kpress.definitions` | The reserved `glossary` and `term` block kinds, checked records, stable anchors, term links, and optional previews | Alpha |

The [runnable module demo](../../examples/modules/README.md) builds a site with
structural and iconic devices, a checked glossary, a plain Markdown control page, and a
worked example combining devices, definitions, and footnotes.

## Enabling a Module

In Python, pass configured modules to `RenderOptions`:

```python
from kpress.definitions import DefinitionsModule
from kpress.devices import DevicesModule
from kpress.format import RenderOptions, render_page

definitions = DefinitionsModule.from_file("glossary.json", glossary_href="glossary.html")
page = render_page(document, RenderOptions(modules=(DevicesModule(), definitions)))
```

In `kpress.yml`, list modules under `format.modules`. A value of `true` or `on` enables
a module with its defaults; a mapping enables it with settings; `false` or `off` leaves
it out.

```yaml
format:
  modules:
    devices: true
    definitions:
      file: glossary.json
      glossary_href: glossary.html
```

Remove a module from the list to disable it.
Unclaimed paired tags fall back to the document’s ordinary Markdown and HTML behavior.

## Composition and Ownership

Markdown establishes block and inline boundaries first.
The shared tag grammar identifies paired source, and the configured modules claim their
own kinds. Each module operates on the same rendered document and records its usage
independently. An entry can appear inside a device, and a device body can refer to a
checked term or contain ordinary footnotes.
Reversing module order preserves these relationships and the assets selected.
Manifest order can follow the configured module order.

The renderer collects headings, footnotes, and assets for the composed document.
The host chooses which modules and data to supply.
Its source-to-source adapters own dialect names and publication controls.
They use Markdown and the paired-tag grammar as their cross-process contract.
The in-process token rules remain internal.

## Rendering Guarantees

- **Zero cost when unused.** A module records usage only from source it recognizes.
  Prose, code, comments, and unrelated HTML do not count.
  An unused module adds no HTML, CSS, JavaScript, preloads, import-map entries, or
  requests to a page, under every asset policy and asset mode.
  A mixed site ships a module’s files once and references them only from the pages that
  use it.
- **Static first.** Module content is readable with no JavaScript, in print, and in PDF.
  Any script is a progressive enhancement with a native fallback.
- **Trust policy.** Module text and attributes follow the document’s trust rules.
  KPress escapes generated labels and IDs.
  Author Markdown in bodies, titles, and definitions receives the same trust policy as
  the rest of the document.
- **Own scope.** Python code and the design live in the module’s package, assets under
  `src/kpress/format/static/modules/<id>/`, the alpha surface in the package’s
  `contract.py`, and tests under `tests/modules/` and `tests/<id>/`. The core renderer
  knows modules only through the small protocol in
  [`kpress.format.modules`](../../src/kpress/format/modules.py).

## Alpha Stability

An alpha module’s Python names, CSS classes and variables, data attributes, diagnostics,
and file locations are pinned in its own `contract.py`, not in `kpress.contract`. They
can change in a minor release, and the release notes say how.
The core KPress contract does not depend on any module.

Graduation depends on independent adopter evidence, browser and print verification, and
transfer checks. The
[delivery plan](../project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md#graduation-to-the-core-contract)
defines the acceptance criteria for moving an alpha surface into `kpress.contract`.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
