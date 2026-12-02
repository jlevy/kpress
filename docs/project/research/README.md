---
title: KPress Research
description: Research on document formats, rendering, and predecessor design evidence.
---
# KPress Research

## Structural Devices and Definitions

- [Structural Device Formats and Portability](research-2026-12-01-device-formats-and-portability.md)
  compares authoring syntaxes, platform behavior, icon choices, and the cost of moving
  from Ojoshe’s custom tags to the KPress module.
- [Definition Formats and Reader Previews](research-2026-12-01-definition-formats-and-previews.md)
  compares source-first and glossary-first authoring, checked records, native
  destinations, and preview interaction.
- The
  [module delivery plan](../specs/active/plan-2026-12-01-structural-blocks-and-definitions.md)
  records which findings affect the alpha, the two adopters, and the stable contract.

## Predecessor Source Inventory

The imported Ojoshe records below are byte-for-byte Markdown captures kept as text files
on purpose. Their original relative references belong to the source repository.
The two research reports above provide the updated analysis and current references.
The Ojoshe and K Guide repository locators require existing repository access.
The inventory pins them so collaborators can recover the exact decision in context.

| Source and version | Retained evidence or locator | Decision it supports |
| --- | --- | --- |
| Ojoshe, `abf327eda083fba6ebc01901cc6702e2695d51ed` | [GitHub alert research](sources/ojoshe/research-2026-07-12-github-markdown-alerts.md.txt), blob `b6cfc8d5770bbfda06060879fb7d62257f21d36b` | Production probes and the strict profile. |
| Same Ojoshe revision | [Obsidian compatibility research](sources/ojoshe/research-2026-07-12-obsidian-callouts-compatibility.md.txt), blob `411b64c9c0ec8e9e9ed53a07caefc407677d6633` | Publish parser, aliases, titles, opaque metadata, nesting, and fold spike. |
| Same Ojoshe revision | [Emoji font research](sources/ojoshe/research-2026-07-07-custom-emoji-fonts.md.txt), blob `d94c678cd9e9ad391036827874c08cd4aa4973c8` | Shaping coverage, visual ambiguity, and font versus SVG tradeoffs. |
| Same Ojoshe revision | [Cross-format validation](sources/ojoshe/validation-2026-07-12-cross-format-structural-devices.md.txt), blob `48ebeeb1a3c861cbae0e28edf05e9d4ee6afef08` | Goldens, sanitizer and browser checks, and validation left open in July. |
| Same Ojoshe revision | `docs/project/specs/active/ROADMAP-kpress-dialect-plugins.md`, “Shared conventions” and “Use-case catalog” | Reserved `k-*` namespace, exact sanitizer admission, intended upstream path, and deferred definition lookup. |
| Same Ojoshe revision | June 14 plans for emoji structural-device rewriting and KPress whitelist tags, under `docs/project/specs/active/` | Source-span splice, one tag with a kind attribute, host control devices, and sanitizer contract. |
| Same Ojoshe revision | July 12 cross-format catalog plan under `docs/project/specs/active/`, especially profiles, nested folds, and rollout | One vocabulary with separate parser profiles. Preserves original identifiers alongside normalized kinds. |
| Same Ojoshe revision | [June plugin-boundary research](sources/ojoshe/research-2026-06-11-rust-build-systems-and-the-plugin-boundary.md.txt), blob `9b8687c40ccd23080d1e76577748eb4839ce66cd`; June 11 dialect rev2 under `docs/project/specs/archive/` | Plain files and source-span transforms as host boundaries, typed internals, and the embedded definition prototype. |
| Same Ojoshe revision | [July KPress design review](sources/ojoshe/research-2026-07-07-kpress-design-review-and-website-navigation.md.txt), blob `d92819d6c8a6f08ae39ff330c87921fe833e81e5` | Extension contracts, accurate documentation and host build evidence. |
| Same Ojoshe revision | June 12 KPress tooltip specification under `docs/project/specs/active/` | Generic link previews predate the opt-in definitions behavior. Ownership matters when both can target the same link. |
| K Guide, `df0d30575e9190d38fb4798eebd3e3b1bf63bace` | `docs/general/editorial/structural-devices.md`, “Definitions” and “Joint Definitions”; June 14 structural-device application plan under `docs/project/specs/done/` | Source-first prose, formal and conceptual definitions, editorial conventions, and editorial control devices. |
| FlexDoc, `3633f96eec30d4ba82c55da80f257a94d47b32b5` | [Multilayer parsing](https://github.com/jlevy/flexdoc/blob/3633f96eec30d4ba82c55da80f257a94d47b32b5/docs/project/research/research-2026-05-30-multilayer-parsing.md), “The backing document” and “Layer taxonomy by purpose” | Reviews source offsets and distinguishes a round-trip manipulation layer from derived render views. |
| Holloway | [Editorial style](https://www.holloway.com/g/editorial-style) and [Reader behavior](https://www.holloway.com/g/equity-compensation/sections/the-holloway-reader) | Editorial roles, defining passages, and point-of-reading lookup. |
| Thinking, `dbb95228697380ff26d6229bd37158895ee095ce` | [Glossary annotations plan](https://github.com/jlevy/thinking/blob/dbb9522/explorations/homotopical-encryption/glossary-annotations.plan.md) and [reading-edition design](https://github.com/jlevy/thinking/blob/dbb9522/explorations/homotopical-encryption/design-system.md) | One checked glossary, stable anchors, explicit annotations, and the mobile bottom-panel pilot. The design links to the Squares paper typography and layout reference. |
| KPress, December design proposal | [Structural-block design](https://github.com/jlevy/kpress/blob/9a80644/docs/project/architecture/arch-2026-12-01-structural-blocks.md) and [definitions design](https://github.com/jlevy/kpress/blob/9a80644/docs/project/architecture/arch-2026-12-01-definitions.md) | Standard HTML output, scoped assets, record checking, and the earlier preview trigger comparison. |

The Ojoshe document-card and site-navigation research addresses host layouts.
The July design review’s extension and contract findings inform this work.
Detailed card, navigation and typography design belong to their respective features.

An independent Astra review checked these decisions against the original Ojoshe, K
Guide, Thinking, and KPress designs.
It repeated the GitHub rendering probes and reproduced the alpha’s metadata,
fold-helper, and multi-alias limitations.
The reports distinguish those results from the July validation record and from browser
and editorial decisions still open.

## Print and Typography

- [Publication-Quality PDF Output](research-2026-09-05-print-ready-pdf-output.md)
- [Print Sans Faces](research-2026-09-07-print-sans-faces.md)
- [Math Text Face](research-2026-09-07-math-text-face.md)
- [Sans Math Face](research-2026-09-07-sans-math-face.md)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
