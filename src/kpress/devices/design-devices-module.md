---
title: Devices Module Design
description: Catalog-driven structural devices, decorative icons, inline forms, and accessible disclosure for KPress.
---
# Devices Module Design

A structural device tells readers what kind of passage they are reading.
A note adds context, a worked example demonstrates a procedure, and a warning names a
risk.
KPress renders the kind as text and reinforces it with a theme tone and an optional
Lucide icon. The complete content remains readable in print and in script-free HTML.

The module is opt-in and alpha.
A host owns its source dialect, vocabulary and publication choices.
The module owns the device markup, accessible presentation, disclosure enhancement and
page-scoped assets. Its named kinds and Python exports are pinned in the
[alpha contract](contract.py).

## Language and Composition

Devices use the shared paired `k-block` language.
The language specification defines tag recognition, quoted attributes, character
references, malformed input and the reserved `k-*` namespace.
This module interprets the `kind`, `title` and `fold` attributes and passes author IDs,
classes and permitted host metadata to its output.
[Language specification](../../../docs/kpress-design.md#block-language)

The definitions module owns the `term` and `glossary` kinds.
Device catalogs reserve both names.
A device body can contain a definition entry, glossary, native term link, footnote,
math, table, list, code block or nested device.
Each enabled module records its own usage and contributes its own assets.
Enabling devices does not require definitions, and enabling both modules leaves an
ordinary unused page unchanged.
[Module composition](../../../docs/modules/README.md)

Ojoshe selected a single paired tag and a kind attribute after testing glyph, GitHub,
portable and Obsidian source profiles.
The shared tag preserves that structured interchange and avoids a second attribute-line
grammar. GitHub removes the custom wrapper and metadata but renders a
blank-line-separated Markdown body.
A written label in the body remains useful where the source must convey the role without
a supporting renderer.
Native GitHub alerts can remain a host authoring dialect.
[Format comparison and production probes](../../../docs/project/research/research-2026-12-01-device-formats-and-portability.md)

## Enable It

```yaml
format:
  modules:
    devices: true
```

```python
from kpress.devices import DevicesModule
from kpress.format import RenderOptions

options = RenderOptions(modules=(DevicesModule(),))
```

## Write a Device

Put the opening tag, blank line, Markdown body and closing tag on separate lines.

```markdown
<k-block kind="warning">

Rotate the key before publishing the bundle.

</k-block>
```

The optional title contains inline Markdown.
Link references and footnotes in a title share the surrounding document’s labels.
Its footnotes are numbered in reading order.
The visible kind label leads it.

```markdown
<k-block kind="tip" title="A *faster* path" id="cache-tip" class="narrow" data-source="portable">

Cache the parsed catalog for repeated renders.

</k-block>
```

Quoted attributes use HTML character references.
A quote inside a value is `&quot;` and an ampersand is `&amp;`. Host metadata can
include braces, backslashes and encoded line breaks.
HTML output normalizes carriage returns to line feeds.
The module ignores authored `data-kpress-*` values so a source cannot select packaged
icons or tones independently of its catalog kind.

The label adds no heading or TOC entry.
A heading inside the body retains its normal anchor and TOC behavior.
Nest devices with the same paired tags.

```markdown
<k-block kind="example" title="Two cases">

<k-block kind="caution">

The second case needs a larger buffer.

</k-block>

Continue the example here.

</k-block>
```

## Folds and Inline Devices

Set `fold="open"` or `fold="closed"` for initial disclosure state.
The server renders the full body.
The optional browser behavior uses a native button with the complete kind and title as
its label. If the title contains a link or other interactive content, the body stays
expanded so the title controls remain usable.
Print includes the complete body.

```markdown
<k-block kind="note" title="How the cache key is built" fold="closed">

Include the locale and schema version.

</k-block>
```

Use the same paired tag inside a paragraph or list item for an inline device.

```markdown
- <k-block kind="tip">**A faster path** keeps the parsed catalog.</k-block>
```

Inline devices render as spans with an optional decorative icon and an accessible kind
label. Their body supplies the visible inline text.
A `title` or `fold` on an inline device produces a diagnostic and the inline body
remains readable.

## Built-In Kinds

The first five kinds match GitHub’s alert names; the last five are explainer devices for
technical writing. Kinds marked *aside* render as HTML `aside` (supplementary); the
others stay in the main flow.

| Kind | Label | Icon | Tone | Element |
| --- | --- | --- | --- | --- |
| `note` | Note | notebook-pen | blue | aside |
| `tip` | Tip | lightbulb | green | aside |
| `important` | Important | badge-alert | purple | div |
| `warning` | Warning | triangle-alert | amber | div |
| `caution` | Caution | octagon-alert | orange | div |
| `danger` | Danger | skull | red | div |
| `info` | Info | info | blue | aside |
| `abstract` | Abstract | clipboard-list | cyan | div |
| `todo` | To do | list-checks | cyan | div |
| `success` | Success | circle-check | green | div |
| `question` | Question | circle-question-mark | teal | aside |
| `failure` | Failure | circle-x | red | div |
| `bug` | Bug | bug | magenta | div |
| `example` | Example | flask-conical | purple | div |
| `quote` | Quote | quote | indigo | aside |
| `confusion` | Common confusion | badge-question-mark | magenta | div |
| `controversy` | Controversy | tornado | orange | aside |
| `technical` | Technical | sigma | indigo | aside |
| `scientific` | Scientific | microscope | teal | aside |
| `new` | New | newspaper | teal | aside |
| `story` | Story | message-circle | rose | aside |
| `resources` | Resources | link | magenta | aside |
| `incomplete` | Under construction | construction | amber | div |
| `pitfall` | Pitfall | shield-alert | rose | div |
| `worked-example` | Worked example | pencil-ruler | purple | div |
| `definition` | Definition | book-open | teal | div |
| `notation` | Notation | variable | indigo | aside |
| `key-point` | Key point | key-round | blue | div |

An **Under construction** device is published content.
Describe the specific gap and what the reader can still rely on.
Keep private to-do notes out of the source rather than hiding them with CSS.

## Add Your Own Kinds

A host defines kinds as `DeviceKind(id, label, icon, tone, element)` data.
Reuse a built-in ID to replace that kind.
Choose `aside` for supplementary content and `div` for a passage the reader needs to
follow the argument.
An icon is one of the vendored icon keys, and a tone is one of `neutral`, `red`,
`orange`, `amber`, `green`, `teal`, `cyan`, `blue`, `indigo`, `purple`, `magenta`, and
`rose`. No kind supplies CSS, SVG, or HTML.

```yaml
format:
  modules:
    devices:
      kinds:
        worked-example: {label: Worked example, icon: flask-conical, tone: purple}
        notation: {label: Notation, icon: sigma, tone: indigo, element: aside}
```

```python
from kpress.devices import DeviceKind, DevicesModule

DevicesModule(
    kinds=(DeviceKind(id="worked-example", label="Worked example", icon="flask-conical"),),
)
```

Set `include_default_kinds: false` to allow only your own kinds, and `icons: false` to
render labels without icons and skip the icon stylesheet.

## Rendering Contract

The shared parser recognizes paired tags outside code and comments.
The device rule claims block and inline kinds outside the definitions namespace.
Unknown block kinds retain a plain label and body with a diagnostic.
An unknown inline kind keeps its inline body and author metadata and selects no module
assets.

A host can explicitly admit raw `k-block` through `extra_tags` and its `kind` attribute
through `extra_attributes`. In that configuration, kinds outside the resolved device
catalog stay with the host’s raw-tag renderer and select no device assets or
diagnostics. This preserves controls such as hidden passages and epigrams while the same
host uses shared presentation for known callouts.
The definitions module retains its reserved `term` and `glossary` ownership.

A known block renders a catalog-selected `aside` or `div`, a label paragraph and a body
wrapper. The kind label, separator and optional rendered title appear in reading order.
Host attributes are escaped as data.
The document’s trust policy applies to title and body Markdown.
Labels, icons and tones come from the resolved catalog.

```html
<aside class="kpress-device" id="cache-tip" data-kpress-device="tip"
       data-kpress-device-tone="green" data-kpress-device-icon="lightbulb">
<p class="kpress-device-label"><span class="kpress-device-kind">Tip</span><span
   class="kpress-device-separator">: </span><span class="kpress-device-title">A faster path</span></p>
<div class="kpress-device-body">…</div>
</aside>
```

The fold behavior sets `aria-controls` and `aria-expanded`, opens enclosing folds for
fragment navigation, preserves body IDs, and restores the original markup on disposal.
The static body is complete before the behavior runs.
The inline form uses `kpress-device-inline` and a visually hidden
`kpress-device-inline-kind` span.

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
[Asset notices](../../../NOTICE.md)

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
| `unknown_device_kind` | A block or inline device names a kind outside the resolved catalog. The body stays readable. |
| `invalid_device` | A recognized device has no valid lowercase kind ID. |
| `invalid_device_attributes` | Disclosure state is invalid, or an inline device supplies block-only title or fold settings. |

Diagnostics carry the source line when the parser has it.
A malformed or unmatched tag follows the shared language fallback and the document’s raw
HTML policy.

## Translate Another Dialect

A host can map a glyph paragraph or a source callout to the same normalized fields:
kind, title Markdown, body Markdown, fold state, stable anchor, classes and metadata.
Keep profile selection explicit.
GitHub `CAUTION` and Obsidian `caution` demonstrate why one global alias table loses
meaning. Preserve source identifiers separately from the catalog kind, and keep
unsupported source literal with a host diagnostic.

```python
from kpress.devices import device_markdown

text = device_markdown(
    "tip",
    "Cache the parsed catalog.",
    title="A **faster** path",
    fold="open",
    anchor="cache-tip",
    attrs={"data-source-kind": "tip", "data-metadata": 'say "hello"'},
)
```

`device_markdown` serializes the shared paired tag and escapes attribute values.
It validates the kind, disclosure state, anchor, classes and host attribute names.
`device_blocks(markdown)` reports recognized device spans in source order, with
zero-based lines and nesting depth.
An adapter uses those spans to preserve existing devices while rewriting a source
dialect.

## Evidence and Remaining Work

The Ojoshe catalog and gallery exercised source profiles, aliases, nested blocks,
list-item wrappers, published anchors, light and dark presentation, narrow controls and
disclosure. The shared module retains the finite icon catalog, usage-based asset
selection and complete print and script-free body.
Its Python helper now carries opaque metadata and disclosure state explicitly.

The module examples and tests cover block and inline tags, nested bodies, sanitizer
survival, titles with math and links, footnotes, stable anchors, invalid kinds, and
metadata containing punctuation.
The combined module example should demonstrate a folded device with a term link and a
rendered definition entry in the same document.

Track high-contrast and print measurements, source-profile validation and the exact
adopter revisions in the
[delivery plan](../../../docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md).
Run the [module examples](../../../examples/modules/README.md) for native structural,
iconic and combined pages.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
