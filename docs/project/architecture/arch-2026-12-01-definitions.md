---
title: Definitions and Previews
description: Proposed KPress definition records, validation, native links, and optional previews
author: KPress contributors (with Codex)
---
# Architecture: Definitions and Previews

**Date:** 2026-12-01

**Status:** Accepted with revisions (2026-12-02). Ships as the opt-in alpha
`kpress.definitions` module; see the
[delivery plan revision](../specs/active/plan-2026-12-01-structural-blocks-and-definitions.md#revision-opt-in-alpha-modules).
The preview behavior ships behind its own `previews` setting, and the second-host and
real-browser gates below decide graduation to the stable contract.

Explain a technical term once, cite its source, and reuse the same short definition
wherever the reader needs it.
The proposed `kpress.definitions` package validates normalized records supplied by a
host. A separate rendering step gives each entry a stable native link.
An optional browser behavior displays the short definition beside selected links.

A static glossary is useful on its own.
The browser enhancement has its own adoption gate.
This document describes proposed APIs.
[Structural blocks and assets](arch-2026-12-01-structural-blocks.md) ·
[Delivery plan](../specs/active/plan-2026-12-01-structural-blocks-and-definitions.md)

## Record and Validation Boundary

```text
Author source → host adapter → normalized records → checker and diagnostics
                                     │
                                     ├─ chapter or glossary entry with native anchor
                                     └─ page-local short definitions for selected links
```

Hosts own their Soft Schema or other source format, attachment policy, citations,
editorial exception records, term lookup, and selection of occurrences.
The checker accepts data from a caller.
It does no site discovery or network lookup and has no dependency on Soft Schema, the
publisher, the CLI, or browser tooling.

Start with an ordered, versioned JSON interchange for the CLI and the matching
in-process records. The interchange is proposed for the validation boundary only.
Publication sources can stay in their original formats.
Validate the same records through the Python API and the CLI.

| Field | Meaning |
| --- | --- |
| `id` | Required authored identifier. Start with lowercase ASCII kebab case and preserve it across revisions. |
| `term` | Required unformatted primary spelling. |
| `short_definition` | Required standalone defining sentence in inline Markdown. This is the single source for entry, preview, print, and raw Markdown. |
| `alternates` | Optional ordered forms typed as an alias or abbreviation. Initially one form per parenthetical group. |
| `co_definitions` | Optional additional defined forms, in order of first appearance, where one sentence genuinely defines several terms. |
| `defined_form` | Optional primary bold form when it differs from `term`. Added after the Paper 1 pilot: six of its 93 entries are titled for a pair (“Kernel and Image”) whose sentence bolds each member. |
| `sources` | Optional ordered resolved references with a label, URL and locator where available. Hosts can enforce a source requirement. |
| `notation`, `detail` | Optional Markdown for the full entry. Include notation in the preview only by explicit selection. |
| `related`, `teaching_href` | Optional related record IDs and a link back to the teaching passage. Resolve source keys in the adapter before validation. |

The adapter can supply a source location for each record or field.
Include it in diagnostics rather than making it part of term identity.
Example of a small interchange fixture:

```json
{
  "version": 1,
  "entries": [
    {
      "id": "directed-acyclic-graph",
      "term": "directed acyclic graph",
      "alternates": [{"kind": "abbreviation", "text": "DAG"}],
      "short_definition": "A **directed acyclic graph (DAG)** is a directed graph with no directed cycle.",
      "teaching_href": "graphs.html#dependencies"
    }
  ]
}
```

The proposed `check_definitions(records)` returns deterministic diagnostics with a
stable code, entry ID when available, field path, and source location when supplied.
Reject malformed input, an unsupported version, duplicate keys in JSON, invalid or
duplicate IDs, undeclared related IDs, missing required fields, and unsafe or malformed
reference URLs. Resolve output routes and fragments after the publisher or host has
assembled the document set.
A build can check local targets without fetching remote sources.

The proposed `kpress definitions check FILE` accepts the normalized file.
It should run from the installed KPress wheel.
Return a nonzero content failure and follow the existing parser convention for
invocation errors. Add a machine-readable diagnostic mode only when the same result
cannot already be consumed from Python by the host.
A failed check identifies the field to fix.
It does not rewrite author prose.

## Defining Sentence and Editorial Review

Write the full term into the grammar of the sentence and put only the defined forms in
bold. When an alternate is declared, its entire parenthetical goes in the same span,
including the word “or” in an alias.
For an abbreviation use **directed acyclic graph (DAG)**. An alias may read **vertex (or
node)**. Treat multiple bold groups as intentional only where all of them name terms
that the sentence defines.
[Practical Prose common documentation guidelines](https://github.com/jlevy/practical-prose/blob/main/docs/common-doc-guidelines.md)
·
[Holloway on definitions](https://www.holloway.com/g/editorial-style#elements-of-a-definition)
· [Holloway on boldface](https://www.holloway.com/g/editorial-style#boldface-usage)

Use the same Markdown inline tokenizer as document rendering.
Compare complete, ordered strong spans with the declared forms.
Allow the initial letter to differ in case where writing the form at sentence start
requires it. Compare the remaining text and punctuation as authored, after normalizing
Markdown escapes and Unicode canonical equivalence.
Reject missing or extra bold, partial parenthetical emphasis, missing “or” for an alias,
and raw HTML used to bypass the check.
Test code spans and escaped delimiters so literal punctuation is never counted as bold.
Reject an unsupported formatting shape with a field-level diagnostic.
Use one sanitized inline rendering for displayed instances so link, math and emphasis
handling agrees.

Read the sentence without its heading during manual review.
Verify that it stands alone, states scope, uses the cited source accurately, and avoids
circularity. Keep a reason and scope for each deliberate style exception in the host’s
editorial record. The checker can verify emphasis and references.
Grammatical independence and technical correctness require review.

## Native Entries and Routes

*Revised 2026-12-02 (implemented):* the entry heading carries the authored ID. The
renderer reserves every authored ID before it slugs ordinary headings, so a same-named
heading gets a numbered suffix instead of a duplicate, the TOC links to the stable
anchor, and renaming a term never moves it.
Putting the ID on a wrapper beside a slugged heading produced duplicate IDs whenever the
key equaled the term’s slug, which was 91 of Paper 1’s 93 entries.
The built-in rendering uses a `term-` prefix; `anchor_prefix=""` keeps bare published
IDs. A converting host that has already published IDs may supply its existing route and
fragment explicitly.
Validate each actual fragment against the rendered page, including term entries,
headings, footnotes, and KPress chrome.
A separate fragment host has to supply a stable disjoint scope or avoid mounting
duplicate IDs. Report collisions and keep published links stable.
Do not silently renumber or hash them.
Generate a same-document or relative URL with the publisher’s normal path handling,
including nested routes and subpath hosting.

A term occurrence is an ordinary link to the full entry.
A heading rename preserves that link.
The full entry may link back to the teaching passage.
Several occurrences can refer to the same entry.
Only a selected occurrence with a local short definition is eligible for a preview.
For print and no-script output, the full text and native links carry the meaning.
Preserve emphasis in PDF and use the destination that the host’s publication provides
for adjacent views.
Verify that both internal and external PDF links reach their intended
targets.

## Optional Preview Interaction

*Revised 2026-12-02 (implemented, alpha):* both patterns were tried.
A separate button after each link added a visible control to running prose; the owner
preferred a dotted underline on term links, so the alpha enhances the link directly.
Pointer hover opens the panel after a delay, keyboard focus (`:focus-visible`) opens it,
the panel follows the link in the DOM so Tab reaches its full-entry link, Escape closes
and returns focus without reopening, touch keeps native navigation, and
`aria-describedby` gives screen readers the short definition.
Graduation still requires the second-host and real-browser evidence below.
The original term remains a native link.
Keep modified activation, link context menus and Back/Forward.
If the enhancement is absent, fails, or has no matching payload, readers can follow the
link. A focusable link inside a popup needs a nonmodal surface with a clear name and
ordinary focus behavior.
The ARIA Authoring Practices Guide distinguishes that from a descriptive tooltip.
[W3C tooltip pattern](https://www.w3.org/WAI/ARIA/apg/patterns/tooltip/) ·
[W3C disclosure pattern](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/)

| Action | Required reader outcome |
| --- | --- |
| Keyboard open | Open with a deliberate keyboard action. Move into the full-entry link or make it the next forward Tab stop. Reverse Tab reaches the trigger predictably. |
| Escape or explicit Close | Dismiss and restore focus to the trigger when focus was inside. Restoration does not reopen the preview. |
| Tab past the panel or click elsewhere | Let the reader continue with normal tab order. Dismiss without creating a focus trap or stealing focus from the outside target. |
| Touch | Expose a deliberate opening action and usable navigation and dismissal at narrow widths. |
| Pointer hover, if added | Make it optional. Preserve the reading window while the pointer moves from trigger to panel. |

Emit one per-document pool of sanitized short fragments, keyed by stable IDs and
deduplicated over repeated occurrences.
Sanitize each fragment before wrapping it in inert generated markup with escaped data.
Open the panel by cloning those DOM nodes.
Content-authored `data-*` markers cannot admit a preview or choose an arbitrary target.
Strip cloned IDs. Avoid nested anchors, copied footnotes and duplicated math IDs.
Preserve actual inline math and emphasis.
A document using math only in a preview must select its needed math assets.
Exclude the panel and any trigger added solely by script from print, without hiding the
native term link.

Register the feature in its own ESM module with the existing runtime’s scope and
teardown. Reuse existing overlay positioning and viewport bounds.
Probe an event or selector plan so each selected link invokes at most one interactive
surface when same-page tooltips are also available.
A new branch in the existing `tooltips.js` would change bytes for pages that already use
it, so establish an approach using the optional module or the existing configuration
boundary before committing to this design.
Test two fragment roots, rebind, and disposal.
[Runtime registry](../../../src/kpress/format/static/js/runtime.js) ·
[Existing tooltips](../../../src/kpress/format/static/js/tooltips.js) ·
[Footnote popover plan](../../interactive-footnote-popovers.plan.md)

## Evidence and Adoption Gates

The Paper 1 local pilot supplies authored IDs, normalized glossary data, emphasis
checking and an explicit focus handoff for linked previews.
The handoff addresses a reported WebKit keyboard issue.
The reusable KPress preview still needs a second host exercising the same interaction
and a real-browser run of the chosen pattern.
Ojoshe’s public gallery shows labeled definition blocks.
That supports the static rendering case.
A labeled definition without a stable term ID is an ordinary block and need not be a
registry entry. [Ultimate Explainer plan](https://github.com/jlevy/thinking/pull/9) ·
[Ojoshe gallery](https://ojoshe.com/devices/)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
