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
Package the site for review with the same workflow used for GitHub Pages deployment.
Release the public site on demand from `main` after review.

## Documentation Map

| Navigation | Canonical source | Related pages |
| --- | --- | --- |
| Overview | [README](../../../../README.md) | Core principles, installation, CLI and typed API examples, and the documentation index |
| Features | [KPress Features](../../../kpress-features.md) | Authoring syntax and expandable samples for Markdown, reading and print, code, math, Mermaid, devices, definitions, and extensions |
| Design | [KPress Design](../../../kpress-design.md) | Shared [block language](../../../kpress-design.md#block-language), publication design, host integration, and static publishing |

The build reads the complete files and renders authored headings, links, and examples.
It resolves repository links to mounted pages when available and leaves other repository
destinations on GitHub.
Sample pages use the actual module configuration, including the glossary and previews.
Features links to the individual module designs and the maintained samples.
Use ordinary standalone Markdown links in the guide.
The publication displays each sample in a disclosure with a same-origin preview and a
link to the full document.
Each preview uses the same renderer and source as the full sample, and has its own
document scope for headings, footnotes, and behaviors.
The Mermaid preview pairs the actual source figure with a static drawing rendered using
the locked Mermaid version, keeping the site deployable with its current Python build.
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
Place the PDF action, GitHub link, and contrast control together in the site header,
using Squares’ navigation row as the reference.
Let the group wrap at narrow widths and scroll away with the header.
Center the rounded format chooser below each document title and leave the contents rail
unframed. Use the shared sans navigation for sample links.
Size primary links, sample links, and format choices to their text.
Use the system sans face for primary tabs, page titles, and format choices so a late
reading font cannot move the controls.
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

## Review Order

Native GitHub stack #100 is ordered from the target branch toward the current review
build. The stack guide on [PR #105](https://github.com/jlevy/kpress/pull/105) points to
the final Pages artifact and gives a walkthrough of all eight layers.

| Pull request | Review scope |
| --- | --- |
| [#96](https://github.com/jlevy/kpress/pull/96) | Module design, adoption evidence, and graduation criteria |
| [#97](https://github.com/jlevy/kpress/pull/97) | Structural and iconic devices, disclosure, and runnable samples |
| [#98](https://github.com/jlevy/kpress/pull/98) | Checked definitions, native term links, previews, the shared block language, and combined samples |
| [#101](https://github.com/jlevy/kpress/pull/101) | Source-backed documentation site, three reading and inspection views, and the math sample |
| [#102](https://github.com/jlevy/kpress/pull/102) | Pinned Flowmark formatter and Markdown rendering compatibility |
| [#103](https://github.com/jlevy/kpress/pull/103) | Publication controls, theme roles, contents, code copy, and footnotes |
| [#104](https://github.com/jlevy/kpress/pull/104) | Pages archive and manual deployment workflow |
| [#105](https://github.com/jlevy/kpress/pull/105) | First paint, shared asset caching, and review archive preview |
| [#106](https://github.com/jlevy/kpress/pull/106) | Opaque startup canvas and print defaults for standalone pages and the reference wrapper |
| [#107](https://github.com/jlevy/kpress/pull/107) | Matched startup palette, stable navigation geometry, and font loading |

## Acceptance Checks

1. Verify that every mounted doc has a reading edition and two highlighted source views.
   Compare the displayed text to the original files and the corresponding rendered HTML.
2. Check the wide page geometry, narrow navigation, keyboard focus and hover, and
   script-free access to the source views.
   Check that long source lines wrap within the measure and that document icons stay
   with their link text.
   Try the real device fold, definition preview, and aligned display math at a GitHub
   Pages-shaped project subpath.
   Review the first frame, cache reuse, and navigation filmstrip using the
   [publication rendering review](../../../design-publication-system.md#rendering-review).
   Use the cache-aware server for an unpacked Pages artifact.
   In hosted browser CI, hold the site stylesheet and TOC script independently on Design
   and check the first styled frame and initial outline.
   Hold the regular serif font and compare opening paragraph height before and after
   release. Check warm stylesheet and font reuse after navigating to Design.
   Hold the palette on the incoming page with a saved theme opposite the OS preference.
   Verify the startup canvas and print layout in the static and wrapped examples, and
   check pagination in the default PDF export.
   Follow
   [Web Page Startup and Print](../../../kpress-operations-and-host-integration.md#web-page-startup-and-print).
   Compare the positions of the tabs and format chooser across a cold reading page, a
   warm destination, and its source view.
   Hold the reader font on the first page.
   Compare the early and final canvas colors in both schemes.
3. Open the homepage in the default browser.
   Build the Pages artifact from the same entry point and verify it at the `/kpress/`
   project subpath. Review the Pages workflow in its own layer above the publication
   controls. Expect the deploy job to be skipped on the PR. The
   [publication procedure](../../../../examples/modules/README.md#publish-to-github-pages)
   covers enabling the source and dispatching the public deployment from `main` after
   the stack lands.
4. Format all maintained examples with the pinned Flowmark reference implementation.
   The lint gate compares KPress output before and after formatting a document with a
   quoted device, a glossary, a core container, math, and a footnote.

Epic `kpr-xlsf` tracks assembly (`kpr-8ald`), verification (`kpr-n57r`), publication
design and navigation (`kpr-fj2i`), first paint and asset delivery (`kpr-hl71`), and the
homepage (`kpr-k4uq`). Bead `kpr-3pof` links the stack review and its findings.
Bead `kpr-d5q9` tracks the startup canvas and print defaults.
Formatter compatibility is tracked in `kpr-w9i7`. Follow-ups cover upstream document
organization (`kpr-db5f`), basic metadata presentation (`kpr-fvrm`), and a possible
shared chooser (`kpr-ev9n`).

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
