---
title: Structural Devices and Definitions Delivery
description: Delivery plan, predecessor capability mapping, interoperability decisions, and verification for composable KPress modules.
---
# Structural Devices and Definitions Delivery

The paired-tag alpha is implemented and verified on KPress and both adopter PRs.
The stack is open for review.
This plan records the verified baseline and the work remaining before stabilizing
individual module surfaces.

## Outcome

KPress owns one source language for module blocks.
Authors and adapters write a paired `<k-block>` with a `kind` attribute.
Devices provide labels, decorative icons, and disclosure.
Definitions provide checked records, glossary inclusion, stable term links, and optional
previews. Enable either module independently or compose both in one document.
Reserve the `k-*` namespace for future language specs.

The [KPress design](../../../kpress-design.md) describes the platform and public
boundaries. The [module design](../../../modules/README.md) describes composition and
ownership. The [language spec](../../../kpress-design.md#block-language) governs shared
source syntax. The package-local designs own
[devices](../../../../src/kpress/devices/design-devices-module.md) and
[definitions](../../../../src/kpress/definitions/design-definitions-module.md).
The [research inventory](../../research/README.md) pins the predecessor decisions.

## Scope and Ownership

- Paired `<k-block>` tags replace `::: device`, `::: glossary`, `::: term`, and the
  inline `[text]{device=kind}` form in the alpha modules.
  Existing core containers such as tabs remain part of the core Markdown contract.
  Any migration of those names belongs to a separate core design.
- Hosts keep their glyphs, strict GitHub and portable callout profiles, Obsidian
  conventions, source locations, and publication policy.
  Adapters emit the same paired-tag language as direct KPress authors.
- KPress turns device source into standard HTML with a visible kind and makes the block
  representation available to adapters.
  KPress owns safe markup generation, page-scoped assets, and progressive enhancement.
- Definitions keep their checked record interface and native term destinations.
  A host can normalize its own schema.
  A source-first extraction adapter and a portable Markdown export are distinct
  capabilities. They can use the same records and checker.
- Keep reader-facing routes and existing IDs through the migration.
  The rollback unit is the renderer pin and the host adapter or templates that target
  it.

## Capability and Decision Map

Compare reader and editor outcomes with the Ojoshe catalog, K Guide editorial rules, and
both Thinking reading editions.
Preserve their important capabilities and record the chosen owner or intentional
variation for each.

| Predecessor capability | KPress design decision | Acceptance evidence |
| --- | --- | --- |
| Glyphs, GitHub alerts, portable and Obsidian callouts | Retain explicit host profiles. GitHub `CAUTION` and Obsidian `caution` can resolve to different kinds. Readers of raw GitHub Markdown can use native alerts. | Reuse predecessor profiles and golden examples, including unsupported forms that stay literal. |
| Shared `<k-block kind>`, block and inline rendering | Adopt the paired tag for both. A standalone pair wraps Markdown blocks. A pair within a paragraph wraps inline Markdown. | Exercise list items, nested blocks, empty inclusions, ordinary HTML, and unmatched markers. Confirm old module syntax does not activate assets. |
| Titles, kind labels, anchors, classes and metadata | Keep the source identifier in host data. Give kind, title, anchor and fold separate fields. Decode HTML character references once and escape generated HTML. KPress labels remain visible and its data attributes are reserved. | Verify titles with links and emphasis, stable authored IDs, metadata with quotes, braces, slashes and line breaks, duplicate attributes, and server output. |
| Obsidian folds, nesting, title-only callouts and unknown types | Render fold state with a native button when the title can be a button. Keep full content visible in print and without scripts. Keep unknown-type fallback and nesting policy with the source adapter. | Verify initial state, keyboard and fragment landings, an interactive title, title-only and nested folds, and literal fallback beyond the adapter’s limits. |
| Icon and tone catalog, custom kinds and theme | Keep the written kind, opt-in Lucide masks and host vocabulary. Use semantic HTML for output. Hosts can explicitly admit their own raw, uncataloged control kinds. The host decides whether unpublished content enters the render. | Check distinct mapped icons, light/dark and forced colors, host controls, narrow layouts, and unchanged pages that leave modules unused. |
| Ojoshe anonymous definition blocks and K Guide defining passages | Anonymous blocks can use a presentation kind. A registered term requires an authored identity. A future source-first adapter must retain stable IDs and editor locations. | Exercise an anonymous note separately from a source-identifiable term. Use editorial examples before extending the checker. |
| Thinking checked glossary, related terms, citations, notation and teaching links | Retain one normalized versioned record and stable heading IDs. The glossary and term tags place that data. Keep explicit occurrence links and a readable Markdown twin for portable publication. | Build checked JSON and the Thinking host schema. Verify paired glossary and term placements, every destination and all existing adopter IDs. |
| K Guide alias punctuation and linked joint definitions | The alpha check and its current restrictions are documented. The stable formal profile needs a deliberate choice about multiple aliases, linked bold terms and separate identities for jointly defined forms. | Test the original examples and existing accepted records before changing the checker. |
| Point-of-reading preview and the Thinking touch panel | Keep hover/focus enhancement and native click, Enter and touch navigation in the alpha. Compare a separate named control and the earlier bottom panel before stabilizing touch behavior. | Exercise focus, Escape, tabs, two bound article roots, nearby footnotes, repeated terms, Back and native mobile destinations. |
| Standalone, print, offline, and stable routes | Keep complete static device and entry content and native links. Load browser assets from actual use. | Compare original IDs, site links, import maps, print and script-free output, PDF destinations and cold-cache transfer. |

## Verified Alpha

The shared parser recognizes paired markers within their Markdown container.
A module claims its own kinds.
Unpaired source goes through normal Markdown and HTML handling.
The 32-level bound protects definitions expansion.
Ordinary HTML processing can normalize line endings in metadata.

The [example project](../../../../examples/modules/README.md) has a plain document with
footnotes, a devices page, an icon gallery, a glossary, and a combined page.
The combined page nests a term block and a folded device inside a worked example.
The tests cover either module alone, both module orders, and asset selection on the
plain and combined pages.

| Surface | Verified revision and evidence |
| --- | --- |
| KPress | Six CI jobs passed on runtime `1e7de36`. The browser suite ran the published demo in Chromium, Firefox and WebKit and reported 86 passes and one expected failure. [CI run](https://github.com/jlevy/kpress/actions/runs/46827099031) |
| Ojoshe | PR #14 at `97f6a4d` ran all four jobs on that pin. The site verified 1,099 same-origin links and assets, 20 glossary destinations, and zero module diagnostics. It uses KPress for block and inline callouts and deliberately retains its host fold controller and admitted control kinds. [Ojoshe PR](https://github.com/jlevy/ojoshe/pull/14) · [CI run](https://github.com/jlevy/ojoshe/actions/runs/46828487807) |
| Thinking | PR #15 at `c2846d0` rebuilt both web editions, PDFs and standalone copies on the same pin. The checks preserved every existing HTML ID and verified 53 and 14 unique glossary destinations for the two papers. The tracked Markdown still uses ordinary glossary links. [Thinking PR](https://github.com/jlevy/thinking/pull/15) · [Rebuild run](https://github.com/jlevy/thinking/actions/runs/46827252620) |

The formal review order is [#96 design](https://github.com/jlevy/kpress/pull/96),
[#97 devices](https://github.com/jlevy/kpress/pull/97) and
[#98 definitions and integration](https://github.com/jlevy/kpress/pull/98). The
whole-stack guide lives on #98. Epic `kpr-dutr` tracks the delivery.
Bead `kpr-0yuf` records the implemented migration and `kpr-83lv` records the settled
alpha decisions.

## Implementation Queue and Review Decisions

Working directions below let implementation proceed.
The named review points describe the evidence needed before committing to a stable
public behavior.

| Work | Working direction and review point | Bead |
| --- | --- | --- |
| Formal definition grammar | Follow K Guide punctuation for multiple aliases. Test linked bold forms against visible-text matching and link validation. Compare existing version-1 records before choosing the migration policy. Keep addressable IDs explicit for jointly defined terms. | `kpr-ygl0` |
| Source-first definitions | Prototype host extraction from marked passages into the same checked records. Require authored IDs, editor-facing locations and duplicate detection. Review conflicting records and jointly defined forms before naming a stable adapter API. Keep occurrence links explicit. | `kpr-h9uq` |
| Portable Markdown | Derive a GitHub-readable glossary from the same records, with ordinary links and stable destinations. Test duplicate headings and explicit anchors against the existing Thinking export before choosing the public API. | `kpr-d3os` |
| Touch previews | Preserve a single-tap native destination by default. Prototype a separate named preview control and compare it with the Thinking bottom panel and direct navigation. Review real touch, focus order, zoom, dismissal, repeated terms and Back. | `kpr-4v0c` |
| Native folds in Ojoshe | Compare native `fold=` against the existing host controller on the same gallery corpus. Retire the host code after verifying initial state, authored anchors, narrow layout, keyboard interaction, nested and linked titles, print and script-free behavior. | `kpr-nv7v` |
| Labels and qualifiers | Preserve safe text and renderer-owned formatting. Collect a second real example before exposing templates or a new versioned record field. | `kpr-pueo` |
| Build diagnostics | Keep the existing page diagnostics and aggregate them by route, source and severity in build reports and manifests. Review sanitizer-warning treatment and verify unchanged build success and exit behavior. | `kpr-69ba` |
| Accessibility, forced colors and print | Check labels and icon distinguishability, real assistive technology, adjacent footnotes, narrow widths, print pagination, and actual PDF link destinations. A generated PDF establishes that export ran. | `kpr-o38k` |
| Cold-cache transfers | Compare disabled, enabled-but-unused and consuming pages with identical optimization settings. Record exact bytes, requests, manifests, preloads and import maps. Recheck after removing the last use and beside core tooltips. | `kpr-43zp` |

Start the editor fixtures, source extraction prototype, portable export, diagnostics,
and the runtime experiments in parallel where they have independent inputs.
Apply the new editorial rules to adopter content after reviewing the fixture diff.
Keep the native-fold work tied to the verified paired-tag baseline and add its gallery
results before retiring the Ojoshe controller.

## Graduation to the Core Contract

Track promotion in `kpr-pnnb`. Evaluate the source grammar, device rendering, record
checker, native navigation and previews by surface.
Require independent adopter evidence for that surface, exact tested revisions, stable
names, and a documented migration path.
Use the browser, print and transfer evidence where it bears on the contract.
Optional authoring workflows and interaction experiments can advance at their own pace
while the verified alpha remains opt-in.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
