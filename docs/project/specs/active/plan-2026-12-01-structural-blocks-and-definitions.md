---
title: Structural Devices and Definitions Delivery
description: Review, adopter evidence, and graduation criteria for two opt-in KPress modules.
---
# Structural Devices and Definitions Delivery

The 0.4.0 stack introduces two opt-in alpha modules.
Devices give callouts and other labeled passages a shared visual and accessibility
contract. Definitions let hosts validate technical term records, publish stable glossary
destinations, and reuse their short definitions in previews.
Hosts can adopt either module independently.

The maintained designs own the syntax, rendering, and integration contracts.
See [Structural Devices Design](../../../modules/design-devices-module.md) and
[Definitions Design](../../../modules/design-definitions-module.md).

## Design Research

The [research inventory](../../research/README.md) preserves the predecessor evidence
and traces each current decision.
Holloway and K Guide established the editorial conventions.
Ojoshe chose the paired `<k-block kind="…">` form and tested real source profiles before
KPress’s alpha reused its original colon-fence parser.
The reading edition developed a separate, glossary-first path with explicit links and
touch preview. See
[device format research](../../research/research-2026-12-01-device-formats-and-portability.md)
and
[definition format research](../../research/research-2026-12-01-definition-formats-and-previews.md).

## Delivery Order

| Layer | Scope | Review |
| --- | --- | --- |
| Design | Module boundaries, authoring semantics, adoption evidence, and graduation criteria | [#96](https://github.com/jlevy/kpress/pull/96) |
| Devices | Per-render parser seam, page-scoped assets, block and inline devices, decorative icons, and native folds | [#97](https://github.com/jlevy/kpress/pull/97) |
| Definitions | Checked JSON and CLI, stable entry anchors, native term links, optional accessible previews | [#98](https://github.com/jlevy/kpress/pull/98) |

Tracking epic `kpr-dutr` covers the stack.
The core API admits configured modules via `RenderOptions.modules` and YAML
`format.modules`. Each module owns a separate alpha contract.
The parser records actual usage and the publisher selects assets from those facts.
Static markup uses the document’s trust policy.
Script-free HTML and print keep the complete device bodies and glossary entries.

## Acceptance Evidence

| Risk | Evidence recorded for the alpha | Remaining checks |
| --- | --- | --- |
| Wrong device meaning or lost structure | KPress fixtures cover literal lookalikes, nested blocks, IDs, titles, attributed spans, and sanitized host attributes. The public gallery integration exercised strict GitHub, portable, and Obsidian mappings, aliases, metadata, anchors, and nested list and quote content. | Run the gallery against the exact delivery commit. Verify native folds and inline devices before retiring the matching host code. |
| Icon, theme, or disclosure regressions | KPress tests pin generated icon CSS and the public catalog. Browserless tests cover fold state, accessibility attributes, and cleanup. Gallery checks exercised light and dark styling, wrapping at 360 px, click and Enter on its fold control, and expanded print and script-free content. | Check native forced colors, narrow titles and icons, nested disclosure, and print or PDF output on the final pin. The earlier gallery run used its host fold control. |
| Invalid records or broken destinations | Loader and checker fixtures cover shape, URL rules, cross-references, and Markdown emphasis. Render fixtures cover anchor reservation, local and cross-page links, collisions, and asset modes. The adopter builds reported clean diagnostics and verified emitted term destinations. | Check independently assembled fragments and deployed subpaths when applicable. Inspect actual PDF link destinations as well as print text. |
| Preview focus or navigation | Browserless tests exercise hover, keyboard focus, Escape, outside click, two roots, teardown and rebind, and preview-only math. The reading editions reported hover, Tab, Escape and link landing in Chromium, WebKit, and Firefox on their earlier pin. | Recheck the exact delivery commit and include reverse Tab, nearby footnotes, native touch navigation, and the accent and layout at narrow widths. |
| Assets on unused pages | KPress compares byte-identical HTML and manifests with modules enabled and unused, and checks conditional assets and hashed import maps in mixed sites. The gallery reported that only consuming pages loaded module assets. | Measure cold-cache requests and transferred bytes with identical settings, including after removing the last use and on a page with core tooltips. |

The static publisher uses linked or hashed assets.
Single-document output can inline its assets for offline reading.
Embedded output follows the host’s asset policy.
Measure only modes the feature actually supports.
For transfer comparisons, use fresh browser contexts, the same optimization settings,
and linked resource bytes and hashes as well as HTML, manifests, import maps, preload
tags, and request URLs.

## Adopter Verification

- The [device gallery](https://ojoshe.com/devices/) verifies dialect mapping, layout,
  anchors, native fallbacks, and conditional device assets.
  The Ojoshe device glossary adoption also checks the definitions path from JSON to term
  destination.
- The [reading editions](https://github.com/jlevy/thinking/pull/15) exercise a separate
  source adapter, 93 published glossary IDs, linked previews, generated Markdown, PDF,
  and script-free editions.
  Compare unchanged IDs and glossary wording independently of renderer and PDF byte
  changes.

Verify each adopter at the exact pinned commit.
A rollback restores the previous renderer pin and its matching adapter while preserving
the source records and the reader-facing URLs.

## Graduation to the Core Contract

An alpha release requires static fallbacks, the existing trust boundary, and zero added
output on pages that leave a module unused.
Graduation adds evidence for each surface independently.
A callout dialect adapter demonstrates device rendering.
An anonymous definition block offers no test of a registry or linked preview.

- Confirm two independently maintained integrations of the same API or reader task.
  For the checker, keep two representative normalized inputs with expected findings.
  For previews, include the native destination and keyboard interaction in each host.
- Complete the browser, print, and cold-cache checks above.
  Keep the exact revision, fixture, and observed result for each check.
- Compare the old paired-tag device representation with a typed adapter input on the
  same cross-format corpus.
  Require stable IDs, literal fallback, metadata fidelity and rendering parity before
  promising lossless migration.
  Include raw GitHub Markdown as a distinct artifact when claiming portability.
- Verify a source-first defining passage and a glossary-first record set against the
  same checker, stable anchors, and native Markdown links.
  Resolve the editorial differences in alias punctuation and linked bold terms before
  pinning their grammar.
- Compare the pilot touch panel and a separate preview control against native touch
  navigation on adopter pages.
  Test first tap, dismissal, Back, and focus order.
- Pin the stable names and behavior in `kpress.contract` when the design graduates.
  Update the public tests, documentation, and affected consumers together.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
