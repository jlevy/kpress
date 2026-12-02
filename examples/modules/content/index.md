---
title: Structural Devices
---
# Structural Devices

[Iconic devices](icons.html) · [Glossary](glossary.html) · [Plain Markdown](plain.html)

This page shows how a passage’s role, title, and body fit together.
The examples use KPress’s native Markdown syntax and include the full body in the page
HTML.

The same site defines a [cache key](term:cache-key) once and links to the published
entry from a worked example.

{#worked-example data-example=calculation}

:::: device worked-example Choose a cache key before storing a rendered page

Include the schema version and the locale.
Otherwise two requests can share a key even when they produce different output.

::: device pitfall Reusing a key across locales

Keep the locale in both the lookup and write paths.

:::

::::

{#closed-note}

::: device note- A longer title that wraps on narrow screens while the icon stays on the
first line

This detail is visible with scripts disabled and in print.

:::

::: device context

This site adds a neutral context kind with a text label and no icon.

:::

- [Check the cache before reading the record.]{device=tip}
- Keep the release version in the key.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
