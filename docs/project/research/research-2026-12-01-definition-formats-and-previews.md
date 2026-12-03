---
title: Definition Formats and Reader Previews
description: Compare defining passages, structured glossaries, explicit term links, and point-of-reading lookup across KPress predecessors.
---
# Definition Formats and Reader Previews

A reader needs a trustworthy definition and a stable way to reach it.
An editor needs to write the defining passage once, distinguish it from explanation, and
choose where to offer help.
The choice of authoring syntax, the checked record format, and the choice of preview
interaction address different parts of that problem.

## What the Predecessors Established

Holloway designated one defining passage for a term and reused it in reader lookup.
K Guide developed that into a source-first convention: start a paragraph with `🄳`, bold
the defined form and alternate names, and keep reusable wording separate from
guide-specific elaboration.
Its editorial rules distinguish conceptual and formal definitions, allow one to three
sentences in a defining block, and explain when to define two terms jointly.
It also specifies longest-phrase matching, alternates and singular/plural forms,
opt-outs for common words, and links to earlier or later defining occurrences.
Those are editorial and product proposals beyond recognizing a styled paragraph.
[Holloway style](https://www.holloway.com/g/editorial-style#definitions) ·
[Holloway Reader](https://www.holloway.com/g/equity-compensation/sections/the-holloway-reader)
· [Source inventory](README.md)

Ojoshe first styled definition blocks in its device catalog.
The June dialect rev2 prototype verified embedded `<st-definition>` with spaced Markdown
and proposed a preprocessor that emitted definition tags and a JSON sidecar.
Its roadmap anticipated the reserved `k-*` vocabulary and deferred the registry and
tooltip/glossary path after shipping the device renderer.
That experiment supports the authoring and static presentation case.
A working term registry also needs identity, duplicate detection, cross-page resolution,
and explicit rules for when to show a preview.

The reading-edition pilot started with the inverse workflow.
The glossary YAML was authoritative and the articles linked selected terms, using the
exact contextual phrase.
The same short wording appeared in the entry and preview.
Full entries held citations and related terms.
The pilot planned desktop hover and keyboard focus, first-tap mobile preview in a bottom
panel, close and outside-tap dismissal, and restoration of reading position.
The paper design borrowed typographic roles from Squares and device presentation from
Ojoshe. This pilot exercised 93 stable IDs, technical notation and math, generated
Markdown, and multiple output modes through its subsequent integration.
[Pilot plan](https://github.com/jlevy/thinking/blob/dbb9522/explorations/homotopical-encryption/glossary-annotations.plan.md)
·
[Paper design](https://github.com/jlevy/thinking/blob/dbb9522/explorations/homotopical-encryption/design-system.md)
· [Integration](https://github.com/jlevy/thinking/pull/15)

## Compare Authoring and Interchange

| Form | Advantage | Cost or limitation |
| --- | --- | --- |
| Defining paragraph in Markdown, with an explicit marker and ID | The definition stays next to the explanation. Bold terms and prose remain readable in ordinary Markdown. | Extracting forms, aliases, citations, IDs and related terms needs rules and diagnostics. Deriving IDs from prose risks breaking existing links. |
| Paired HTML-style tag, such as the proposed `<k-definition>` | Explicit boundaries and named fields. Inline markup can identify the defining occurrence. | Mixed Markdown and raw HTML need a precise grammar. Sanitizers can remove the tag and attributes. The element supplies no glossary index or reference resolution by itself. |
| Native HTML `dfn` or `dl`, `dt`, `dd` | Standard output semantics for a defining occurrence or a list of terms and descriptions. | Authoring in HTML adds syntax. HTML alone has no checked record registry, citation model or automatic preview. |
| Markdown glossary with ordinary links | Useful on GitHub, in files and in script-free export. Existing hosts can emit it from their checked records. | Headings and explicit locations need a stability policy. A generated twin can drift unless the build checks it. |
| Versioned JSON records or typed Python mapping | Stable IDs and deterministic validation. Explicit alternates, joint definitions, relationships, source locators and teaching links. Separate host schemas fit through one interface. | JSON is verbose for authoring multiline prose. A sidecar can separate the defining wording from the article that needs it. |
| YAML or Markdown-backed host schema | The host can use author-friendly prose fields, richer metadata, and source-line diagnostics. Thinking demonstrates this path. | Each adapter must define its own parser behavior, validation, duplicate handling and mapping. Keep one checked format at the KPress boundary. |
| Structured XML glossary, for example DocBook | Rich established structural vocabulary for terms, definitions, references and indexing. | Useful as an import source. Requiring XML in KPress would add authoring and parser costs to Markdown hosts. |

The current alpha uses JSON or Python records, Markdown inclusion and a build-time
`term:` reference. The December 1 GitHub `POST /markdown` probe turned
`[Custom scheme](term:cache-key)` into plain text and kept the link in
`[Ordinary link](./glossary.md#cache-key)`. An empty-label `term:` reference disappeared
in the independent probe.
GitHub also dropped the tested `dfn` element and its ID while keeping the words.
These are concrete differences between standard HTML semantics, what a Markdown
application allows, and KPress’s generated HTML.
[HTML defining occurrence](https://html.spec.whatwg.org/multipage/text-level-semantics.html#the-dfn-element)
· [DocBook glossary entry](https://tdg.docbook.org/tdg/5.2/glossentry.html) ·
[Production probe method](research-2026-12-01-device-formats-and-portability.md#github-production-probe)

## Compare Reader Interactions

| Interaction | Benefit | Cost or remaining evidence |
| --- | --- | --- |
| Ordinary link to the full entry | Works on touch, in print links, in script-free HTML, and with browser navigation and context menus. | It moves the reader away from the passage. Back should return to the reading position. |
| Enhance the existing link on hover and keyboard focus | The alpha adds lookup without a second trigger. Click, Enter, and touch follow the native destination. | Verify dismissibility, hover persistence, sequential focus and clipping at narrow widths. Touch readers go straight to the entry. |
| First tap opens a bottom panel | The prior pilot gives touch readers a preview in place. | It changes ordinary link activation. Test discoverability, outside tap, scroll restoration, orientation and zoom before selecting it. |
| Separate, named preview control beside the link | A deliberate control works with keyboard and touch while the term remains a native link. The original December design called for comparing this option. | Repeated terms can create visual noise and twice the focus stops. Test one link near a footnote, repeated terms and assistive technology. |
| Descriptive tooltip without an action | A compact hint can explain a term while focus stays on the trigger. | A full-entry link inside the panel calls for ordinary interactive focus behavior. Native title hints have limited control across input modes. |

An enhanced panel must be dismissible, hoverable, and persistent where it opens on hover
or focus. Preserve a native destination through failed enhancement, print, offline use,
and modified clicks.
A preview with interactive content needs a clear keyboard exit and a predictable return
to its trigger. These are verification criteria, not a conformance claim for the alpha.
[WCAG hover and focus guidance](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html)
·
[Original KPress preview comparison](https://github.com/jlevy/kpress/blob/9a80644/docs/project/architecture/arch-2026-12-01-definitions.md#optional-preview-interaction)

## Recommendation and Decision Evidence

Keep one normalized record model with stable authored IDs.
Allow a host to choose the authoritative input, such as a defining paragraph in its
article or a versioned sidecar.
A source-first adapter should demonstrate how it assigns stable IDs, keeps source
locations, and resolves duplicates, aliases, joint definitions and conflicting
definitions. A conceptual paragraph can remain an anonymous device until a host chooses
to register it. Avoid silent automatic linking until the host can exercise longest-match
and common-word exclusions against a representative corpus.

The alpha’s `co_definitions` checks several bold forms in one sentence.
It gives the record one addressable ID. A host can link both terms to that shared entry.
A distinct destination for each term would require an explicit alias or joint-entry
routing rule.

Keep ordinary explicit glossary links as the source option for documents rendered on
GitHub. An adapter can validate those destinations and opt selected occurrences into
KPress previews. Generate the Markdown edition and its HTML glossary from the same
checked entry and compare destinations in both editions.
Track the one-sentence formal check separately from the earlier multi-sentence editorial
practice.

Two concrete editorial cases need a policy decision.
The K Guide example `**Painkillers (analgesics or pain relievers)**` omits an initial
“or” for two aliases.
The alpha checker expects `**Painkillers (or analgesics or pain relievers)**`. K Guide
also allows linked bold terms in a joint definition.
The alpha parser expects plain bold spans and rejects a link inside the span.
Test both examples against the chosen formal profile.
Prefer the existing K Guide punctuation for a prose-first formal profile.
Collect published examples before changing the versioned checker and decide whether
linked defined forms should be allowed when the visible text matches.
The one-sentence rule is editorial guidance.
The current checker does not count sentences.

Keep native touch navigation as the alpha baseline.
Before fixing the stable preview interaction, compare the separate control with the
pilot’s bottom panel on real devices and published pages.
Use one short term, one math term, one common alias, one repeat occurrence, and one term
near a footnote. Include touch, pointer, forward and reverse Tab, Escape, screen-reader
focus, Back, HTML without scripts, and PDF link destinations.
Verify both adopters against the same revision and record what each actually exercises.

See the
[Definitions Module Design](../../../src/kpress/definitions/design-definitions-module.md)
for the current record and rendering contract.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
