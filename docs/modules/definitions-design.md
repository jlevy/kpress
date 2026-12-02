---
title: Definitions Design
description: Design of the opt-in kpress.definitions module, which checks term records and renders glossary entries with stable anchors, term links, and optional previews.
---
# Definitions Design

Explain a technical term once, cite where it comes from, and reuse the same short
definition wherever a reader needs it.
The `kpress.definitions` module checks term records, renders full glossary entries with
stable anchors, turns `term:` links into ordinary links to those entries, and can
preview a term’s short definition beside its links.

The module is **alpha** and opt-in.
Its public surface is pinned in `kpress.definitions.contract`, apart from the stable
`kpress.contract`; see the module overview (`docs/modules/README.md`). The author guide
is `docs/modules/definitions.md`.

## Responsibilities

| Concern | KPress (`kpress.definitions`) | Host |
| --- | --- | --- |
| Records | A versioned JSON interchange, loading, and checking | Its source format (YAML, Soft Schema, a database) and an adapter to the interchange |
| Correctness | Structure, ids, references, URL safety, emphasis of the defining sentence | Accuracy, scope, circularity, and source authority, by editorial review |
| Entries | Rendering, anchors, related links, sources, backlinks | Which entries a page shows and the page around them |
| Term links | Resolution to an entry on the page or on the glossary page | Which occurrences link |
| Previews | The pool, the behavior, and accessibility | Whether previews are on and which terms get one |

## Records

```text
host source → host adapter → DefinitionSet (version 1) → check_definitions → diagnostics
                                         │
                                         └→ DefinitionsModule → entries, term links, previews
```

A `DefinitionSet` holds ordered `DefinitionGroup(id, title)` values and
`DefinitionEntry` records:

| Field | Meaning |
| --- | --- |
| `id` | Lowercase kebab-case authored id; it becomes the entry anchor. |
| `term` | The primary spelling, shown as the entry heading and default link text. |
| `short_definition` | One standalone sentence in inline Markdown with the defined forms in bold. |
| `alternates` | Abbreviations and aliases, typed. |
| `co_definitions` | Further terms the same sentence defines. |
| `defined_form` | The bold primary form when it differs from `term`, as for an entry titled for a pair. |
| `notation`, `detail` | More Markdown for the full entry. |
| `related` | Ids of related entries. |
| `sources` | `{label, url, locator}` references. |
| `teaching_href`, `teaching_label` | A link back to the teaching passage, and its text for this entry. |
| `group` | A group id. |
| `location` | Where the record came from, used only in diagnostics. |

The interchange is strict: unknown fields, duplicate JSON keys, NaN, and unsupported
versions are rejected at load time.
`load_definitions` reads a path or JSON text, `parse_definitions` reads a mapping, and
`DefinitionsModule.from_file` loads a file and checks it.

## Checking

`check_definitions` returns deterministic diagnostics, each with a stable code, the
entry id, the full field path (`entries[3].short_definition`), and the adapter’s
location. Codes cover load problems, semantic problems (ids, groups, related ids, empty
text, alternates, unsafe or malformed URLs), and emphasis.

**The defining sentence.** The sentence must bold exactly the expected forms, in order:
the primary form, then each co-definition.
The primary form is `defined_form` or `term`, followed by a parenthetical of alternates:
abbreviations first, then aliases, joined by “or”, with “or” leading a parenthetical
that holds only aliases.

- `A **directed acyclic graph (DAG)** is …`
- `A **vertex (or node)** is …`
- `The **kernel** of a map is …; its **image** is …`

The check parses the sentence with KPress’s own inline Markdown configuration, so code
spans, escaped asterisks, and math never count as bold.
It compares case-insensitively, because a title-cased `term` usually appears in lower
case mid-sentence. Bold inside a span must be plain text; raw HTML bold and any bold in
`detail` or `notation` are errors.
The checker never rewrites prose.

`kpress definitions check FILE [--format json]` runs the same check from an installed
wheel with no Node, browser, or network, and exits 0, 1 for content errors, or 2 for
invocation errors.

## Entries

`::: glossary` renders every entry, under its group headings in group order;
`::: glossary <group>` renders one group without a heading; `::: term <id>` renders one
entry. Text inside the fence renders before the entries, or at the end of the entry.

Entries are generated as Markdown and parsed with the document, so they get the
document’s trust policy, math, links, slugs, and TOC entries.
Each entry is a `<section class="kpress-term" data-kpress-term="<id>">` whose heading
carries the authored anchor, `anchor_prefix + id` (`term-` by default).
The renderer reserves every authored anchor before it slugs ordinary headings, so a
same-named heading gets a numbered suffix instead of a duplicate id, a rename never
moves an anchor, and `anchor_prefix=""` keeps bare ids a site already published.
The heading is followed by the short definition, notation, detail, related terms,
sources, and the teaching link.
A collision with a non-heading id reports `term_anchor_collision`.

## Term Links

`[text](term:<id>)` becomes an ordinary link: to the entry on the same page when the
page renders it, otherwise to `glossary_href` plus the anchor.
Empty link text uses the record’s `term`. A term link carries `class="kpress-term-link"`
and `data-kpress-term`, and term links have a dotted underline.
An unknown id keeps the text without a link and reports `unknown_term`; a link with no
entry on its page and no `glossary_href` reports `term_entry_missing`.

## Previews

With `previews` on (optionally limited by `preview_ids`), a page with term links
carries:

- one `<template data-kpress-term-previews>` pool, holding each linked term’s short
  definition once, rendered with the document, sanitized after rendering, and stripped
  of ids;
- `modules/definitions/preview.js`, a native ES module registered as the
  `definition-preview` behavior.

The behavior attaches a panel after each eligible term link.
Pointer hover opens it after a delay and keeps it open while the pointer is over the
panel; keyboard focus on the link opens it; the panel follows the link in the DOM, so
Tab reaches its **Full entry** link; Escape closes it and returns focus without
reopening; a click elsewhere or focus moving past closes it.
Touch keeps native navigation.
The link’s `aria-describedby` points at the short definition, so screen readers hear it
whether or not the panel opens.
Math in a preview is typeset with KaTeX when the panel first opens, and a page whose
only math is in a preview still selects the math assets.
Term links opt out of KPress’s generic same-page link tooltip, so a link never gets two
pop-ups. The panel never prints.

## Assets

| Asset | Selected when |
| --- | --- |
| `modules/definitions/definitions.css` | The page renders an entry or a term link |
| `modules/definitions/preview.js` (+ `js/runtime.js`, `js/overlay.js`, `js/viewport.js`) | Previews are on and the page has an eligible term link |

A page with neither carries none of these, and pages without term syntax are
byte-identical with the module enabled.
Inline single-file output keeps entries and links but cannot run the preview, since
inline module scripts have no import map.

## Configuration

```yaml
format:
  modules:
    definitions:
      file: glossary.json
      glossary_href: glossary.html
      previews: true
```

The site build loads and checks the file and stops with the checker’s diagnostics on any
error. In Python, `DefinitionsModule.from_file(path, **options)` does the same.
Options: `glossary_href`, `anchor_prefix`, `heading_level`, `previews`, `preview_ids`,
and the `related_label`, `sources_label`, and `teaching_label` texts.

## Known Limits

- `entry_markdown` emits KPress Markdown; a host that keeps a GitHub-readable copy of
  its glossary post-processes it.
- Previews do not open on touch.
- Label text after “Related” and “Sources” always ends in a colon.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
