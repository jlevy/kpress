---
title: Source-Backed KPress Explainer
description: A single reading edition that assembles maintained KPress documentation and runnable examples.
---
# Source-Backed KPress Explainer

## Outcome

Give a reader one concise walkthrough of KPress core, structural devices, and
definitions. Use the current documentation and fixtures as the content.
The wrapper supplies the reading order, section navigation, and a chooser for the
rendered document, its Markdown and HTML, the site YAML, and the glossary JSON.

## Design

Ultimate Explainer’s active release branch is the publication reference.
The attic checkout pins `claude/ue-release` at `e9b2fa5` from
[PR #5](https://github.com/jlevy/ultimate-explainer/pull/5).
[PR #7](https://github.com/jlevy/ultimate-explainer/pull/7) is a separate performance
branch for the acceptance suite.
Reuse the release branch’s separate reading navigation and format actions, wrapping
controls, serif reading column, and square format labels.
Use KPress theme and typography tokens, source views, copy controls, and print CSS. Keep
the navigation usable as ordinary links.
[Publication profile](https://github.com/jlevy/ultimate-explainer/blob/e9b2fa510e8067a2b01fdf963549956ce87d5c71/skills/ultimate-explainer/references/publication-profile.md)

| Section | Maintained explanation | Live material |
| --- | --- | --- |
| KPress core | Purpose in the KPress design and the site’s build configuration | Plain Markdown’s table, list, fenced code and footnote |
| Structural devices | Opening explanation in the package-local devices design | The sample’s nested callout, visible labels, fold, custom kind and inline device |
| Definitions | Opening explanation in the package-local definitions design | The combined example, checked glossary, same-page and cross-page term links, and glossary data |

Assemble the selected sections on each build.
Select by Markdown headings and paragraph boundaries so source edits appear on the next
build. A missing or ambiguous selection fails with the source path and heading.
Keep selections from different documents in one Markdown parse so IDs, footnotes, module
usage and assets belong to the assembled page.
Offer the complete maintained reference sources through links.
Preserve all original demo routes, anchors and teaching links.

The chooser uses separate KPress-rendered pages with stable links and an active state.
The Markdown view displays the exact input sent to the reading renderer.
The HTML view displays its output.
YAML and JSON display the exact example files.
Serve the demonstration locally from the example builder, and use the same source
assembly for static output.
Keep the Ultimate Explainer checkout as design provenance.
Running the KPress example uses the KPress checkout and its existing dependencies.

## Implementation and Evidence

1. Build the wrapper and add the entry point to the docs and example index.
2. Verify that the wrapper uses current source excerpts, every original example route
   resolves, no diagnostics arise, and source pages load no module assets.
3. Open the walkthrough in the default browser and inspect the chooser, native folds,
   term previews and glossary links.
   Check a narrow viewport and navigation without JavaScript.
   Leave a local preview running for review.

Epic `kpr-xlsf` tracks assembly (`kpr-8ald`), verification (`kpr-n57r`), and a possible
shared component (`kpr-ev9n`). Revisit promoting the shell or chooser into KPress’s
public API when a second consumer exercises the same contract.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
