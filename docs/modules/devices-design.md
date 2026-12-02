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

The authoring guide covers configuration, examples, and the built-in catalog.
The `kpress.devices.contract` module pins the Python API, browser behavior ID, styles,
attributes, and diagnostics for the alpha release.

## Responsibilities

| Concern | KPress (`kpress.devices`) | Host |
| --- | --- | --- |
| Meaning of a passage | Renders the kind’s label as real text | Chooses the kind |
| Vocabulary | A general catalog of kinds | Adds or replaces kinds as data |
| Source syntax | Block containers and inline device spans | Selects a dialect profile and translates its callouts |
| Presentation | Markup, tones, icons, print, dark mode, folds | Theme tokens and any site-specific styling |
| Publication policy | None | What is published, hidden, or editorial |

An adapter resolves the source spelling to a catalog kind before KPress parses the
document. The resolved ID is the presentation identity.
The original spelling, title, and opaque metadata can travel separately when the host
needs them for round-tripping or diagnostics.

## Parser and Asset Boundary

The module registers its rules on the per-render Markdown parser.
Recognized blocks and inline spans record the kinds, icons, and folds actually rendered.
The site publisher consumes that manifest after rendering.
Literal markers in code, comments, raw HTML, and ordinary prose leave the manifest
unchanged. The usual document trust policy applies to the generated label, title, body,
and author attributes.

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
- **Anchor, classes, host data.** Place `{#key-rotation .wide data-source=obsidian}`
  immediately before the fence or leave one blank line between them.
  The ID and classes belong to the outer element.
  Host `data-*` values survive sanitization, including names explicitly admitted in the
  document’s extra attributes.
  KPress owns the `data-kpress-*` namespace.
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

The 28 built-in kinds share the same visual grammar.
Choose `aside` only for supplementary content.
A warning, definition, or worked example that carries the argument belongs in a `div`. A
host can replace a builtin by ID or supply only its own catalog.
The configuration validates icon keys, tones, and elements against the module’s
vocabulary.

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

- **Block label and title.** The label is a paragraph with the kind, a real text
  separator, and the optional title.
  The kind stays legible in print, plain text, and assistive technology.
  Headings in the body keep their TOC entries.
- **Inline devices** render as
  `<span class="kpress-device-inline" data-kpress-device=…>` that keeps the span’s
  inline Markdown and begins with a visually hidden kind label.
- **Folds.** The server marks the initial state with `data-kpress-device-fold` and
  renders every body expanded.
  The browser moves the complete label into a native button, sets `aria-controls` and
  `aria-expanded`, and applies the initial state.
  The existing body ID is preserved when present.
  Print expands all bodies and hides the chevrons.
  Disposing the behavior restores the server markup.
- **Trust.** Titles use the document’s inline Markdown and trust rules.
  KPress escapes catalog labels, IDs, and attribute values as data.
  Host metadata has no effect on style selection.

## Presentation

The styles are scoped below `.kpress`. Tones share an OKLCH lightness and chroma with
theme-aware values. `neutral` uses the document border and muted text.
The kind is set in sans caps while the title keeps its case and inline emphasis.
A narrow measure can wrap the title while the icon stays with the first line of the
kind. A device may span pages in print, with the label kept with the first lines of its
body.

The 28 Lucide glyphs are vendored from a pinned commit.
The generator embeds the reviewed geometry as CSS masks, using the device accent for
their fill and `CanvasText` in forced colors.
A mask adds no separate fetch, accessibility node, or author-supplied SVG. With the
stylesheet available it works across origins and offline.
The visible block label and the inline span’s accessible text carry the meaning if a
mask fails or the host disables icons.
[Asset notices](../../NOTICE.md)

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

## What the Callout Gallery Exercised

The [public device gallery](https://ojoshe.com/devices/) provides real examples of how
the same presentation serves several source formats.
The adopter fixtures distinguish the following cases.
The module receives the resolved result of each case.

| Input case | Adapter decision |
| --- | --- |
| GitHub alert names | Keep the five alert names distinct, including `caution`. The strict profile leaves custom titles, metadata, folds, and nesting literal. |
| Portable callouts and glyphs | Allow an inline Markdown title with a known kind. A title that repeats the kind label can be omitted. Keep an unrecognized marker literal. |
| Obsidian callouts | Resolve aliases before selecting presentation. For example, `caution` maps to `warning` in this profile. Keep source spelling for a derived title and preserve metadata as opaque data. |
| Unknown Obsidian type | Use note presentation while retaining the normalized source spelling. Preserve malformed or over-limit markers literally with a host diagnostic. |
| Nested blocks and list items | Preserve the body and its list or quote structure. Convert nested blocks inside out and keep the established heading, TOC, and body IDs. Use inline presentation when the list item is the unit of meaning. |
| Metadata that cannot be emitted | Keep the original source and report a diagnostic. Double quotes, braces, backslashes, and line breaks cannot round-trip through an attribute value. |
| Local control devices | Keep editorial notes, hidden content, alignment, and other publication controls in the host. An anonymous labeled definition can use a device without creating a glossary record. |

The adoption exercised marker profiles, aliases, nested callouts, byte savings from
replacing duplicated icon CSS, unchanged headings and TOC anchors, light and dark
rendering, narrow fold controls, Enter to toggle, and expanded print and script-free
output. The native fold owns the complete label so a host no longer needs a script that
reparents its internal spans.
An adopter’s existing evidence for its own controller is distinct from a browser check
of KPress’s native fold after repinning.

Inline devices carry a kind and inline content.
Use a block for titles and disclosure.
See the
[delivery evidence and remaining checks](../project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md).

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
