# Suggested Publication Design

Use this design for a documentation homepage, long explainer, or reading edition built
with KPress. The [KPress explainer](../examples/modules/README.md) implements the core
pattern.
Hosts choose whether to adopt it and control their own navigation, branding, and
publication routes.

## Structure and Typography

Lead with one descriptive title, a short introduction, and a direct route into the
material. Use the KPress sans face for titles, navigation, captions, and controls.
Use serif prose for sustained reading and italic serif for major sections.
Keep subsections and their anchors in Markdown.
For a standalone reading edition, begin with a centered text column around 35 em wide
and a flat page (`RenderOptions(content_card=False)`). Let the column and controls
reflow on phones without changing the order of the content.

Use KPress fonts, theme roles, and print styles as the foundation.
Derive borders and surface tints from the page color and a single accent.
Verify text contrast in light, dark, and forced-color modes.
Give status, callouts, and definition links a textual cue where color alone would carry
meaning.

## Navigation and Formats

Use a centered, joined strip for a small set of alternate pages, with a tinted selection
and `aria-current="page"`. Keep in-page section links distinct from format links.
Give both a clear hover treatment and a visible keyboard focus ring.
Reserve text underlines for prose links when they help readers identify a destination.
Let the controls wrap into additional rows when space is limited.

Offer only the formats the page can actually provide.
Link to readable sources and any static data the examples use.
KPress’s source profile displays literal text and provides copyable code.
Use the reader’s print action for a local PDF, or link a generated PDF for a publication
with a checked print edition.
Hide screen navigation in print.
Check that the title, notes, complete disclosures, and citations survive pagination.

## Authoring

Start with standard Markdown headings, links, lists, code, and footnotes.
Keep the maintained content as the source for the reading, source, and print views.
Use KPress devices when a visible label or disclosure helps explain a passage.
Use definitions when readers repeatedly need a stable, checked glossary entry.
Both need a useful reading path without JavaScript.
[KPress Block Language](kpress-block-language.md)

## Design Sources

- Squares defines the serif and sans roles, centered sheet, accent, and joined
  navigation geometry.
  [Squares design system](https://github.com/jlevy/squares/blob/c5775bae40085f67f4c30f8916b0d6e998c304ab/packing/devtools/templates/paper-design.md)
- Thinking applies those roles to a real KPress publication, with a narrower measure,
  source actions, tinted reading tabs, and print guidance.
  [Paper 1 publication design](https://github.com/jlevy/thinking/blob/d64afb04c9b19d17dd9a7bb9a98b93c99688c2c0/explorations/homotopical-encryption/design-system.md)
- Ultimate Explainer packages the publication pattern into a repeatable process for
  producing reading editions, source views, and related materials.
  [Ultimate Explainer publication profile](https://github.com/jlevy/ultimate-explainer/blob/e9b2fa510e8067a2b01fdf963549956ce87d5c71/skills/ultimate-explainer/references/publication-profile.md)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
