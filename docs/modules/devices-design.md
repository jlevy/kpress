---
title: Structural Devices Design
description: Design of the opt-in kpress.devices module, which renders labeled structural blocks (notes, warnings, worked examples, pitfalls) with icons, tones, folds, and inline forms.
---
# Structural Devices Design

A *structural device* tells a reader what kind of passage they are reading: a note, a
warning, a worked example, a pitfall, a gap in the explanation.
The `kpress.devices` module renders devices as labeled blocks with a visible label, an
optional icon, and a tone color, and keeps their meaning when CSS, color, icons, or
scripts are unavailable.

The module is **alpha** and opt-in.
Its public surface is pinned in `kpress.devices.contract`, apart from the stable
`kpress.contract`; see the module overview (`docs/modules/README.md`) for what alpha
means and how a module graduates.
The author guide is `docs/modules/devices.md`.

## Responsibilities

| Concern | KPress (`kpress.devices`) | Host |
| --- | --- | --- |
| Meaning of a passage | Renders the kind’s label as real text | Chooses the kind |
| Vocabulary | A general catalog of kinds | Adds or replaces kinds as data |
| Source syntax | One native syntax (`::: device`) | Translates its own dialects (GitHub alerts, Obsidian callouts, glyph markers) |
| Presentation | Markup, tones, icons, print, dark mode, folds | Theme tokens and any site-specific styling |
| Publication policy | None | What is published, hidden, or editorial |

KPress never parses a host dialect.
A host adapter rewrites its spellings to the native syntax before rendering, which keeps
every dialect’s aliases, profiles, and compatibility rules in the host and gives every
host the same rendered output.

## Module Boundary

The module reaches the renderer only through the module seam (`RenderOptions.modules`,
`kpress.format.modules`), which gives it four hooks:

1. It registers its syntax on the per-render Markdown parser.
2. It records *usage facts* (kinds, icons, folds) from syntax it parsed.
3. It may add trusted markup after sanitization (devices add none).
4. It returns page-scoped assets for a document that has usage facts.

A document that never opens a device renders byte for byte as it would without the
module, under every asset policy and asset mode.
Words that look like device syntax in prose, code, comments, or author-written HTML
record no usage and select no assets.

## Authoring Syntax

A block device is a fenced container whose info string is `device`, a kind id, and an
optional title in inline Markdown:

```markdown
::: device worked-example One ciphertext, two possible messages

Put a dot at $(0,2)$ and read the class.

:::
```

- **Body.** Ordinary KPress Markdown: links, math, footnotes, code, quotations, lists,
  tables, and headings.
  Headings inside a body keep their normal ids and TOC entries.
- **Anchor, classes, host data.** An attribute line before the fence, directly above it
  or one blank line above it: `{#key-rotation .wide data-source=obsidian}`. Host
  `data-*` attributes ride through to the device element; `data-kpress-*` names are
  reserved.
- **Nesting.** The outer fence is longer than the inner one (`::::` around `:::`).
- **Folds.** A `+` or `-` after the kind (`::: device note- Details`) makes the device
  collapsible, starting open or closed.
- **Inline devices.** An attribute span marks inline text, typically a list item:
  `- [**A faster path** with a cache]{device=tip}`.

Blank lines around fence lines keep the syntax stable under paragraph-rewrapping
Markdown formatters, which otherwise join a fence with its neighbors.

## Kind Model

A kind is data: `DeviceKind(id, label, icon, tone, element)`.

- `label` is the visible text that carries the meaning.
- `icon` names one glyph from the vetted set (`DEVICE_ICONS`), or `None`.
- `tone` names one color from a fixed palette (`DEVICE_TONES`): `neutral` plus eleven
  hues at a shared lightness and chroma, so devices read as one family.
- `element` is `aside` for supplementary content and `div` for content the surrounding
  text depends on.

The built-in catalog covers GitHub’s five alert names (note, tip, important, warning,
caution), common callouts (danger, info, abstract, to do, success, question, failure,
bug, example, quote, common confusion, controversy, technical, scientific, new, story,
resources, under construction), and explainer devices (pitfall, worked example,
definition, notation, key point).
Hosts add kinds or replace built-in kinds by id, and can limit documents to their own
kinds. A host never supplies CSS, SVG, or HTML for a kind, so every kind renders through
the same stylesheet.

## Rendering Contract

A block device renders as:

```html
<aside class="kpress-device" id="…" data-kpress-device="worked-example"
       data-kpress-device-tone="purple" data-kpress-device-icon="pencil-ruler">
<p class="kpress-device-label"><span class="kpress-device-kind">Worked example</span><span
   class="kpress-device-separator">: </span><span class="kpress-device-title">One ciphertext…</span></p>
<div class="kpress-device-body">…</div>
</aside>
```

- **The kind label always shows.** A title follows it rather than replacing it, so the
  role survives print, PDF, copy, and assistive technology after the decorative icon is
  gone. The label is a paragraph, not a heading, and adds no TOC entry.
- **Inline devices** render as
  `<span class="kpress-device-inline" data-kpress-device=…>` that keeps the span’s
  inline Markdown and begins with a visually hidden kind label.
- **Folds** add `data-kpress-device-fold="open|closed"`. The server renders every body
  expanded. A small behavior moves the label into a native toggle button with
  `aria-expanded` and `aria-controls` and hides a closed body; print shows it again.
- **Trust.** Device markup uses standard elements and `data-*` attributes, so it passes
  the sanitizer unchanged.
  Titles are inline Markdown rendered with the document; labels and ids are escaped
  data.

## Presentation

Every rule is scoped below `.kpress` and reads the document’s theme tokens, so palettes,
dark mode, and print apply without extra work.
Tones are OKLCH hues at one lightness and chroma, flipped for dark mode, with `neutral`
using the document border and muted text.
Icons are Lucide glyphs used as CSS masks from data URIs, so they take the tone’s
accent, need no markup or request of their own, and work in every asset mode, offline
and across origins. In forced-colors mode they paint in `CanvasText`. Labels are sans
caps; a title keeps sentence case and wraps under the kind on narrow screens, and the
icon stays on the first line.

## Assets

| Asset | Selected when |
| --- | --- |
| `modules/devices/devices.css` | The page renders a block or inline device |
| `modules/devices/device-icons.css` | A rendered device has an icon (and icons are on) |
| `modules/devices/fold.js` (+ `js/runtime.js`) | The page renders a folded device |

`asset_policy="all"` keeps its complete core closure and adds device assets only to a
page that uses them; `none` emits no assets and keeps the static markup.
A mixed site writes each module file once and references it only from consuming pages.
Hashed builds give `fold.js` import-map entries for its own file and the core module it
imports.

## Diagnostics

| Type | Cause |
| --- | --- |
| `unknown_device_kind` | A block or inline device names a kind outside the resolved catalog. The content renders as a plain labeled block or plain text. |
| `invalid_device` | A fence has no kind id. |
| `invalid_device_attributes` | An attribute line above a fence could not be parsed and rendered as text. |

Each diagnostic carries the source line.

## Adapter API

- `device_markdown(kind, body, *, title, anchor, classes, attrs)` builds a device with a
  fence longer than any container fence in the body and a validated attribute line.
  It raises `ValueError` for a value the attribute syntax cannot carry.
- `device_attribute_line(...)` builds that line on its own.
- `device_blocks(markdown)` lists the devices KPress would render (kind, title,
  zero-based line span, nesting depth), parsed with KPress’s own configuration, so an
  adapter can leave existing devices alone.
- `kpress.yml` configures the module under `format.modules.devices` (`icons`,
  `include_default_kinds`, `kinds`).

## Known Limits

- KPress has no native syntax for GitHub alerts or other dialects; hosts translate them.
- Inline devices have no title or fold.
- Folds need the behavior script for interaction; without it, devices stay expanded.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
