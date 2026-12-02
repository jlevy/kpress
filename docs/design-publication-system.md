# Suggested Publication Design

Use this design for a documentation homepage, long explainer, or reading edition built
with KPress. The [KPress explainer](../examples/modules/README.md) implements the core
pattern.
Hosts choose whether to adopt it and control their own navigation, branding, and
publication routes.

## Structure and Typography

Lead with a centered title and open in the same serif prose used for the rest of the
article. Follow the Squares scale for a short title at 1.5 times the publication sans
base, which is 19/18 of the prose base.
Use italic serif for major sections and the KPress sans face for navigation, captions,
and controls. Keep subsections and anchors in Markdown.
Use a centered 35 em text column on a flat page (`RenderOptions(content_card=False)`).
Let the column and controls reflow on phones.

Use KPress fonts, theme roles, and print styles as the foundation.
Derive borders and surface tints from the page color and a single accent.
Verify text contrast in light, dark, and forced-color modes.
Give status, callouts, and definition links a textual cue where color alone would carry
meaning.

## Navigation and Formats

Use the Squares joined strip for alternate pages, with a tinted selection and
`aria-current="page"`. Use the KPress contents rail or drawer for in-page sections.
Keep hover styling and a visible keyboard focus ring on the format links.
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

The [explainer stylesheet](../examples/modules/explainer.css) loads after KPress’s
reader CSS on the homepage and source pages.
It carries the title, section, and tab roles from the source stylesheets below.
The fixture pages use the base KPress styles.
Browser tests exercise the typography, narrow layout, and format controls.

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
