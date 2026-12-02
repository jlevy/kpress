---
title: Structural Device Formats and Portability
description: Earlier design decisions, renderer evidence, and tradeoffs for callout syntax, metadata, and presentation.
---
# Structural Device Formats and Portability

The renderer probes below compare the earlier implementations.
The subsequent delivery decision selected the paired tag for the alpha modules.
[Current block language](../../kpress-design.md#block-language)

An author can express a warning with a glyph, a Markdown blockquote, a custom tag, or a
directive. Compare them at three boundaries: what authors write, what an adapter
preserves, and what each renderer presents.
The July Ojoshe work evaluated all three and shipped a shared rendering component with
several source profiles.

## What Ojoshe Decided

The June rewrite used FlexDoc source spans to replace recognized blocks in place and
leave surrounding bytes alone.
It selected one namespaced tag and semantic attributes over a distinct tag for every
kind. For example, `<k-block kind="warning">` kept syntax independent of the catalog,
accepted attributes for additional meaning, and let the same wrapper work in block and
inline contexts. Exact tag and attribute admission made it work through KPress’s
sanitizer. The roadmap deliberately reserved `k-*` for future shared vocabulary and
sketched a possible `<k-definition>` alongside it.
This was a shipped host contract and an upstream design direction.
[Source inventory](README.md)

The July catalog separated a source identifier, normalized kind, title, body, disclosure
state, and opaque metadata.
Its profiles made different decisions for the same marker.
GitHub `CAUTION` is a distinct kind.
Obsidian `caution` is a warning alias.
Obsidian also accepts Markdown titles, title-only and nested callouts, fold signs and
unknown identifiers with a note-style fallback.
The host retained the source spelling for meaningful titles and preserved custom
identifiers and metadata.
The portable profile was an Ojoshe convention with its own behavior.
[GitHub research capture](sources/ojoshe/research-2026-07-12-github-markdown-alerts.md.txt)
·
[Obsidian research capture](sources/ojoshe/research-2026-07-12-obsidian-callouts-compatibility.md.txt)

Ojoshe already represented parsed and resolved callouts separately with `CalloutMatch`
and `ResolvedDevice`. The December KPress structural-block proposal likewise asked for a
normalized block and a typed host annotation spike before fixing author syntax.
A typed Python input and a portable text interchange can coexist.
The public seam can carry Markdown text and source locations independent of the internal
parser’s tokens.
[Original KPress rendering contract](https://github.com/jlevy/kpress/blob/9a80644/docs/project/architecture/arch-2026-12-01-structural-blocks.md#rendering-contract)

The June plugin-boundary study compared Python integration, native build-tool
extensions, JavaScript AST ecosystems and stand-alone preprocessors.
A same-process Python API can be typed and convenient.
File-to-file adapters let a host choose its language and preserve a reviewable source
diff. Public parser-node APIs couple external tooling to the parser and its version.
A file boundary plus a small typed input inside KPress retains the useful parts of both
approaches.
[Plugin-boundary research capture](sources/ojoshe/research-2026-06-11-rust-build-systems-and-the-plugin-boundary.md.txt)

The implementation rendered a Markdown title first, then let a native button disclose
the body. The native `<details>` spike preserved Markdown in a spaced body but left
Markdown title syntax literal inside `<summary>`. The shipped alternative kept
script-free and print content visible.
July validation recorded 81 automated cases and manual checks of 23 icon masks, narrow
layout, theme tones, nested markup, and disclosure state.
It also recorded open checks for assistive technology and additional browsers.
[Validation capture](sources/ojoshe/validation-2026-07-12-cross-format-structural-devices.md.txt)

The icon research separated glyph coverage from visual distinguishability.
Its July HarfBuzz run counted 3,944 Unicode emoji sequences, and the rendered proofs
found visually identical flags and tone variants even where shaping passed.
Ojoshe’s finite device vocabulary instead selected pinned Lucide masks and catalog
tones. KPress keeps icons decorative and gives block devices a written kind.
The report’s font and browser measurements are dated evidence.
[Emoji font research capture](sources/ojoshe/research-2026-07-07-custom-emoji-fonts.md.txt)

## What the Renderers Do

| Authoring or interchange form | Strength | Constraint and observed fallback |
| --- | --- | --- |
| Leading glyph and optional written label | Compact, usable in plain text and inline with a list. Ojoshe’s rules can map it to the same kind as a callout. | A glyph alone can vary by platform or collide with ordinary prose. The early rewrite attaches to one source block. |
| GitHub marker-only blockquote | GitHub renders five native labeled alerts. Ordinary Markdown can still present a blockquote. | Custom same-line titles, folds, metadata and nested alerts lack native GitHub presentation. |
| Obsidian callout | Rich titles, nesting, folds and extensible identifiers in Obsidian. | Meaning and fallback vary by profile. Vault links and embeds require separate handling. |
| `<k-block kind="…">` | Paired boundaries, structured attributes, one kind namespace, block and inline uses. Ojoshe shipped it with explicit admission and CSS. | Raw HTML parsing is whitespace-sensitive. GitHub strips the element and its attributes. A spaced Markdown body and an explicit written label can still read well there. |
| KPress `::: device` | Native Markdown tokens for bodies, titles and nested containers. One parser path drives validation, diagnostics and asset selection. | GitHub shows literal fence lines. Attribute-line encoding rejects some previously accepted opaque values. Inline devices have a separate attributed-span form. |
| Standard HTML disclosure | `<details>` and `<summary>` work on GitHub and in ordinary browsers. Explicit HTML can format the summary. | Markdown formatting inside the summary stays literal in the observed pipeline. Closed controls need explicit print and fallback policy. |
| Plain labeled blockquote or heading | Preserves the role as words and can carry ordinary links across renderers. | Rich disclosure, tone, metadata, and automatic device assets need a publishing adapter. |

CommonMark’s HTML-block rules explain the importance of the blank line after a custom
tag. Colon appearance alone also provides little interoperability.
Pandoc fenced divs use Pandoc attributes, Quarto callouts use classes such as
`.callout-note`, MyST supports named directives, Docusaurus uses its own admonition
vocabulary, and MkDocs’ admonition extension uses an indented body.
Each needs a mapping and a tested fallback.
KPress’s syntax comes from its original Markdown parser’s container plugin.
[CommonMark HTML blocks](https://spec.commonmark.org/0.31.2/#html-blocks) ·
[Pandoc fenced divs](https://pandoc.org/MANUAL.html#extension-fenced_divs) ·
[Quarto callouts](https://quarto.org/docs/authoring/callouts.html) ·
[MyST admonitions](https://mystmd.org/guide/admonitions) ·
[Docusaurus admonitions](https://docusaurus.io/docs/markdown-features/admonitions) ·
[MkDocs admonition extension](https://python-markdown.github.io/extensions/admonition/)
·
[Initial KPress parser](https://github.com/jlevy/kpress/blob/5f2d466/src/kpress/format/markdown.py)

## GitHub Production Probe

We repeated the July method on December 1 with GitHub’s `POST /markdown`, in `gfm` mode.
The examples below are synthetic.
Render each case separately or with blank lines between cases.
The endpoint measurement is evidence for GitHub.com Markdown rendering.
Publishing prebuilt KPress HTML through GitHub Pages is a separate delivery path.
[Markdown API](https://docs.github.com/en/rest/markdown/markdown) ·
[GitHub alert syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#alerts)

````markdown
<k-block kind="warning">
**Adjacent body**
</k-block>

<k-block kind="warning" data-example="source">

**Warning.** Read the [glossary](./glossary.md#cache-key).

- First item
- Second item

</k-block>

- <k-block kind="tip">**Inline tip.**</k-block>

::: device warning

**Fence body**

:::

> [!CAUTION]
> Native caution.

> [!CAUTION] Custom heading
> Titled marker.

<details>
<summary>**Title with Markdown**</summary>

**Disclosure body**

</details>
````

GitHub removed both custom wrappers and their attributes.
The adjacent body kept literal asterisks.
The spaced body kept emphasis, links and list markup.
The inline body retained emphasis without the custom kind.
The colon delimiter lines became paragraphs.
The marker-only caution got a native alert, and the titled caution got an ordinary
quote. The disclosure rendered with the asterisks visible in its summary.
A nested marker-only alert remained an ordinary quote inside the recognized outer alert
in the independent review.

## Recommendation and Decision Evidence

Keep one catalog and rendering path.
Treat the input grammar as a separate choice.
Prefer native Markdown for documents intended to read directly on GitHub.
Use strict alerts for the shared five kinds and a written label when richer semantics
are needed.
A publishing adapter can keep the source bytes and select KPress rendering at
build time. The first alpha draft used `::: device`; the delivery plan now migrates that
case to the shared paired tag.

Evaluate a paired-tag adapter or typed device input with the same renderer when a host
needs the old wrapper’s round-trip fidelity.
Build the test corpus before deciding: whole and inline blocks, Markdown titles, nested
folds, computed kind versus source identifier, explicit and derived labels, opaque
metadata with punctuation, malformed and over-depth input, stable IDs, and zero asset
cost for unused modules.
Include unsupported syntax that must stay literal.
Compare raw GitHub rendering, sanitized KPress rendering, source diffs, and no-script
and print fallback on the same examples.
The present attribute-line bridge leaves unrepresentable callouts as source with a
diagnostic. A promise of lossless migration requires closing that specific gap.
The current Markdown helper also rejects a fold suffix as a kind and has no fold
parameter. An adapter contract needs to carry disclosure state separately from the
resolved kind.

See the [Devices Module Design](../../../src/kpress/devices/design-devices-module.md)
for the current alpha contract.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
