---
title: KPress Modules
description: How opt-in alpha modules extend KPress without changing documents that do not use them, and how to enable, disable, and graduate one.
---
# KPress Modules

A module is an optional KPress feature with its own syntax, markup, styles, scripts,
public contract, docs, and tests.
A site enables only the modules it wants.
A page that does not use an enabled module renders byte for byte as it would without it.

| Module | Package | What it adds | Stability |
| --- | --- | --- | --- |
| [Devices](devices.md) | `kpress.devices` | Labeled structural blocks such as notes, warnings, and worked examples, with optional icons | Alpha |
| [Definitions](definitions.md) | `kpress.definitions` | Checked term records, glossary entries with stable anchors, term links, and optional previews | Alpha |

The [runnable module demo](../../examples/modules/README.md) builds a site with
structural and iconic devices, a linked glossary, and a plain Markdown control page.

## Enabling a Module

In Python, pass configured modules to `RenderOptions`:

```python
from kpress.devices import DevicesModule
from kpress.format import RenderOptions, render_page

page = render_page(document, RenderOptions(modules=(DevicesModule(),)))
```

In `kpress.yml`, list modules under `format.modules`. A value of `true` or `on` enables
a module with its defaults; a mapping enables it with settings; `false` or `off` leaves
it out.

```yaml
format:
  modules:
    devices: true
```

Remove a module from the list to disable it.
Its syntax then renders as ordinary text, so a document can carry the syntax before a
site turns the module on.

## What Every Module Guarantees

- **Zero cost when unused.** A module records usage only from syntax it parsed.
  Words in prose, code, comments, or author-written HTML never count.
  An unused module adds no HTML, CSS, JavaScript, preloads, import-map entries, or
  requests to a page, under every asset policy and asset mode.
  A mixed site ships a module’s files once and references them only from the pages that
  use it.
- **Static first.** Module content is readable with no JavaScript, in print, and in PDF.
  Any script is a progressive enhancement with a native fallback.
- **Trust policy.** Module markup passes through the document’s sanitizer, or is built
  from trusted data after it.
  Labels, ids, and record text are data, never raw HTML, CSS, or SVG.
- **Own scope.** Python code lives in the module’s package, assets under
  `src/kpress/format/static/modules/<id>/`, the alpha surface in the package’s
  `contract.py`, and tests under `tests/modules/` and `tests/<id>/`. The core renderer
  knows modules only through the small protocol in
  [`kpress.format.modules`](../../src/kpress/format/modules.py).

## Alpha Stability

An alpha module’s Python names, CSS classes and variables, data attributes, diagnostics,
and file locations are pinned in its own `contract.py`, not in `kpress.contract`. They
can change in a minor release, and the release notes say how.
The core KPress contract does not depend on any module.

A module graduates to stable when at least two independent hosts use the same interface
without local workarounds, its browser and print checks pass on real browsers, and its
surface moves into `kpress.contract` with the same tests.
Each module can graduate, change, or be removed in its own minor release.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
