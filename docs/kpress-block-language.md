---
title: KPress Block Language
description: Source grammar and fallback rules for the paired k-block tag used by composable KPress modules.
---
# KPress Block Language

KPress modules share a paired `<k-block>` tag.
An author or a host adapter can produce the same source, using ordinary Markdown for the
body. KPress reserves names starting with `k-` for documented language extensions.
This spec assigns `k-block`.

## Write a Block

Put each delimiter on its own line within the same Markdown container.
Leave a blank line around the body, including between the delimiters of an empty block.
Use ordinary Markdown for headings, footnotes, lists, quotations, links and code.
To nest blocks, give each an independent opening and closing tag.

```markdown
<k-block kind="warning" id="cache-keys" title="Check the *cache key*" fold="closed">

A missing locale can make two requests resolve to the same cached result.[^cache]

<k-block kind="tip">

Include the locale in the key.

</k-block>

</k-block>

[^cache]: The key also includes the schema version.
```

Use an inline pair for a device inside a paragraph or list item.

```markdown
- <k-block kind="tip">Index the result by **locale**.</k-block>
```

## Grammar

- The element name is the lowercase literal `k-block`. End the pair with `</k-block>`.
  Self-closing tags are outside the grammar.
- The opening delimiter occupies one physical line.
  Write attributes as `name="value"` or `name='value'`; names start with an ASCII
  lowercase letter and continue with lowercase letters, digits or hyphens.
  Each name appears at most once.
  Attribute order is immaterial.
- Values are text. The parser decodes HTML character references once.
  Use `&quot;` for a double quote in a double-quoted value and `&amp;` for a literal
  ampersand. Numeric references can represent line breaks or carriage returns in opaque
  metadata. KPress escapes values again when emitting HTML. HTML processing can normalize
  carriage returns to line feeds.
- A block pair must be within the same Markdown container.
  A pair in one list item or quote cannot cross into a sibling.
  Inline pairs must fit within one paragraph and one enclosing inline structure.
- The maximum tag nesting is 32 levels within a block or inline token stream.
  Deeper delimiters fall back to normal HTML handling with a `kblock_nesting_limit`
  diagnostic.
- Code, comments and raw HTML blocks follow their normal Markdown rules.
  For example, a delimiter inside a fenced example or inside the text of a raw HTML
  block does not participate in a pair.
  Unrecognized and unpaired spellings continue through normal Markdown and its document
  trust policy.

## Kind Ownership

| Kind | Owner | Scope and attributes |
| --- | --- | --- |
| `glossary` | Definitions | Block. Optional `group` selects a record group. |
| `term` | Definitions | Block. Required `ref` names a checked record. |
| A device catalog kind, such as `warning` | Devices | Block or inline. Block devices can use Markdown `title` and `fold="open"` or `fold="closed"`. |

The names `glossary` and `term` are reserved even when definitions are disabled.
A device kind is chosen by its catalog ID. Both modules use the same document parser and
trust policy. Enabling the modules in either order gives the same interpretation of the
source.

Use `id` for an authored wrapper anchor, `class` for local styling and `data-*` for
opaque host metadata.
KPress reserves the `data-kpress-*` namespace for rendered behavior.
A module owns the interpretation of its attributes, the diagnostics it reports, and the
HTML it emits. The ordinary HTML admission configuration applies to raw or unclaimed
tags. A host that explicitly admits raw `k-block` can carry kinds outside the configured
device catalog for its own presentation.
Valid unknown kinds otherwise receive the Devices module’s diagnostic when that module
is enabled.

## Portability

Keeping a blank line between a block delimiter and body lets renderers that handle the
tag as raw HTML resume normal Markdown parsing.
GitHub Markdown removes the custom tag and its attributes, while the spaced body can
retain its formatting.
Include a written label when the context must survive outside KPress.
For native GitHub alerts, use its supported marker-only form in source and translate it
in the publishing adapter.
[Portability evidence](project/research/research-2026-12-01-device-formats-and-portability.md)

Use ordinary glossary links in Markdown meant to be read outside KPress.
The Definitions module can resolve a selected `term:` reference during a KPress build.
[Definitions design](../src/kpress/definitions/design-definitions-module.md)

KPress renders owned tags as standard HTML. Script-free output and print retain the
complete rendered device and glossary bodies.
Loading styles and behaviors depends on actual module use on that page.
[Module design](modules/README.md) ·
[Devices design](../src/kpress/devices/design-devices-module.md)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
