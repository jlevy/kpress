---
title: Structural Devices
---
# Structural Devices

[Plain Markdown](plain.html) · [Iconic devices](icons.html) · [Glossary](glossary.html)
· [Combined example](combined.html)

A structural device labels the role of a passage.
This page uses the devices module for block, nested, collapsible and inline passages.

## Devices in Use

<k-block kind="worked-example" id="worked-example" data-example="calculation" title="Choose a cache key before storing a rendered page">

Include the schema version and the locale.
Otherwise two requests can share a key even when they produce different output.

<k-block kind="pitfall" title="Reusing a key across locales">

Keep the locale in both the lookup and write paths.

</k-block>

</k-block>

<k-block kind="note" id="closed-note" fold="closed" title="A longer title that wraps on narrow screens while the icon stays on the first line">

This detail is visible with scripts disabled and in print.

</k-block>

<k-block kind="context">

This site adds a neutral context kind with a text label and no icon.

</k-block>

- <k-block kind="tip">Check the cache before reading the record.</k-block>
- Keep the release version in the key.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
