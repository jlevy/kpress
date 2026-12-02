---
title: Plain Markdown
---
# Plain Markdown

[Structural devices](index.html) · [Glossary](glossary.html) ·
[Combined example](combined.html)

A project can publish headings, footnotes, lists, tables, and code with the ordinary
Markdown renderer.
A site may enable modules for its other pages and leave this page as a
plain document.

## Publication Checklist

1. Give every section a stable, descriptive heading.
2. Cite a source at the point where the text depends on it.[^citation]
3. Review the page and the printed copy.

| Artifact | What to check |
| --- | --- |
| Web page | Headings and links |
| Print | Complete body and notes |

This code example shows source syntax without activating a module.

```markdown
<k-block kind="note">

This example remains code.

</k-block>
```

[^citation]: A footnote is part of the base Markdown renderer.
    Its back link returns to the citation in this section.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
