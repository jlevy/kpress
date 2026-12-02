---
title: Source-Backed KPress Explainer
description: A documentation homepage that assembles the current designs and runnable examples.
---
# Source-Backed KPress Explainer

## Outcome

Give new readers one homepage that explains what KPress does, when to use it, and how a
document looks and behaves.
Demonstrate core Markdown, structural devices, and definitions.
Offer the reading edition, its Markdown and HTML, the site YAML, and the glossary JSON.

## Design and Provenance

Squares supplies the calm text measure, serif prose, sans controls, accent, and joined
navigation. Thinking’s homotopical encryption explainer applies those choices to a real
publication, with a centered title and distinct format actions.
Ultimate Explainer generalizes the workflow for source-backed reading editions.
Its relevant release branch is `claude/ue-release` at `e9b2fa5`
([PR #5](https://github.com/jlevy/ultimate-explainer/pull/5)). The newer
[PR #7](https://github.com/jlevy/ultimate-explainer/pull/7) changes test performance.
The attic checkout pins the release branch for design reference.

Use the flat reading page, centered title at the Squares type scale, and continuous
serif prose. Use the built-in contents rail or drawer for in-page navigation and the
Squares joined strip for format pages.
Show selection with a tint, hover with the accent, and keyboard focus with an outline.
Reuse KPress theme tokens, the source renderer, and print behavior.
[Suggested Publication Design](../../../design-publication-system.md)

## Source and Reference Map

| Section | Maintained explanation | Live example and references |
| --- | --- | --- |
| KPress core | Purpose and data model lifecycle from the architecture design | Plain Markdown with a table, list, code, and footnote. Link the quickstart, architecture, publishing runbook, host integration, and publication design. |
| Structural devices | Opening paragraph of the package-local design | Nested callout, visible labels, fold, custom kind, inline device, and icon gallery. Link the module design and block language. |
| Definitions | Opening paragraph of the package-local design | Checked glossary, local and cross-page term links, and a combined example. Link the module design and composition guide. |

Assemble the pieces at build time.
Select by heading or paragraph boundaries and report a missing or ambiguous excerpt with
its source and heading.
Render the assembled Markdown in one pass so IDs, footnotes, diagnostics, and module
assets belong to the same document.
Keep updates to the linked docs focused on navigation, clear scope, and standard
Markdown. Preserve the module syntax in the live examples.

## Delivery and Acceptance

1. Deliver document assembly and exact source views in KPress PR #98.
2. Put the publication design, curated reference links, and homepage build in a separate
   layer above #98. Use `index.html` at the static root and retain the original fixture
   routes and teaching fragments together under `samples/`.
3. Verify source fidelity, exact linked references, no unexpected module assets,
   project-subpath navigation, and the sample teaching links.
   Check the chooser’s keyboard focus, hover state, small viewport, and script-free
   behavior.
4. Open the revised homepage in the default browser.
   Build the same output in CI and upload it for review.
   The static bundle includes `.nojekyll` and relative URLs for GitHub Pages.
   Publishing can be enabled after review in a separate workflow.

Epic `kpr-xlsf` tracks assembly (`kpr-8ald`), verification (`kpr-n57r`), the suggested
design and reference links (`kpr-fj2i`), and the homepage (`kpr-k4uq`). Revisit a shared
shell or chooser API when a host exercises the same contract (`kpr-ev9n`).

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
