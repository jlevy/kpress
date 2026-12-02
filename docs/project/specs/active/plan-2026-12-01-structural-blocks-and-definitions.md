---
title: Structural Devices and Definitions Delivery
description: Delivery plan, predecessor capability mapping, interoperability decisions, and verification for composable KPress modules.
---
# Structural Devices and Definitions Delivery

**Status:** Approved direction.
Replace the alpha modules’ colon containers with a shared paired-tag grammar and verify
the migration on both adopters.

## Outcome

KPress owns one source language for module blocks.
Authors and adapters write a paired `<k-block>` with a `kind` attribute.
Devices provide labels, decorative icons, and disclosure.
Definitions provide checked records, glossary inclusion, stable term links, and optional
previews. Enable either module independently or compose both in one document.
Reserve the `k-*` namespace for future language specs.

The [KPress design](../../../kpress-design.md) describes the platform and public
boundaries. The [module design](../../../modules/README.md) describes composition and
ownership. The [language spec](../../../kpress-block-language.md) governs shared source
syntax. The package-local designs own
[devices](../../../../src/kpress/devices/design-devices-module.md) and
[definitions](../../../../src/kpress/definitions/design-definitions-module.md).
The [research inventory](../../research/README.md) pins the predecessor decisions.

## Scope and Ownership

- Replace `::: device`, `::: glossary`, `::: term`, and the inline `[text]{device=kind}`
  form in the alpha modules.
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

## Delivery and Fixtures

1. **Specify and implement the shared grammar.** Update the higher-level KPress design,
   the module design and the two package-local references.
   Recognize paired markers within a single Markdown container.
   Parse code, comments, and other raw HTML through their usual rules.
   Keep ownership and token machinery internal and migrate the public adapter examples
   and release notes together.
2. **Exercise the advertised entry points.** The
   [example project](../../../../examples/modules/README.md) has a plain document with
   headings, links and footnotes, a devices page, an icon gallery, a definitions page,
   and a combined page.
   The combined page puts definition links inside a device, uses both modules in nested
   content, and retains ordinary Markdown footnotes.
   Cover single-module settings and both orders of Python composition.
3. **Validate real adopters and publish the evidence.** Update Ojoshe’s adapter and
   Thinking’s reading-edition generator and templates.
   Run their integration checks against the exact KPress pin.
   Compare rendered IDs and destinations, regenerate the reading editions and
   standalone/PDF artifacts, and preserve source compatibility where the host keeps a
   GitHub-readable edition.
   Record any difference in the owning design and in the guided review.

The formal review order is [#96 design](https://github.com/jlevy/kpress/pull/96),
[#97 devices](https://github.com/jlevy/kpress/pull/97) and
[#98 definitions and integration](https://github.com/jlevy/kpress/pull/98). The
whole-stack guide lives on #98. Tracking epic `kpr-dutr` covers the delivery.

## Graduation to the Core Contract

The alpha needs static fallbacks, document trust policy, equal output on unused pages,
and verified adopter upgrades.
A specific capability graduates after independent adopters exercise it, its source and
output behavior are pinned, and outstanding editorial or interaction choices are
explicit. Use real browser, print and cold-cache verification for the surfaces they
affect. Record exact revisions, fixtures, observed results and the owner of any deferred
behavior.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
