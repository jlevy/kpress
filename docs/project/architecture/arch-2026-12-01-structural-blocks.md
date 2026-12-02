---
title: Structural Blocks
description: Alpha KPress contract for labeled blocks (structural devices), icons, and per-document assets
author: KPress contributors (with Codex)
---
# Architecture: Structural Blocks

**Date:** 2026-12-01

**Status:** Accepted with revisions (2026-12-02). Ships as the opt-in alpha
`kpress.devices` module; see the
[delivery plan revision](../specs/active/plan-2026-12-01-structural-blocks-and-definitions.md#revision-opt-in-alpha-modules)
and `docs/modules/devices.md`.

A worked example or a short qualification should stay in the reading order and keep its
label when printed, embedded, or opened without JavaScript.
KPress can supply the shared rendering and asset handling.
The host still decides what its authoring syntax means, where to put a block, and which
statements are ready to publish.

This is the alpha contract of the `kpress.devices` module.
The baseline is
[KPress at 8b1ec3e](https://github.com/jlevy/kpress/tree/8b1ec3ee036598c75cfb1d61cd11ba9bf8ad2e89).
The
[delivery plan](../specs/active/plan-2026-12-01-structural-blocks-and-definitions.md)
sets the implementation order.
The [definitions design](arch-2026-12-01-definitions.md) uses this contract for
rendering labeled entries and selecting preview assets.

## What KPress Already Provides

| Existing surface | What the module uses |
| --- | --- |
| [Named Markdown containers and tabs](../../../src/kpress/format/markdown.py) | Existing authors keep containers such as `claim` and `summary`. Tabs, details, footnotes, and fenced code keep their own markup and behavior. |
| [Content authoring extension](../../kpress-design.md#conventions-not-a-closed-dialect) | A host may already preprocess glyphs and named callouts or admit inert custom tags. Keep dialect translation there. |
| [Document render path](../../../src/kpress/format/render.py) | The document profile feeds both `render_fragment` and `render_page`. Build extensions can transform an already parsed document tree. |
| [Contract and sanitization](../../../src/kpress/contract.py) | Register each deliberately supported public class and attribute alongside its tests. Generated labels, links and IDs obey the document’s trust policy. |
| [Package and publish assets](../../../src/kpress/format/assets.py) | Return typed per-document asset references. The publisher can materialize the site’s union without adding each asset to every page. |

## What Belongs in Each Layer

| Reader need | KPress responsibility | Host responsibility |
| --- | --- | --- |
| Read an example, notation note, key observation or qualification | Render one labeled body in reading order with an optional anchor. | Choose the label, text, position, and source spelling. |
| Identify supplementary context, a caution or a reader-visible gap | Offer a supplementary block where HTML `aside` fits. Keep the label and consequences legible in print. | Decide what is supplementary, give the gap a consequence, and release the wording for publication. |
| Find a formal term definition | Render a labeled body or a glossary entry with native links. | Maintain term records and citations and choose whether a block should join the glossary. |
| Tell an inference from a result or distinguish an editorial note | Present the supplied text and labels in source order. | Classify claims, apply editorial policy, and maintain private clarification records. |
| Align a passage or add a badge, ornament, or custom icon | Preserve existing alignment styles and allow host extensions through existing seams. | Own site-specific glyphs, palettes, labels, and decorative conventions. |
| Navigate across companion pages or select an output format | Use existing page and link contracts. | Own the Squares-style publication shell, tabs for views, TOC layout choices, and download links. |

A visible **Under construction** block is ordinary published content.
Its body describes the specific gap and what the reader can infer from the surrounding
text. A private TODO or unresolved-question record is excluded at the source boundary.
Hiding it with CSS would still publish its contents.

### Porting the Ojoshe catalog

- Ojoshe callouts such as Note, Tip, Warning, Example, Technical, and Incomplete can use
  the labeled block. The host keeps each label and decides which bodies warrant
  supplementary semantics.
  Status and warning labels require no client behavior.
- Quote, pull quote, and epigram keep quotation or ordinary Markdown semantics.
  Ojoshe can retain the distinct display treatment in its theme.
  Existing KPress boxed text and alignment remain available.
- Definition uses the labeled block for an anonymous teaching passage and the shared
  entry renderer when an authored term ID is available.
- Editorial note, hidden, and TODO remain publication decisions.
  An editorial note can use shared presentation after release.
  A private item is omitted before rendering.
- Glyph, GitHub, portable, and Obsidian spellings stay in Ojoshe’s adapter.
  The optional icon family can replace a host’s icons only where the mapping and exact
  asset provenance are shared.

## Rendering Contract

The implemented block has a plain-text kind id, an optional inline-Markdown title, a
Markdown body, an optional authored anchor from a `{#id}` line, and an element choice
from the kind (`aside` for supplementary content, `div` otherwise).
The native syntax is a fenced container, `::: device <kind> [title]`, nested by making
the outer fence longer.
A visible label paragraph comes first, then the body; the label adds neither a heading
nor a TOC entry, and headings inside the body keep their existing behavior.
Body Markdown retains links, mathematics, lists, quotations and footnotes.
Icons are keyed by a vetted icon name on the kind and are decorative once the label is
visible.

Use the existing document renderer for the body, then emit the shared wrapper before
asset selection. The implementation spike should try the existing tree-transform seam
with a typed annotation from the host adapter.
A transform operates after parsing and sanitization, so any markup that it supplies must
be generated safely and rechecked as needed.
If the seam cannot correctly preserve parsed body boundaries, source diagnostics and
native anchors, place a narrow annotation step in `format/markdown.py` before rendering.
Keep Markdown-it tokens internal.
Exercise both entry points with two concrete input specimens before freezing a Python
API or author syntax.

Treat labels and IDs as data.
The API does not take arbitrary HTML for the label, arbitrary CSS, SVG bytes, or a new
browser configuration language.
The structure feature applies to the document profile.
Source and verbatim views preserve input.
A host adapter should preserve an unrecognized spelling literally.
An explicitly invoked adapter reports invalid or unsupported nesting at the source
location and leaves a readable fallback instead of dropping content.

Use an existing theme token for line, text and surface colors and keep spacing scoped
below the document root.
Use square corners for these blocks.
Labels still carry their meaning with colors and decoration disabled.
A future icon is decorative once the label is visible.
Use `currentColor`, hide it from assistive technology, and avoid disturbing the existing
light, dark, and print typography.
Add only symbols used in that document, with scoped IDs for multiple injected fragments.
Let long labels wrap without collision and allow long blocks to break across print
pages. A static block needs no script.

## Assets for Consuming Documents

An unused feature costs **zero additional page or transfer bytes and zero requests**
under content-aware rendering.
Making a feature available on a site is different from using it on a page.
A labeled block selects its stylesheet.
A definition entry with no preview selects no preview payload or script.
A word that looks like a marker in source code, in a comment, or in raw HTML alone
cannot select these assets.
Treat usage as data produced by the rendering integration.
KPress permits generic `data-*` attributes on sanitized content, so this is also a trust
boundary. [Sanitizer](../../../src/kpress/format/sanitize.py)

At the baseline, `_render_asset_manifest` selects features in `auto`.
`resolve_package_asset_manifest` includes base CSS and resource files and filters ESM
dependencies to the selected closure.
Package optional block and preview assets as separately resolved feature assets.
Merge only a positive document’s feature references with its base manifest, using the
existing KaTeX composition as precedent.
Leave default CSS and JS lists, base sprite, shared print stylesheet and existing
modules byte-identical.
Use the same selected dependency closure for a preview’s import map, copy list and page
tags. [Manifest selection](../../../src/kpress/format/render.py) ·
[Package resolution](../../../src/kpress/format/assets.py)

| Asset mode or policy | Behavior (as implemented in v0.4.0) |
| --- | --- |
| `auto` | Resolve only assets the document uses. A device adds `modules/devices/devices.css`, plus `device-icons.css` when one of its devices has an icon. Preview assets attach only where an eligible link has a matching local payload. |
| `all` | Keep the existing full base package selection, which still promises the complete core reader closure. Add module assets only on positive documents. |
| `none` | Emit no packaged assets. The static HTML keeps its label, body and native links. The host may supply its own presentation. |

Asset *modes* differ by entry point, and the matrix is not one list:

| Surface | Modes it supports | Module assets |
| --- | --- | --- |
| Site builder (`kpress build`) | `linked`, `hashed` (the publisher rejects `inline`) | Materialized once into the site’s asset tree; referenced only by consuming pages. Hashed module scripts get import-map entries for their own files and the core modules they import. |
| Dynamic host (`render_fragment`, `render_view`) | `hosted` | Same per-page manifest; the host serves the package static root. |
| Single document (`render_page`, `kpress export`) | `linked`, `inline` | Inline mode inlines module CSS like core CSS. Device icons are data URIs, so an inline page with devices is complete offline. |

Offline completeness is narrower than “inline”: KaTeX stays linked in every mode, and an
interactive preview’s ES modules are inlined without an import map, so their relative
imports do not resolve offline.
A single-file page therefore keeps static entries and native links as its definitions
fallback; `kpr-xsog` tracks verified offline publishing.

The publisher may copy optional assets into a mixed site once even if only one document
needs them. An unrelated page may not preload, request, reference, or inline them.
Do not introduce a second cleanup mechanism.
Verify stale owned output against the publisher’s existing rebuild and cleanup policy.
[Publish build](../../../src/kpress/publish/build.py)

## Evidence and Sources

Ojoshe supplies examples of devices with glyph, GitHub and Obsidian source spellings.
Its guide separates the purpose of a device from its decoration.
Use its worked examples and gallery when deciding which render primitive can serve more
than one host. The device vocabulary stays host-owned.
[Ojoshe authoring guide](https://github.com/jlevy/ojoshe/blob/main/docs/project/structural-devices.md)
· [Ojoshe gallery](https://ojoshe.com/devices/)

Squares supplies a publication design reference for typography, navigation and print.
Paper 1 also demonstrates labels such as **Worked example**, **Notation**, and **What
this shows**, with ordinary Markdown and print fallback.
Neither example by itself establishes reuse for an interactive behavior.
[Squares Part I](https://squaremath.org/papers/n11-lower-bounds-explainer.html) ·
[Ultimate Explainer plan](https://github.com/jlevy/thinking/pull/9)

Use fresh fixtures and implementation.
Before copying code, CSS or icon bytes, verify the source license for those exact files
and preserve notices.
KPress’s notice already records the license terms of its bundled icons.
Inspect that inventory before proposing more.
[KPress notices](../../../NOTICE.md)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
