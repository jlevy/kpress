---
title: Definitions Module
description: Keep technical terms in checked records, render glossary entries with stable anchors, link to them from prose, and optionally preview short definitions, with the opt-in kpress.definitions module.
---
# Definitions Module

Explain a technical term once, cite where it comes from, and reuse the same short
definition everywhere a reader needs it.
The `kpress.definitions` module checks term records, renders full glossary entries with
stable anchors, turns `term:` links into ordinary links to those entries, and can add a
small preview of a term’s short definition next to its links.

Everything works without JavaScript and in print: entries are static HTML and term links
are native links. The preview is an optional enhancement.

**Stability:** alpha.
See [KPress Modules](README.md) for what that means, and
[Definitions Design](definitions-design.md) for the design.

## Write the Records

Records are a versioned JSON file.
A host that keeps terms elsewhere (YAML, a database, Soft Schema) converts them to this
shape in its own adapter.

```json
{
  "version": 1,
  "groups": [{"id": "graphs", "title": "Graphs"}],
  "entries": [
    {
      "id": "directed-acyclic-graph",
      "term": "directed acyclic graph",
      "alternates": [{"kind": "abbreviation", "text": "DAG"}],
      "short_definition": "A **directed acyclic graph (DAG)** is a directed graph with no directed cycle.",
      "detail": "Every DAG has a topological order.",
      "related": ["vertex"],
      "sources": [{"label": "Course notes", "url": "https://example.org/dag", "locator": "§2"}],
      "teaching_href": "graphs.html#dependencies",
      "group": "graphs"
    }
  ]
}
```

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | Yes | Lowercase kebab-case authored id. It becomes the entry’s anchor, so keep it stable. |
| `term` | Yes | The primary spelling, used as the entry heading and as default link text. |
| `short_definition` | Yes | One standalone sentence in inline Markdown with the defined forms in bold. Used in the entry, previews, and print. |
| `alternates` | No | Abbreviations and aliases, each `{"kind": "abbreviation" \| "alias", "text": ...}`. |
| `co_definitions` | No | Other terms the same sentence defines, in order. |
| `defined_form` | No | The bolded primary form when it differs from `term`, as when “Kernel and Image” defines **kernel** and **image**. |
| `notation`, `detail` | No | More Markdown for the full entry. |
| `related` | No | Ids of related entries, rendered as term links. |
| `sources` | No | `{label, url, locator}` references, rendered under the entry. |
| `teaching_href` | No | A link back to the passage that teaches the term. |
| `teaching_label` | No | The text of that link for this entry, such as “See this in Paper 2”, instead of the module’s `teaching_label`. |
| `group` | No | A group id from `groups`, for grouped glossaries. |
| `location` | No | Where the record came from (`glossary.yaml:87`), shown in diagnostics. |

### The Defining Sentence

The short definition must name the full term in bold, written into the sentence.
Declared alternates go inside the same bold span: an abbreviation in parentheses, an
alias in parentheses after “or”.

- `A **directed acyclic graph (DAG)** is a directed graph with no directed cycle.`
- `A **vertex (or node)** is a point of a graph.`

Bold nothing else in the sentence, and nothing at all in `detail` or `notation`. Case
does not matter when the checker compares bold text with the record, so a title-cased
`term` can appear in lower case mid-sentence.

## Check the Records

```bash
kpress definitions check glossary.json
kpress definitions check glossary.json --format json
```

The check runs from an installed wheel with no Node, browser, or network.
It exits 0 when the file is clean and 1 when it has errors, and prints one line per
diagnostic with a stable code, the entry id, and the field to fix.
It never rewrites prose.

In Python:

```python
from kpress.definitions import check_definitions_file

for diagnostic in check_definitions_file("glossary.json"):
    print(diagnostic.code, diagnostic.entry_id, diagnostic.field, diagnostic.message)
```

The checker verifies structure, ids, references, URLs, and emphasis.
Whether a sentence stands alone, is accurate to its source, and avoids circularity still
needs a human reader.

## Enable It

```yaml
# kpress.yml
format:
  modules:
    definitions:
      file: glossary.json          # relative to kpress.yml
      glossary_href: glossary.html # the page that renders the full entries
      previews: true               # optional
```

The site build checks the file first and stops with the checker’s diagnostics if it has
errors.

```python
from kpress.definitions import DefinitionsModule
from kpress.format import RenderOptions

module = DefinitionsModule.from_file(
    "glossary.json", glossary_href="glossary.html", previews=True
)
options = RenderOptions(modules=(module,))
```

`from_file` runs the same check and raises `KPressDefinitionsError` with its
diagnostics; pass `check=False` to skip it.
To build records in code, use `parse_definitions(mapping)` or
`load_definitions(Path(...))` (a plain `str` there is JSON text, not a path) and pass
`DefinitionsModule(definitions=...)`; run `check_definitions` yourself in that case.

| Setting | Default | Meaning |
| --- | --- | --- |
| `glossary_href` | none | Page holding the full entries, for links from other pages. |
| `anchor_prefix` | `term-` | Prefix of each entry anchor. Use `""` to keep anchors you already published as bare ids. |
| `heading_level` | `3` | Heading level of an entry; group headings use one level higher. |
| `previews` | `false` | Add the short-definition preview and its script to pages with term links. |
| `preview_ids` | all | Limit previews to these record ids, for hosts that choose which terms earn one. |
| `related_label`, `sources_label`, `teaching_label` | English | Labels of the entry’s detail lines. |

## Render Entries

A whole glossary, with each group under its own heading, in the group order of the file:

```markdown
## Glossary

::: glossary

:::
```

One group without its heading, or one entry:

```markdown
::: glossary graphs

:::

::: term directed-acyclic-graph

:::
```

Keep a blank line between an opening and a closing fence, and around fence lines in
general: Markdown formatters that rewrap paragraphs, such as Flowmark, otherwise join
`::: glossary` and `:::` into one line, which no longer closes.
Text inside a `glossary` fence renders before the entries; text inside a `term` fence
renders at the end of that entry.
Each entry is a `section` whose heading carries the anchor `#term-<id>`, followed by the
short definition and its detail, related terms, sources, and teaching link.
The anchor is the authored id, reserved before any heading is slugged: renaming a term
never moves it, and an ordinary heading with the same text gets a numbered suffix
instead. The TOC links to the same anchor.

## Link to Terms

Link to an entry with the `term:` scheme.
Empty link text uses the record’s `term`.

```markdown
A [DAG](term:directed-acyclic-graph) has no cycle, and each [](term:vertex) ...
```

A term link points to the entry on the same page when the page renders it, and otherwise
to `glossary_href`. It is an ordinary link, so modified clicks, context menus, Back and
Forward, print, and PDF all work.

Without the module enabled, `term:` links are not resolved: sanitized pages drop the
link and keep its text.
Enable the module wherever a document uses them.

## Previews

With `previews: true`, a page that has term links also carries:

- one `<template data-kpress-term-previews>` pool holding each linked term’s sanitized
  short definition, once per term, and
- `modules/definitions/preview.js`, which attaches a small panel to each eligible term
  link.

Term links always have a dotted underline.
With previews on, hovering a term link opens a panel with its short definition and a
**Full entry** link, and keyboard focus on the link opens it too.
Tab moves from the link into the panel; Escape closes it and returns focus to the link;
a click elsewhere or tabbing past the panel closes it.
The link itself is unchanged, so a click still goes to the entry, and touch keeps native
navigation. Screen readers hear the short definition as the link’s description.
KPress’s generic same-page link tooltip skips term links (`data-kpress-no-tooltip`), so
a link never gets two pop-ups.
The panel never prints.

Pages without term links carry no pool and no script.
A preview whose definition contains math selects the math assets for its page.
Inline single-file pages keep entries and links but cannot run the preview offline,
since inline module scripts have no import map.

## Diagnostics

| Type | When |
| --- | --- |
| `unknown_term` | A `term:` link or `::: term` names no record. The link text is kept without a link. |
| `unknown_glossary_group` | `::: glossary <group>` names no group. |
| `term_entry_missing` | A term link has no entry on its page and no `glossary_href`. |
| `term_anchor_collision` | An entry anchor matches another id on the page, such as a heading slug. |

## Markup and Styling

Style hooks are pinned in
[`kpress.definitions.contract`](../../src/kpress/definitions/contract.py): the classes
`kpress-glossary`, `kpress-term`, `kpress-term-definition`, `kpress-term-related`,
`kpress-term-sources`, `kpress-term-teaching`, `kpress-term-link`, and the preview’s
`kpress-term-preview*` classes, plus the attributes `data-kpress-term`,
`data-kpress-term-previews`, `data-kpress-term-preview`, `data-kpress-term-href`, and
`data-kpress-term-label`. The browser behavior id is `definition-preview`.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
