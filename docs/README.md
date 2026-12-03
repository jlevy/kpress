# KPress Documentation

KPress is a Python library and command-line interface for rendering Markdown documents
and publishing static sites.
The project [README](../README.md) provides the shortest installation and usage path.
The [Features guide](kpress-features.md) walks through authoring and reading features
with runnable samples.
Use this index for implementation, maintenance, and release work.

## Architecture and Public Contracts

- [KPress Explainer](../examples/modules/README.md) publishes the guide, design, and
  runnable samples with Markdown and HTML source views.
- [KPress Design](kpress-design.md) covers architecture, public contracts, static
  publishing, and extension points.
- [Suggested Publication Design](design-publication-system.md) gives guidance on
  typography, navigation, source views, and print for a KPress host.
- [KPress Modules](modules/README.md) explains opt-in configuration, asset selection,
  and alpha stability.
  - [Devices Module Design](../src/kpress/devices/design-devices-module.md) covers
    structural blocks, icons, folds, inline forms, and host adapters.
  - [Definitions Module Design](../src/kpress/definitions/design-definitions-module.md)
    covers record checking, glossary entries, term links, and previews.
- [Font and Math Loading](project/architecture/arch-2026-09-08-font-and-math-loading.md):
  font composition, layout, readiness, prepared geometry, hydration, fallback, and print
- [Rendering Mathematics in a Host](math-rendering-api.md): the shared runtime API
- [Icon System](kpress-design.md#icon-system): the icon set, its SVG contract, and how
  glyphs are added or replaced (within KPress Design)
- [Declarative Embedding](done/declarative-embedding.plan.md): the completed
  root-independent sizing, single-scope theming, and host-safe fragment runtime work
  (issues #37/#38/#42); its durable contracts live in KPress Design and the 0.3.0 notes
- [Content-Size Indicators](content-size-indicators.plan.md): proposed word-count and
  reading-time indicators
- [Math Text Face](math-text-face.plan.md): the letters and digits inside KaTeX
  mathematics drawn from the reading face, with matching metrics; on by default
- [Math Text Face Research](project/research/research-2026-09-07-math-text-face.md): the
  measurements, prior art and prototypes behind it
- [Print Sans Faces Research](project/research/research-2026-09-07-print-sans-faces.md):
  why a variable font prints as outline paths, what a smoothing viewer does with them,
  and the static instances that answer it
- [Interactive Footnote Popovers](interactive-footnote-popovers.plan.md): proposed
  interaction, accessibility, asset, and verification contract for pinnable evidence
  previews
- [History-Aware Section Navigation](done/history-navigation.plan.md): the completed
  plan for native hash history on TOC links and viewport-aware scroll restoration on
  Back/Forward
- [Collapsible TOC](done/collapsible-toc.plan.md): the completed depth-collapse,
  expand-all, and scroll-follow design
- [Operations and Host Integration](kpress-operations-and-host-integration.md): local
  runtime probes, browser quality gates, acceptance, accessibility, and dynamic embeds
- [Backlog and Status](../TODO.md): current capability evidence, release gates, and
  tracked follow-up work

## Structural Devices and Definitions Delivery

- [KPress Block Language](kpress-design.md#block-language): shared paired-tag grammar
  and portability behavior
- [KPress Modules](modules/README.md): how modules compose and where each design lives
- [Delivery Plan](project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md):
  PR order, acceptance criteria, and adopter checks
- [KPress Research](project/research/README.md): predecessor studies, source captures,
  and comparisons of device and definition formats

## Setup and Maintenance

- [Installation](installation.md): supported platforms and installing uv and Python
- [Development](development.md): repository setup, common commands, dependency policy,
  and documentation workflow
- [Contributing](../CONTRIBUTING.md): required checks for proposed changes
- [Security Policy](../SECURITY.md): supported versions and private vulnerability
  reporting
- [Supply-Chain Security](../SUPPLY-CHAIN-SECURITY.md): required dependency-install and
  upgrade controls

## Publishing and Validation

- [Publication-Quality PDF Research](project/research/research-2026-09-05-print-ready-pdf-output.md):
  current Chromium and Squares evidence, proposed publication profiles, and the
  evaluation still needed for dedicated paged-media engines
- [Static Publish Runbook](kpress-static-publish.runbook.md): build configuration, asset
  modes, wrapper integration, and output verification
- [End-to-End Validation](kpress-validation.runbook.md): package gates, contract review,
  CLI and publishing smoke tests, and human acceptance
- [End-to-End Testing](kpress-e2e-testing.runbook.md): real-browser reader checks that
  automated tests cannot fully establish
- [Release Publishing](publishing.md): trusted PyPI release procedure

## Release Notes

- [KPress 0.4.0 draft](releases/0.4.0.md) covers the opt-in devices and definitions
  modules under review.
- [KPress 0.3.13](releases/0.3.13.md): mobile footnote fixes and dependency security
  updates
- [KPress 0.3.12](releases/0.3.12.md): Contents docks at 70 rem of document width
- [KPress 0.3.11](releases/0.3.11.md): `sanitize_raw_html(diagnose=False)`, the same
  HTML without the diagnostics that cost most of the call
- [KPress 0.3.10](releases/0.3.10.md): task-list boxes drawn from a KPress token, and an
  `<input>` kept in `sanitized` mode only as a disabled checkbox
- [KPress 0.3.9](releases/0.3.9.md): Mermaid diagrams drawn as GitHub draws them, by a
  renderer a host configures, with visible errors and opt-in controls
- [KPress 0.3.8](releases/0.3.8.md): `<kbd>`, `<samp>`, and code in a link preview set
  in the shipped mono face, and a TOC fix for hidden headings
- [KPress 0.3.7](releases/0.3.7.md): TOC scroll-follow without `IntersectionObserver`, a
  steadier reader-pane reload in WebKit, and one border and radius for all code
- [KPress 0.3.6](releases/0.3.6.md): code is set in a shipped mono face, with the
  default declaring every style the stylesheets ask for and synthesizing sets refused
- [KPress 0.3.3](releases/0.3.3.md): maintenance release making an automatic TOC take
  both a heading count and a document length, and letting dynamic hosts switch it off
- [KPress 0.3.2](releases/0.3.2.md): maintenance release fixing two typographic rules
  scoped to the wrong box — table code sizing and the content card’s pane threshold
- [KPress 0.3.1](releases/0.3.1.md): release-candidate notes for the opt-in reserved TOC
  rail and dependency audit hygiene
- [KPress 0.3.0](releases/0.3.0.md): root-independent sizing, single-scope theming, and
  host-safe fragment assets
- [KPress 0.2.4](releases/0.2.4.md): previous alpha with anchor migration, presentation,
  and release hardening
- [KPress 0.2.3](releases/0.2.3.md): navigation and rendering maintenance release
- [KPress 0.2.2](releases/0.2.2.md): host-export maintenance release
- [KPress 0.2.1](releases/0.2.1.md): rendering and release-floor maintenance release
- [KPress 0.2.0](releases/0.2.0.md): host-rendering and asset-contract release
- [KPress 0.1.0](releases/0.1.0.md): first public alpha

## Examples

The [examples index](../examples/README.md) covers static generation, host-wrapped
fragments, and typed programmatic builds.
The [module demo](../examples/modules/README.md) shows devices and definitions together
and includes a plain Markdown control page.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
