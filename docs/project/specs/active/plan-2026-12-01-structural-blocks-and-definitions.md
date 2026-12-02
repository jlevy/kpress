---
title: Structural Blocks and Definitions
description: Delivery plan for KPress structural blocks, glossary validation, and accessible previews
author: KPress contributors (with Codex)
---
# Feature: Structural Blocks and Definitions

**Date:** 2026-12-01

**Status:** Accepted with revisions (2026-12-02); see
[Opt-In Alpha Modules](#revision-opt-in-alpha-modules)

**Design tracking:** `kpr-j1rl`

## Overview

Sites currently have to supply their own wrappers, styles, and checks for worked
examples and definitions.
This plan brings the shared rendering and validation into KPress in independent changes.
A KPress client should be able to render labeled blocks, check a glossary, or add
reading-time previews without adopting the other features.

The
[structural-block architecture](../../architecture/arch-2026-12-01-structural-blocks.md)
defines the render and asset contract.
The [definitions architecture](../../architecture/arch-2026-12-01-definitions.md)
defines term records, native links, and optional interaction.

## Revision: Opt-In Alpha Modules

*Added 2026-12-02 after review against KPress v0.3.13 (`174bfb1`).*

The features ship as two opt-in **alpha modules** rather than as additions to the stable
core. Each module has its own package, static assets under
`src/kpress/format/static/modules/<id>/`, alpha contract (`contract.py`), docs under
`docs/modules/`, and tests, so it can be reviewed, changed, or released in its own minor
release while the rest of KPress keeps its stable contract.

| Module | Package | Scope in v0.4.0 |
| --- | --- | --- |
| Devices | `kpress.devices` | Labeled blocks (`::: device <kind> [title]`), a general kind catalog, vetted Lucide icons as CSS masks, a fixed tone palette, host kinds as data, and `device_markdown` for dialect adapters. |
| Definitions | `kpress.definitions` | Versioned records, the checker and `kpress definitions check`, native glossary entries with authored anchors, `term:` links, and an optional preview behavior. |

The modules reach the renderer through one small internal seam, `RenderOptions.modules`
and `kpress.format.modules`: a module registers its syntax on the per-render parser,
records usage facts from parsed syntax, may add trusted markup after sanitization, and
contributes page-scoped assets only to a document with usage facts.
`kpress.yml` enables modules under `format.modules`.

This changes three decisions in the original plan:

- **Gates become graduation gates.** The second-consumer, real-browser, and transfer
  gates below now decide when a module’s surface moves from its alpha `contract.py` into
  `kpress.contract`, not whether it may ship.
  An alpha module still meets the zero-cost, trust, print, and no-script requirements
  from its first release.
- **Icons are in scope.** The devices module vendors 23 Lucide glyphs (ISC, recorded in
  `NOTICE.md`) already used by Ojoshe, and ships them as one data-URI mask stylesheet
  selected only by a document that renders an iconed device.
- **A KPress authoring form exists.** `::: device` and `::: term`/`::: glossary` are the
  native syntax of the modules.
  GitHub alerts, Obsidian callouts, glyph markers, and Soft Schema stay in host
  adapters, which rewrite to the native form (`device_markdown`, the normalized
  definitions JSON).

Ojoshe (devices) and the Paper 1 glossary (definitions) are the first adopters.
Iterating across KPress, Ojoshe, and the Thinking repository is how the alpha surfaces
stabilize.

## Scope

- Give labeled content the same reading-order, print, and accessibility guarantees as
  document prose.
- Check declared terms and alternates once.
  Preserve the same short definition and emphasis across Markdown, full entries,
  previews, and PDF.
- Keep entry URLs stable through heading edits and preserve native navigation without
  scripts.
- Keep unused features free of added page bytes, transferred bytes, and requests.
- Keep source dialects, editorial policy, the host’s publication shell, and the
  project’s deployment workflow in the client.
  KPress tests its own contracts with its own fixtures.
  Each client verifies its own integration after upgrading.

## Implementation Sequence

This design PR is documentation-only.
The first two implementation changes can start independently.
Stack the entry-rendering change on both if it needs both in-flight branches.
Open the preview change only after the gate below passes.
Every implementation PR includes its applicable contract docs, fixtures, and tests.

```text
             labeled blocks and optional CSS ─┐
Design review                                 ├─ native definition entries ── previews, if gated
             definition records and checker ──┘
```

| Implementation PR | Deliverable and merge gate | Reversal |
| --- | --- | --- |
| **1. Labeled blocks and assets** | Ship a normalized static block through the existing document-render path. Two host specimens must fit the same small adapter contract. Show Markdown-body fidelity, accessible labels in print, and the first unused-page control. | Disable the adapter. Retain labeled ordinary Markdown or the host’s existing block implementation. |
| **2. Definition records and check** | Ship `kpress.definitions` with deterministic validation, plus `kpress definitions check FILE` once the normalized shape works with two representative inputs. Use an original fixture and an installed-wheel smoke check. Leave the publisher and browser unchanged. | The host can keep its local input and checker until the shared release has equivalent coverage. |
| **3. Native definition entries** | Add full entries with stable anchor URLs and optional links back to teaching passages. Prove consistency of the short definition across Markdown, site HTML, and PDF. Check collisions and subpath hosting. | Keep the published anchors in the host’s Markdown or existing renderer when disabling the new path. |
| **4. Optional previews** | Add conditional payload and an independently loaded browser behavior only after a second host exercises the same interaction with native fallback. Verify focus on real browsers and run the complete byte and transfer acceptance matrix. | Disable the enhancement. Keep the same term links, entry URLs, and print content. |

A host may ship static blocks or checked glossaries at any point after the corresponding
release. The second consumer gate applies to each reusable interface separately.
An anonymous Ojoshe definition can support block rendering while offering no evidence
for a term registry or linked preview.
A checker candidate needs two real normalized input examples, which could come from
different publication formats or hosts.
A preview candidate needs two independent host integrations of the same reader task.

More icons, or more authoring syntax (for example native GitHub alerts), belong in the
alpha modules only where real adopters share the same mapping or grammar.
Each added icon needs exact license and notice review and a zero-cost unused comparison.
A new author syntax should show what code both adapters can remove.

## Verification by Failure Mode

| Risk | Acceptance evidence |
| --- | --- |
| Unsupported input or unintended parsing | Compare ordinary Markdown, a labeled block with mixed content, a nested block, and literal markers in code, comments, and raw HTML. Check that explicit invalid input reports its source location. Cover labels with long words, color-independent status, and neighboring footnotes. |
| Incorrect validation | Cover duplicate JSON keys and IDs, an unknown version, malformed and unsafe URLs, unresolved local related IDs, missing/extra emphasis, alternates, abbreviations, co-definitions, case, and escaped Markdown. Compare Python and installed CLI results with deterministic diagnostic codes. |
| Broken destinations or diminished fallback | Keep the same entry URL after renaming a heading. Exercise collisions with headings, footnotes, and a separately mounted fragment, relative and nested routes, repeated refs, native Back/Forward, and JavaScript disabled. Inspect PDF print text, emphasis, and actual hyperlink destinations. |
| Inaccessible preview | Exercise forward and reverse keyboard focus in Chromium and WebKit, Escape, Close, further Tab navigation, touch open and dismiss, nearby footnotes, same-page tooltips, two fragment roots, and a racing teardown/rebind. Check a page whose only math is in a preview. |
| Unused feature overhead | Compare the same inputs against the baseline and under disabled versus enabled-but-unused configuration in one mixed build. Require unchanged serialized HTML, manifests, referenced CSS/JS bytes and hashes, module maps, preload tags, request URLs, and cold-cache transferred bytes for nonconsuming pages. Include an existing tooltip page and a literal-marker page. Verify selection is precise on positive pages and remains correct on rebuild after removing the last consumer. |

Run the byte comparison for standalone and embedded outputs and the publisher’s hosted,
hashed and inline variants as applicable to the feature, across `auto`, `all` and
`none`. For the network comparison, use a local server with identical configuration,
production optimization mode where supported, and fresh browser contexts.
Compare requests before and after opening a panel.
Settle any unavoidable variable output before recording a baseline; avoid masking
changes in feature bytes.

Reuse the [asset tests](../../../../tests/test_asset_manifest.py),
[public contract tests](../../../../tests/test_public_contract.py),
[browser tooltip tests](../../../../tests/test_playwright_tooltips.py), and
[PDF contract tests](../../../../tests/test_pdf_contract.py) where they already cover
shared behavior. Prefer small behavioral assertions and focused fixtures to hash
snapshots of entire output trees.
Record byte and request comparisons where those are the contract.
The browser and print checks in this section are requirements for the implementation
PRs.

## Rollout and Adopter Checks

After the corresponding KPress release, let each client pin and verify its own upgrade.
Keep fixture repos and external-site checks outside KPress CI.

- **Ojoshe** compares equivalent devices across its supported syntax profiles, checks
  public gallery anchors including subpath routes, and retires only the wrapper or
  styling made redundant by the release.
- **Paper 1** compares the explainer and its four companion pages, checks the full
  glossary in HTML, Markdown and PDF, and runs its local checker alongside a shared
  checker before removing the local portion.
  Compare equivalent records and diagnostics.
- **Squares**, if it uses a shared component, checks the upgraded publication’s type,
  routes, paper styling, print output, and assets.
  Existing site chrome is host-owned.

A client upgrade should be reversible by restoring its previous package pin and matching
adapter. Keep the source data and native reader-facing URLs during the reversal.
The skill may recommend ordinary Markdown and local checks until the reusable KPress
release ships. The broader sequencing stays with the
[Ultimate Explainer plan](https://github.com/jlevy/thinking/pull/9).

## Public API Decisions

1. Can the existing tree-transform hook preserve safe body boundaries, routing and asset
   usage for both static hosts?
   Confirm using the standalone, publisher and embedded entry points.
   Place a narrower hook by the Markdown renderer only where the existing seam falls
   short.
2. Do two real data examples need compound alternate forms, non-ASCII IDs, or a broader
   casing rule? Keep initial grammar small and test the concrete specimens before
   widening it.
3. Which preview trigger preserves native navigation with a usable focus and touch path,
   one interactive surface, and unchanged bytes on existing tooltip pages?
   Check both candidate patterns on real browsers.
   Reuse overlay mechanics where they suffice.
4. Which clients need interactive inline/offline previews, and which import dependencies
   already work in that mode?
   Keep full entries usable across modes while the interactive contract is established.

## Evidence for This Plan

The baseline review inspected KPress main at
[`8b1ec3e`](https://github.com/jlevy/kpress/tree/8b1ec3ee036598c75cfb1d61cd11ba9bf8ad2e89)
and was rechecked against the v0.3.13 release
([`174bfb1`](https://github.com/jlevy/kpress/tree/v0.3.13)) with no conflicting change,
the public [Ojoshe device gallery](https://ojoshe.com/devices/) and
[Squares Part I](https://squaremath.org/papers/n11-lower-bounds-explainer.html), and the
local Paper 1 glossary pilot described in the
[Ultimate Explainer plan](https://github.com/jlevy/thinking/pull/9). The pilot and
existing code inform the plan.
Implementation, the second preview consumer, and the browser and transfer-byte checks
remain future gates.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
