---
title: Devices Module
description: Author labeled structural blocks such as notes, warnings, and worked examples with the opt-in kpress.devices module, and map another authoring dialect onto them.
---
# Devices Module

A *device* is a labeled block that tells a reader what kind of passage they are reading:
a note, a warning, a worked example, a gap in the explanation.
The `kpress.devices` module renders devices with a visible label, an optional icon, and
a tone color. The label is real text, so a device keeps its meaning in print, in PDF,
without CSS or JavaScript, and to assistive technology.

**Stability:** alpha.
See [KPress Modules](README.md) for what that means, and
[Structural Devices Design](devices-design.md) for the design.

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

Give a device a stable anchor, and optionally classes, on a line before the fence:

```markdown
{#key-rotation}

::: device important

Every published bundle names its key.

:::
```

The body is ordinary KPress Markdown: links, math, footnotes, code, quotations, lists,
tables, and headings all work.
A heading inside a device is a normal heading with a TOC entry; the label itself is not
a heading.

## Fold a Block or Mark a List Item

Add `+` to start a fold open or `-` to start it closed.
The title serves as the button label alongside the kind.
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

A host adds kinds, or replaces a built-in kind by id, as data.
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

An unknown kind renders as a plain labeled block with its content intact and reports an
`unknown_device_kind` diagnostic with its line.
A fence with no kind reports `invalid_device`. An attribute line before a fence that
cannot be parsed reports `invalid_device_attributes` instead of silently rendering as
text.

## Markup and Styling

```html
<aside class="kpress-device" data-kpress-device="tip"
       data-kpress-device-tone="green" data-kpress-device-icon="lightbulb">
<p class="kpress-device-label"><span class="kpress-device-kind">Tip</span></p>
<div class="kpress-device-body">…</div>
</aside>
```

Style hooks are pinned in
[`kpress.devices.contract`](../../src/kpress/devices/contract.py): the classes above,
the three data attributes, and the variables `--kpress-device-accent`,
`--kpress-device-hue`, `--kpress-device-lightness`, `--kpress-device-chroma`,
`--kpress-device-icon`, and `--kpress-device-icon-size`. Devices read the document’s
theme tokens, so palettes, dark mode, and print apply without extra work.

A page that renders a device loads `modules/devices/devices.css` (about 4 KB), and
`modules/devices/device-icons.css` (about 2.4 KB compressed) when a device has an icon.
Icons are Lucide glyphs used as CSS masks: they need no markup or request of their own
and work in every asset mode, including inline and offline output.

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

The host keeps its source dialects, aliases, and vocabulary.
Ojoshe’s
[structural devices](https://github.com/jlevy/ojoshe/blob/main/docs/project/structural-devices.md)
are a worked example.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
