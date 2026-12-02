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

The `kpress.definitions.contract` module pins the interchange version, Python API,
diagnostics, and browser and markup surfaces for the alpha release.
The authoring guide covers setup and examples.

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

The version-1 JSON loader rejects unknown fields, duplicate object keys, `NaN`, and an
unsupported version.
Record and group IDs use ASCII lowercase letters and digits, with single hyphens between
components.
`load_definitions` treats `str` as JSON text and accepts a `Path` for a file.
`parse_definitions` accepts a mapping.
`DefinitionsModule.from_file` takes a file path and runs the checker by default.

## Checking

`check_definitions` returns structured diagnostics without modifying the records.
Use the code and full field path, such as `entries[3].short_definition`, for tooling.
An entry diagnostic includes its ID and source location when supplied.
Findings are ordered by document, group or entry index, field, and code.
Load errors cover malformed JSON and invalid shape.
Semantic errors cover IDs, groups, related references, required text, alternates, and
URL syntax. Source citations require absolute HTTP or HTTPS URLs.
Teaching links can also use relative locations or fragments.

The defining sentence bolds exactly the primary form followed by the co-definitions in
their declared order.
The primary form is `defined_form` or `term`, followed by a parenthetical of alternates:
abbreviations first, then aliases, joined by “or”, with “or” leading a parenthetical
that holds only aliases.

- `A **directed acyclic graph (DAG)** is …`
- `A **vertex (or node)** is …`
- `The **kernel** of a map is …; its **image** is …`

The check parses the sentence with KPress’s own inline Markdown configuration, so code
spans, escaped asterisks, and math stay literal for this check.
It compares the forms case-insensitively.
Each bold span holds plain text.
The checker reports raw HTML bold and bold in `detail` or `notation`. Editorial review
still owns whether the sentence stands alone, avoids circularity, and accurately
describes the cited source.

`kpress definitions check FILE [--format json]` runs the same check from an installed
wheel with no Node, browser, or network, and exits 0, 1 for content errors, or 2 for
invocation errors.

## Entries

`::: glossary` renders the entries under their group headings in group order.
`::: glossary <group>` renders one group without its heading.
`::: term <id>` renders one entry.
Body text inside a glossary fence comes before its entries.
Body text inside a term fence comes after the generated entry content.

Entries are generated as Markdown and parsed with the document, so they get the
document’s trust policy, math, links, slugs, and TOC entries.
Each entry is a `<section class="kpress-term" data-kpress-term="<id>">` whose heading
carries the authored anchor, `anchor_prefix + id` (`term-` by default).
The renderer reserves every authored anchor before it slugs ordinary headings, so a
same-named heading gets a numbered suffix instead of a duplicate id, a rename never
moves an anchor, and `anchor_prefix=""` keeps bare IDs a site already published.
The heading is followed by the short definition, notation, detail, related terms,
sources, and the teaching link.
A repeated anchor in rendered HTML reports `term_anchor_collision`, including a
collision with a non-heading ID. Keep one entry per ID in each assembled page.
Independently rendered fragments share no slugger, so a host that joins fragments must
also check IDs in the final HTML.

## Term Links

`[text](term:<id>)` becomes an ordinary link: to the entry on the same page when the
page renders it, otherwise to `glossary_href` plus the anchor.
A relative glossary URL is relative to the page containing the link.
Sites with nested routes should verify the emitted destinations or use an explicit site
path with the deployment prefix.
Empty link text uses the record’s `term`. A term link carries `class="kpress-term-link"`
and `data-kpress-term`, and term links have a dotted underline.
An unknown id keeps the text without a link and reports `unknown_term`; a link with no
entry on its page and no `glossary_href` keeps the fragment target and reports
`term_entry_missing`. An unknown group reports `unknown_glossary_group`.

## Previews

With `previews` on (optionally limited by `preview_ids`), a page with term links
carries:

- one `<template data-kpress-term-previews>` pool, holding each eligible linked term’s
  short definition once.
  It follows the document’s trust policy and is stripped of IDs.
- `modules/definitions/preview.js`, a native ES module registered as the
  `definition-preview` behavior.

The behavior attaches a panel after each eligible term link.
Pointer hover opens it after a delay and keeps it open while the pointer is over the
panel; keyboard focus on the link opens it; the panel follows the link in the DOM, so
Tab reaches its **Full entry** link; Escape closes it and returns focus without
reopening; a click elsewhere or focus moving past closes it.
Touch follows the native link to the full entry.
Enter on the focused term link also follows that link.
The panel’s action is an ordinary link to the same destination.
The link’s `aria-describedby` points at the short definition, so screen readers hear it
whether or not the panel opens.
Math in a preview is typeset with KaTeX when the panel first opens, and a page whose
only math is in a preview still selects the math assets.
Preview-eligible links opt out of the generic same-page tooltip.
The panel is excluded from print.
Disposing a binding cancels pending hover for that binding, removes its listeners and
description, and leaves other fragment roots active.

## Assets

| Asset | Selected when |
| --- | --- |
| `modules/definitions/definitions.css` | The page renders an entry or a term link |
| `modules/definitions/preview.js` (+ `js/runtime.js`, `js/overlay.js`, `js/viewport.js`) | Previews are on and the page has an eligible term link |

A page with neither carries none of these, and pages without term syntax are
byte-identical with the module enabled.
Inline single-file output keeps entries and links.
The enhancement needs the module import map supplied by linked or hashed output.

## What the Adopters Exercised

The [device glossary](https://ojoshe.com/devices/glossary/) combines checked JSON, local
and cross-page term links, previews, and devices.
Its build checks every emitted term destination and rejects module diagnostics.
It exercises the module without a custom term schema or a local preview engine.

The reading-edition integration uses a stricter source schema and records the source
line when it adapts each record.
It preserves the 93 published entry IDs and reuses the same entry Markdown for the site
and its tracked glossary.
A pair such as kernel and image needs `defined_form` and `co_definitions`. A per-entry
`teaching_label` lets the entry point back to the right paper without rewriting its
generated HTML. The host selects preview terms.
The reported checks cover native anchor landings, keyboard focus and Escape in three
engines, preview-only math, PDF, and script-free exports.
[Reading-edition adoption](https://github.com/jlevy/thinking/pull/15)

`entry_markdown` emits KPress Markdown.
A GitHub-readable twin may need host cleanup.
The labels for related terms and sources accept text and keep the entry’s punctuation
template. Touch previews and per-record usage qualifiers remain follow-up work.
See the
[delivery evidence and remaining checks](../project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md).

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
