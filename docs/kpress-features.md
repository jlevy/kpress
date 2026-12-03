# KPress Features

Write a document in Markdown, then add the reading and publishing features it needs.
Open a full sample and choose **Source** for its Markdown or **HTML** for what KPress
publishes.
[KPress Design](kpress-design.md) is the technical reference for the renderer,
public API, and extension contracts.

## Markdown, Tables, and Footnotes

Use ordinary Markdown for headings, emphasis, links, lists, and blockquotes.
GitHub Flavored Markdown adds pipe tables and task lists such as `- [x] Reviewed`.
KPress gives headings shareable anchors and styles tables to fit the reading column or
scroll on narrow screens.

```markdown
## Results

Keep the **original** and the [published copy](results.html).[^review]

| Copy | Pages |
| --- | ---: |
| Original | 12 |

[^review]: Review the printed copy as well.
```

The numbered footnote opens a preview on the web and links to the full note, which links
back to its reference.
See the [Markdown reference](kpress-design.md#markdown-and-document-tree).

[Plain Markdown sample](../examples/modules/content/plain.md)

## Typography, Themes, and Layout

KPress supplies serif and sans reading styles, a monospace face for code, and a
comfortable line length.
Use the contrast control on the site to try light, dark, and system modes.
The reading-font chooser switches between serif and sans prose.

Write sections with `##` and nest subsections with `###` to give the generated table of
contents an outline.
On a wide screen it sits beside the text.
On a narrow screen it opens from a button.
Expand the outline to see every subsection or collapse it to follow the current section.

The publisher can override documented CSS properties in one host stylesheet.
For example, `:root { --kpress-host-font-size-base: 17px; }` scales the document’s type.
Use the browser’s print preview to see the paper layout, which removes reader controls,
wraps code, repeats table headers, and keeps the footnote section.

[Theme overrides](kpress-design.md#theme-overrides) ·
[Table of contents](kpress-design.md#collapsible-toc) ·
[Print and PDF](kpress-design.md#print-and-pdf)

[Reading and print sample](../examples/modules/content/presentation.md)

## Code, Math, and Diagrams

Name a language after the opening fence, for example `` ```python ``, to highlight code
in the HTML KPress builds.
On the web, readers can copy a code block with its copy control.

Write `$s(n) \ge \sqrt{n}$` for inline TeX or surround a display equation with `$$`.
KPress emits MathML and enhances the display with KaTeX when scripting is available.

[Square-packing math sample](../examples/modules/content/math.md)

Put Mermaid source in a `mermaid` fence.
KPress publishes the source inside a figure and draws it when the site supplies Mermaid.
See the
[Mermaid integration guide](kpress-operations-and-host-integration.md#mermaid-diagrams).

````markdown
```mermaid
flowchart LR
    Draft --> Review --> Publish
```
````

[Mermaid diagram sample](../examples/modules/content/diagrams.md)

## Structural and Iconic Devices

Enable the devices module to label a passage by its purpose.
A worked example can contain a pitfall, and a folded note can keep a detail close at
hand. Built-in kinds such as note, tip, and warning pair visible labels with icons.

```markdown
<k-block kind="note" title="Check the source" fold="closed">

Include the **revision** in the citation.

</k-block>
```

Use blank lines around block content so the Markdown inside renders normally.
The [block language](kpress-design.md#block-language) defines the shared syntax, and the
[Devices Module Design](../src/kpress/devices/design-devices-module.md) lists the
available kinds and their options.

[Structural devices sample](../examples/modules/content/index.md)

[Icon gallery](../examples/modules/content/icons.md)

## Definitions and Glossaries

The definitions module reads checked JSON records keyed by stable term IDs.
Write `[cache key](term:cache-key)` to link to a term.
A `<k-block kind="glossary">` block publishes the collection, and a
`<k-block kind="term" ref="cache-key">` block places one entry in the text.
When enabled, previews display the same records that supply the glossary.
See the
[Definitions Module Design](../src/kpress/definitions/design-definitions-module.md).

[Glossary sample](../examples/modules/content/glossary.md)

[Combined devices and definitions sample](../examples/modules/content/combined.md)

## Plugins and Extensions

Devices and definitions are opt-in content modules.
A site can also run a Markdown preprocessor for its own shorthand, admit custom elements
and style them with CSS, or add JavaScript against the rendered document.
The [plugin design](kpress-design.md#plugins-and-the-document-dialect) shows how those
pieces fit together.
See [module setup](modules/README.md#enabling-a-module) to enable the two packaged
modules.

- **Widgets** add controls, such as the built-in settings or document actions, or a
  site-provided minimap.
- **Behaviors** attach to existing markup.
  The built-ins include the TOC, footnote and link previews, code copying, tables, tabs,
  diagrams, and video.
- **Build extensions** can transform the document or final HTML and add optimization
  stages. See the [extension API](kpress-design.md#extension-and-injection-model).

[Widget and behavior sample](../examples/static-site/content/extensions.md)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
