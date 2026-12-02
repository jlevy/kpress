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

Use the Squares joined strip for document navigation, with a tinted selection and
`aria-current` for the selected destination.
Use equal side tracks at wide widths to center the article under the tabs while the
KPress contents rail stays to its left.
Use the native drawer at narrow widths.
Right-align the format chooser with the reading column.
Use a joined control with rounded outer ends and one green-tinted selection.
Give the chooser and the document tabs a visible keyboard focus ring.
Let the toolbar wrap around whole controls.

Use the Lucide document icon for inline links resolved to a mounted document.
Keep it with the first word of the link while the rest of the label wraps normally.
Document and format navigation already name their role as a group and use text labels.

Offer only the formats the page can actually provide.
Show the literal Markdown and HTML with syntax highlighting and a simple file name for
context. Give source a maximum measure of about 100 monospace characters.
Wrap longer lines visually so selecting and copying still gives the original text.
Use a contrast glyph for the theme control.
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
[KPress Block Language](kpress-design.md#block-language)

## Design Sources

The [explainer stylesheet](../examples/modules/explainer.css) loads after KPress’s
reader CSS on the documentation site.
It carries the title, section, and tab roles from the source stylesheets below.
A direct build of the sample site uses the base KPress styles.
Browser tests cover the wide geometry, narrow layout, and controls.

- Squares defines the serif and sans roles, centered sheet, accent, and joined
  navigation geometry.
  [Squares design system](https://github.com/jlevy/squares/blob/c5775bae40085f67f4c30f8916b0d6e998c304ab/packing/devtools/templates/paper-design.md)
- Thinking applies those roles to a real KPress publication, with a narrower measure,
  source actions, tinted reading tabs, and print guidance.
  [Paper 1 publication design](https://github.com/jlevy/thinking/blob/d64afb04c9b19d17dd9a7bb9a98b93c99688c2c0/explorations/homotopical-encryption/design-system.md)
- Metabrowser keeps file information secondary to the source text and applies a
  consistent syntax role across formats and themes.
  Its joined chooser and character-based reading measure inform the publication chrome.
  [Choosing Among Values](https://github.com/jlevy/metabrowser/blob/0047ed0abd7037421d2295b3165a7b24de5b912f/docs/design-system.md#choosing-among-values)
  [Metabrowser source view styles](https://github.com/jlevy/metabrowser/blob/0047ed0abd7037421d2295b3165a7b24de5b912f/src/metabrowser/static/styles.css)
- Ultimate Explainer packages the publication pattern into a repeatable process for
  producing reading editions, source views, and related materials.
  [Ultimate Explainer publication profile](https://github.com/jlevy/ultimate-explainer/blob/e9b2fa510e8067a2b01fdf963549956ce87d5c71/skills/ultimate-explainer/references/publication-profile.md)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
