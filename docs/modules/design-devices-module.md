---
title: Devices Module Design
description: Author and integrate structural devices, decorative icons, inline forms, and accessible disclosure in KPress.
---
# Devices Module Design

A structural device tells readers what kind of passage they are reading.
A note adds context, a worked example demonstrates a procedure, and a warning names a
risk. KPress renders the kind as text and uses a theme tone and an optional Lucide icon
to reinforce it. Devices remain readable in print and in script-free HTML.

The module is opt-in and alpha.
The host chooses its vocabulary, translates source dialects, and decides what to
publish. KPress owns the rendered form and its accessibility and asset behavior.
[Module Stability](README.md#alpha-stability)

## Authoring and Portability

Choose the source profile according to where readers see the source.
For GitHub-facing Markdown, use marker-only native alerts for the five documented kinds
and a written label for a portable fallback.
For direct KPress authoring, the alpha supports the device fence below.
Obsidian and glyph-driven sources can retain their own spelling and use a publishing
adapter.

Ojoshe’s earlier `<k-block kind="…">` wrapper is a design precedent.
A paired tag carries a typed-looking kind, metadata and explicit boundaries in both
inline and block contexts.
GitHub’s Markdown renderer removes that wrapper and its attributes.
With blank lines, ordinary Markdown inside it can still render cleanly.
The KPress fence provides a normal Markdown token body and explicit module usage.
Its delimiters remain visible on GitHub.
[Format comparison and production probes](../project/research/research-2026-12-01-device-formats-and-portability.md)

## Enable It

```yaml
# kpress.yml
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

Open a fenced container with `device` and a kind, and close it with the same fence:

```markdown
::: device warning

Rotate the key before you publish the bundle.

:::
```

Add a title after the kind.
The kind label stays visible.
The title follows it and keeps its inline Markdown:

```markdown
::: device tip A *faster* path

Cache the parsed catalog for repeated renders.

:::
```

Put the anchor, classes, and host attributes on the line above the fence.
One blank line between the attribute line and the fence is also accepted.

```markdown
{#key-rotation .narrow data-source=portable}

::: device important

Every published bundle names its key.

:::
```

The body is ordinary KPress Markdown: links, math, footnotes, code, quotations, lists,
tables, and headings all work.
A heading inside a device is a normal heading with a TOC entry; the label itself is not
a heading.

## Folds, Inline Devices, and Nesting

Add `+` to start a fold open or `-` to start it closed.
The title serves as the button label alongside the kind.
If the title contains a link or other interactive content, the browser leaves the body
expanded so readers can use the title controls.
Without scripts and in print, the complete body is visible.

```markdown
::: device note- How the cache key is built

Include the locale and the schema version.

:::
```

Put `[inline Markdown]{device=tip}` inside a list item to keep a device in the same
paragraph. Inline devices can carry an icon and expose the kind to assistive technology.
Use the block form when the visible label or a disclosure matters.

To nest devices, make the outer fence longer than the inner one:

```markdown
:::: device example Two cases

::: device caution

The second case needs a larger buffer.

:::

::::
```

Keep blank lines around fence lines, as above.
Markdown formatters that rewrap paragraphs, such as Flowmark, otherwise join a fence
with the lines next to it, and the device no longer parses.

Without the module enabled, these lines render as ordinary paragraphs.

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

The per-render parser records the kinds, icons, and folds it actually renders.
Literal markers in prose, HTML, code, and comments leave the module asset manifest
unchanged. The [alpha contract](../../src/kpress/devices/contract.py) pins the styles,
attributes, diagnostics, and runtime behavior.

A block device renders the kind, separator, title, and body in reading order.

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
  Labels with interactive content keep their original markup and expanded body.
  A link to a heading inside a folded device opens the containing folds.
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

Diagnostics carry the source line when the parser has it.

## Translate Another Dialect

KPress does not parse GitHub alerts, Obsidian callouts, or emoji markers.
A host that accepts those spellings rewrites them to device containers before rendering.
`device_markdown` builds the container with a fence long enough for any nested
containers in the body:

```python
from kpress.devices import device_markdown

device_markdown("tip", "Cache the parsed catalog.", title="A **faster** path")
# '::: device tip A **faster** path\nCache the parsed catalog.\n:::\n'
```

Pass `anchor`, `classes`, and host `data-*` `attrs` to put them on the attribute line; a
value that line cannot carry (a quote, brace, backslash, or line break) raises
`ValueError` instead of producing a line that renders as text.
`device_blocks(markdown)` lists the devices KPress would render, with zero-based line
spans and nesting depth, so an adapter can leave existing devices alone.

Use `device_attribute_line` when writing the container yourself.
Host metadata can travel on `data-*` attributes, including names admitted by the
document’s extra attributes.
KPress owns the `data-kpress-*` namespace.

### Preserve Meaning Across the Adapter

A source adapter should retain the source identifier, normalized kind, explicit title or
derived-title policy, Markdown body, disclosure state, host metadata, and source
location. Preserve unsupported syntax as source and report where a recognized device
cannot be represented.
Pass the profile explicitly.
GitHub `CAUTION` and Obsidian `caution` demonstrate why one alias map loses meaning.

The current string helpers cover the alpha syntax.
The escaped `<k-block>` wrapper in the earlier Ojoshe pipeline could carry metadata that
the alpha’s attribute line rejects.
The helper also lacks a separate disclosure-state parameter, so an adopter with existing
folds can keep its fold adapter.
Before calling a migration lossless, compare a paired-tag adapter and a typed input
against the same corpus.
Both candidates should use the catalog and renderer below the syntax decision.
Require round-trip metadata, no changes to literal source and published IDs, and the
same static output and asset behavior.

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

See the
[delivery evidence and remaining checks](../project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md).

Run the [module demo](../../examples/modules/README.md) for native structural and iconic
examples.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
