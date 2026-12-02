---
title: KPress Documentation Site and Explainer
description: A Pages-ready reading site for the maintained KPress docs and runnable samples.
---
# KPress Documentation Site and Explainer

## Outcome

Give a new reader the KPress README as a homepage, the maintained design and language
contracts as reading views, and runnable pages that show the renderer, optional modules,
and math. Use the same Markdown files as the repository.
Show Rendered, Source, and HTML for each mounted page.
Build the same site into a static review artifact and keep deployment inactive.

## Documentation Map

| Navigation | Canonical source | Related pages |
| --- | --- | --- |
| Overview | [README](../../../../README.md) | Installation, CLI and typed API examples, and the documentation index |
| Design | [KPress Design](../../../kpress-design.md) | Shared [block language](../../../kpress-design.md#block-language), publication design, host integration, and static publishing |
| Devices | [Devices Module Design](../../../../src/kpress/devices/design-devices-module.md) | Structural devices and icons in their runnable fixtures |
| Definitions | [Definitions Module Design](../../../../src/kpress/definitions/design-definitions-module.md) | Glossary, checked definitions, and the combined example |
| Sample Docs | [Module fixtures](../../../../examples/modules/README.md) | Plain Markdown, devices, icons, glossary, combined example, and a Squares packing example with an exact bound |

The build reads the complete files and renders authored headings, links, and examples.
It resolves repository links to mounted pages when available and leaves other repository
destinations on GitHub.
Sample pages use the actual module configuration, including the glossary and previews.
The source chooser shows the original Markdown bytes or the exact rendered page HTML
using KPress’s syntax palette and the explicit Markdown and HTML lexers.
Work on the upstream documentation structure is a separate review.

## Publication Layout

Use the Squares type scale and joined navigation as adopted in Thinking’s homotopical
encryption explainer.
Center the article and the tabs on wide screens with equal side tracks and the native
KPress contents rail on the left.
Use the native contents drawer at narrow widths.
Default to the adaptive table of contents, with open entries for the current section.
The standard button switches between adaptive and fully expanded.
Hosts can also configure a fully collapsed initial outline.
Keep the same serif reading role from the opening paragraph through the body.
Use the Thinking contrast glyph for the KPress settings control.
Keep the theme and PDF controls slightly inset from the viewport edge using the host
inset tokens. Center the rounded format chooser below each document title and leave the
contents rail unframed.
Use the shared sans navigation for sample links.
Size primary links, sample links, and format choices to their text.
Use the optional navigation font to prevent a late font from reflowing the header.
Send the complete reading layout and resolve the saved theme in the generated page.
Deliver the shared publication CSS as a versioned, render-blocking stylesheet and use
Squares’ bounded navigation prerender as an enhancement.
Wrap source at a capped, character-based measure and use the document title on source
pages. Inherit the neutral KPress palette for snippets and use the reading canvas for
full-file source views.
Mark text links to mounted documents with the shared document icon and keep the mark
with the opening word when a link wraps.
Follow Metabrowser’s layout for copying code.
The code scrolls inside the frame that anchors its copy button.
Load the publication stylesheet only on the documentation site, after the KPress reader
styles. Inherit the core canvas, hover and selected fills, prose, widgets, and print.
Keep the publication’s typography, layout, navigation geometry, and icon choices in the
publication stylesheet.
Use the core accent for focus and the active contents edge.
Keep the site entry point, chrome template, and publication stylesheet together in
`examples/modules/`. Document each layer’s rules alongside the declarations.
[Suggested Publication Design](../../../design-publication-system.md)

Ultimate Explainer’s active design reference is `claude/ue-release` at `e9b2fa5`
([PR #5](https://github.com/jlevy/ultimate-explainer/pull/5)). The newer
[PR #7](https://github.com/jlevy/ultimate-explainer/pull/7) changes test performance.
The attic checkout pins the release branch.

## Delivery and Acceptance

1. Keep the original module implementation and explainer foundation in PR #98.
2. Review the current-doc site in draft PR #101 above it.
   Verify that every mounted doc has a reading edition and two highlighted source views.
   Compare the displayed text to the original files and the corresponding rendered HTML.
3. Check the wide page geometry, narrow navigation, keyboard focus and hover, and
   script-free access to the source views.
   Check that long source lines wrap within the measure and that document icons stay
   with their link text.
   Try the real device fold, definition preview, and aligned display math at a GitHub
   Pages-shaped project subpath.
   Review the first frame, cache reuse, and navigation filmstrip using the
   [publication rendering review](../../../design-publication-system.md#rendering-review).
4. Open the homepage in the default browser.
   Build the same directory with `index.html` and `.nojekyll` in CI and upload the
   static review archive.
   Enable Pages publishing separately after review.
5. Format all maintained examples with the pinned Flowmark reference implementation.
   The lint gate compares KPress output before and after formatting a document with a
   quoted device, a glossary, a core container, math, and a footnote.

Epic `kpr-xlsf` tracks assembly (`kpr-8ald`), verification (`kpr-n57r`), publication
design and navigation (`kpr-fj2i`), first paint and asset delivery (`kpr-uno6`), and the
homepage (`kpr-k4uq`). Formatter compatibility is tracked in `kpr-w9i7`. Follow-ups
cover upstream document organization (`kpr-db5f`), basic metadata presentation
(`kpr-fvrm`), and a possible shared chooser (`kpr-ev9n`).

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
