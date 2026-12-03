---
title: Definitions Module Design
description: Check term records and render stable glossary entries, native links, and optional previews in KPress.
---
# Definitions Module Design

Define a technical term once, cite its source, and give readers one stable entry for it.
The opt-in `kpress.definitions` module checks term records and uses them to render
static glossary entries, ordinary links, and optional short-definition previews.

The host owns its source schema, editorial review, and choice of occurrences to link.
KPress owns the versioned record format, checks, rendering, and browser enhancement.
The module is alpha.
[Module Stability](../../../docs/modules/README.md#alpha-stability)

## Module Boundary and Composition

The shared [KPress Block Language](../../../docs/kpress-design.md#block-language)
defines the paired `<k-block>` grammar, attribute escaping, nesting, and the reserved
`k-*` namespace. This module owns block kinds `term` and `glossary`, the checked record
model, entry rendering, and term-link previews.
The devices module owns its catalog kinds and can be enabled independently.

Both modules compose in either configuration order.
A device can contain an entry or a glossary.
A term’s elaboration and a glossary’s introduction can contain devices or other entry
blocks. Entries keep their authored record anchors through nesting and links resolve
after all inclusions are known.
Repeating an entry on one page reports an anchor collision.

Each inclusion expands within the document’s parser, so body Markdown keeps the same
math, footnote, heading, trust, and asset behavior as the surrounding document.
A page that renders entries or resolved term links selects definition styles.
An enabled module with no consumed syntax adds no definition assets.

## Authoring and Publication

Keep one authoritative definition for each published term.
A glossary-first host can store it in a checked sidecar, as the reading-edition
integration does. A source-first host can use a marked defining passage and extract
records with stable IDs and source locations before rendering.
This second path follows the earlier K Guide design and still needs a conformance
fixture. The alpha accepts normalized records from an adapter and treats an anonymous
definition device as a presentation choice.

Use an ordinary Markdown link to the full glossary when readers will see the source on
GitHub. An edition adapter can map selected links to `term:` during the KPress build.
GitHub renders the label of a `term:` link as text, and an empty label provides no
fallback. Generate any Markdown glossary twin from the same records and verify its
destinations before publishing.
[Definition format comparison](../../../docs/project/research/research-2026-12-01-definition-formats-and-previews.md)

## Write the Records

Records are a versioned JSON file.
A host that keeps terms elsewhere (YAML, a database, Soft Schema) converts them to this
shape in its own adapter.
The version-1 loader rejects duplicate object keys, unknown fields, invalid JSON numbers
such as `NaN`, and unsupported versions.
Record and group IDs use lowercase ASCII letters and digits joined by single hyphens.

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
    },
    {
      "id": "vertex",
      "term": "vertex",
      "alternates": [{"kind": "alias", "text": "node"}],
      "short_definition": "A **vertex (or node)** is a point of a graph.",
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

Bold the primary defined form, then each co-definition in its declared order.
The primary form is `defined_form` when supplied and `term` otherwise.
Put alternates in the primary bold span, abbreviations first and aliases after them.
Use the “or” prefix for an alias-only parenthetical.

- `A **directed acyclic graph (DAG)** is a directed graph with no directed cycle.`
- `A **vertex (or node)** is a point of a graph.`
- `The **kernel** consists of elements mapped to zero, and the **image** is the set of outputs of the map.`

The checker compares plain bold spans case-insensitively using the inline Markdown
parser. Code spans, escapes, and math stay literal.
Raw HTML bold and bold in `detail` or `notation` produce diagnostics.
The earlier editorial guide allows one to three sentences and permits linked bold terms
in some joint definitions.
The alpha recommends a single sentence and checks plain bold forms.
Decide the stable adapter’s treatment of multi-sentence definitions, linked forms and
multi-alias punctuation against real examples.

## Check the Records

```bash
kpress definitions check glossary.json
kpress definitions check glossary.json --format json
```

The check runs from an installed wheel with no Node, browser, or network.
Exit status 0 means a clean record set, 1 means content errors, and 2 means an
invocation error. Diagnostics carry a stable code and field path, such as
`entries[3].short_definition`. Entry findings carry the entry ID and supplied source
location and appear in record and field order.

In Python:

```python
from kpress.definitions import check_definitions_file

for diagnostic in check_definitions_file("glossary.json"):
    print(diagnostic.code, diagnostic.entry_id, diagnostic.field, diagnostic.message)
```

Sources accept absolute HTTP or HTTPS URLs.
Teaching links also accept relative locations and fragments.
The checker validates structure, references, URL syntax, and emphasis.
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
| `heading_level` | `3` | Entry heading level, from 2 to 6. The group heading is one level above it. |
| `previews` | `false` | Add the short-definition preview and its script to pages with term links. |
| `preview_ids` | all | Limit previews to these record ids, for hosts that choose which terms earn one. |
| `related_label`, `sources_label`, `teaching_label` | English | Labels of the entry’s detail lines. |

## Render Entries

A whole glossary, with each group under its own heading, in the group order of the file:

```markdown
## Glossary

<k-block kind="glossary">

</k-block>
```

One group without its heading, or one entry:

```markdown
<k-block kind="glossary" group="graphs">

</k-block>

<k-block kind="term" ref="directed-acyclic-graph">

</k-block>
```

Put opening and closing tags on their own lines and separate them from body Markdown
with blank lines. Text inside a glossary block renders before the entries.
Text inside a term block renders at the end of that entry.

The module-specific attributes are `ref` for a term and optional `group` for a glossary.
Both accept `id`, `class`, and host `data-*` attributes on the outer wrapper.
The record ID still owns the entry heading’s stable anchor.
Attribute values use the shared language’s quoted and escaped form.
KPress owns the `data-kpress-*` attributes.
Attributes such as device `title` and `fold` on these inclusions produce a diagnostic
and keep the authored body.
Term and glossary inclusions need block-level tags.

Each entry is a `section` whose heading carries the anchor `#term-<id>`, followed by the
short definition and its detail, related terms, sources, and teaching link.
The anchor is the authored id, reserved before any heading is slugged: renaming a term
never moves it, and an ordinary heading with the same text gets a numbered suffix
instead. The TOC links to the same anchor.
A host that assembles independently rendered fragments must also check IDs in the
assembled HTML.

## Link to Terms

Link to an entry with the `term:` scheme.
Empty link text uses the record’s `term`.

```markdown
A [DAG](term:directed-acyclic-graph) has no cycle, and each [](term:vertex) ...
```

A term link points to the entry on the same page when the page renders it, and otherwise
to `glossary_href` plus the anchor.
A relative glossary URL resolves from the page that contains the link.
Check links from nested routes and include the deployment prefix when configuring a site
path. The result is an ordinary link in HTML and print.

Without the module enabled, `term:` links are not resolved: sanitized pages drop the
link and keep its text.
Enable the module wherever a document uses them.

## Previews

With `previews: true`, a document with at least one eligible term link carries:

- one `<template data-kpress-term-previews>` pool holding each eligible term’s short
  definition once, processed under the document’s trust policy
- `modules/definitions/preview.js`, which attaches a small panel to each eligible term
  link.

Term links always have a dotted underline.
With previews on, hovering a term link opens a panel with its short definition and a
**Full entry** link, and keyboard focus on the link opens it too.
Tab can reach **Full entry**, which uses the same destination as the term link.
A `term:` link within the short definition resolves to its entry and opens no further
preview. Escape closes the panel even when focus is elsewhere on the page.
When focus is inside the panel, Escape returns it to the term link.
A click elsewhere or Tab past the panel also closes it.
Click, Enter, and touch can follow the native link.
Screen readers hear the short definition as the link’s description.
Preview-eligible links skip the generic same-page tooltip.
Print keeps the term link and excludes the panel.

The original reading edition offered a first-tap mobile preview.
Native touch navigation is the alpha baseline.
Before settling the stable preview controls, compare the earlier bottom panel with a
separate, named preview control.
Exercise touch, Back, focus restoration, nearby footnotes, repeated terms and
magnification on real adopter pages.

Preview-only math selects the page’s math assets and typesets on first open.
Each rendered document or embedded KPress article supplies its own pool, so fragments
can use the same record ID independently.
Disposing a binding cancels queued hover and removes its description, listeners, and
panels. Other fragment roots keep their bindings.

## Diagnostics

| Type | When |
| --- | --- |
| `invalid_definition_block` | An inclusion uses attributes outside its contract or appears inline. Its authored text remains readable. |
| `unknown_term` | A `term:` link or a term block’s `ref` names no record. The link text is kept without a link. |
| `unknown_glossary_group` | A glossary block’s `group` names no group. |
| `term_entry_missing` | A term link has no entry on its page and no `glossary_href`. |
| `term_anchor_collision` | An entry anchor occurs more than once in the rendered page. Ordinary heading slugs already avoid reserved entry IDs. |

## Assets

| Asset | Selected when |
| --- | --- |
| `modules/definitions/definitions.css` | The page renders an entry or a term link |
| `modules/definitions/preview.js` (+ `js/runtime.js`, `js/overlay.js`, `js/viewport.js`) | Previews are on and the page has an eligible term link |

Unused pages carry neither asset.
Inline single-file output keeps entries and links.
The enhancement needs the module import map supplied by linked or hashed output.

Use the hooks in the [definitions alpha contract](contract.py) when customizing the
output. The browser behavior ID is `definition-preview`.

## What the Adopters Exercised

The Ojoshe device glossary adoption combines checked JSON, local and cross-page term
links, previews, and devices.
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
In a rendered document, generated entries share the document’s link references and
footnotes. Use unique labels across the articles and entries rendered on the same page.
A GitHub-readable twin may need host cleanup.
The labels for related terms and sources accept text and keep the entry’s punctuation
template. Touch previews and per-record usage qualifiers remain follow-up work.
See the
[delivery evidence and remaining checks](../../../docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md).

Run the [module demo](../../../examples/modules/README.md) to follow a term from its
record to a preview and the full entry.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
