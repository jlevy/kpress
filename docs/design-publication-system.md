# Suggested Publication Design

Use this design for a documentation homepage, long explainer, or reading edition built
with KPress. The [KPress explainer](../examples/modules/README.md) implements the core
pattern.
Hosts choose whether to adopt it and control their own navigation, branding, and
publication routes.

## Structure and Typography

Lead with a centered title and open in the same serif prose used for the rest of the
article. Follow the Squares scale for a short title at 1.5 times the publication sans
base, which is 19/18 of the prose base.
Use italic serif for major sections and the KPress sans face for navigation, captions,
and controls. Keep subsections and anchors in Markdown.
Use a centered 35 em text column on a flat page (`RenderOptions(content_card=False)`).
Let the column and controls reflow on phones.

Use KPress fonts, theme roles, and print styles as the foundation.
Verify text contrast in light, dark, and forced-color modes.
Give status, callouts, and definition links a textual cue where color alone would carry
meaning.

## Stylesheet Order

The head loads the [reader styles](kpress-design.md#stylesheet-order) and then
[`explainer.css`](../examples/modules/explainer.css).
The reader owns the root canvas, theme, prose, code, print, and shared components.
The explainer sets a few reader hooks for text size and control inset, then styles its
title, reading measure, centered rail layout, source views, navigation, and glyphs.
The file groups these rules in the order they apply.

Navigation uses the same `--kpress-doc-surface-hover` and
`--kpress-doc-surface-selected` roles as the contents rail, settings, and document
actions. Set the shared color roles on the KPress scopes to theme a publication.
The explainer inherits the default palette on every route, including literal source
views. The TOC edge, control focus rings, and both interaction fills follow the same
accent. [Theme overrides](kpress-design.md#theme-overrides)

## Navigation and Formats

Use a local system sans face for navigation shared across pages and the title above the
format chooser. A late reading font cannot change how many lines the title takes.
Put the authoring guide before the technical reference.
Keep the sample chooser on full sample pages so readers can move between samples
directly. Links within prose inherit the reading face.
The Features guide uses native disclosures for independently scrollable sample
documents. Generate each frame from its full sample’s Markdown, keep its outline and
footnote anchors local to the frame, and link to the full page for source inspection.
Use the Squares joined strip for document navigation, with a tinted selection and
`aria-current` for the selected destination.
Size document links, sample links, and format choices to their labels and padding.
Let document and sample links wrap to new rows in a narrow container.
The joined format control can wrap its labels when space is tight.
Use equal side tracks at wide widths to center the article under the tabs while the
KPress contents rail stays to its left.
Use the native drawer at narrow widths.
Adaptive is the default in either layout and opens nested entries for the current
section. Expand TOC shows every section until the reader returns to Adaptive.
A host can explicitly select a collapsed outline with only top-level entries.
Leave the page and contents rail unframed.
Hosts can set `--publication-toc-border` or use KPress’s card styling for a framed page.
Center the format chooser immediately below the document title in each view.
Use a joined control with rounded outer ends and one green-tinted selection.
Give the chooser and the document tabs a visible keyboard focus ring.
Let the toolbar wrap around whole controls.

Keep navigation layout and reading measure in the publication stylesheet.
A host adopting the example can adjust its spacing and reading measure there and inherit
KPress’s font and palette hooks.
Use ordinary CSS for visual changes.
For example, set `--publication-toc-border: 1px solid var(--kpress-doc-border)` on the
site root to frame its contents rail.

Use the Lucide document icon for inline links resolved to a mounted document.
Keep it with the first word of the link while the rest of the label wraps normally.
Document and format navigation already name their role as a group and use text labels.

Offer only the formats the page can actually provide.
Show the literal Markdown and HTML with syntax highlighting under the document title.
Give source a maximum measure of about 100 monospace characters.
Wrap longer lines visually so selecting and copying still gives the original text.
Use a contrast glyph for the theme control.
Group the PDF action, GitHub project link, and theme control at the end of the site
header, following the Squares navigation row.
Keep the row in the document’s normal flow so it scrolls away.
Let the actions wrap as a group when room runs out.
The native settings and document-actions widgets mount in the header, and the settings
menu opens beneath its trigger.
Keep the shared KPress interaction colors.
Use KPress’s default palette for embedded snippets and the reading canvas for full-file
source views, as in Metabrowser.
Hosts can select the Warm palette.
Use the reader’s print action for a local PDF, or link a generated PDF for a publication
with a checked print edition.
Hide screen navigation in print.
Check that the title, notes, complete disclosures, and citations survive pagination.

## First Paint and Asset Delivery

1. **Publish the complete reading layout.** Include the selected navigation, format
   controls, content, and the available contents rail in the initial HTML. Set their
   placement and reserve space for any enhancement in CSS. Keep navigation as real links
   so a direct visit, Back, and script-free reading all work.
   Use the same header geometry across routes and reserve a consistent scrollbar gutter.
   Resolve the saved theme in the head so the root canvas and the article agree before
   the reader loads.
2. **Load styling in cascade order.** Put shared KPress styles and then the publication
   stylesheet in the head as render-blocking links.
   Keep publication rules in one stylesheet and derive its colors and type from KPress
   tokens. Keep layout and theme styling out of deferred modules.
   Use those modules to attach behavior to the HTML already on the page.
3. **Reuse bytes across navigation.** Give changed shared styles and any assets they
   reference new content-addressed URLs.
   Reuse the same URL for the same asset across routes.
   Serve versioned assets with long-lived caching where the host permits and revalidate
   stable URLs. The local preview uses immutable caching for content-addressed files and
   the versioned asset directory.
   It uses validators for stable URLs.
4. **Prioritize the route the reader requested.** Check the cold waterfall before adding
   a font preload. For a preload that improves first paint, match the consuming CSS URL,
   resource type, and credentials mode so the browser can reuse it.
   Limit speculative navigation to likely same-site links.
   The complete page must work without speculation.

Squares fingerprints its CSS, preloads critical fonts, and prerenders selected routes
with moderate eagerness.
Metabrowser preloads its always-visible UI font, reserves chrome geometry for the first
frame, and serves versioned resources with immutable cache headers.
KPress uses the shared render-blocking head styles and native, moderate prerender for
the explainer’s navigation.
It uses ordinary cross-document navigation without a transition layer.
The published site leaves asset cache headers to its host.
The explainer uses the same local system sans for tabs, sample links, the title, and the
format chooser. A webfont with `font-display: optional` can stay on its fallback for one
page and use the webfont on the next once the cache is warm.
Using a local face keeps the navigation boxes stable across that handoff.
The upright Source Sans 3 preload still serves KPress’s own reader chrome.
Squares observed that a late upright face caused a mobile tab to wrap even with a
preload. The explainer requests the opening faces before the stylesheet links.
The reading view uses Squares’ regular, italic, and bold serif hints after KPress
resolves the saved font choices.
Sans prose and system fonts skip the serif hints.
Literal source views request the regular mono face.
Both share the upright UI face.
The screen prose stack includes Squares’ adjusted Georgia and Times or Liberation Serif
faces to keep paragraph measures close while regular PT Serif loads.
[Squares asset assembly](https://github.com/jlevy/squares/blob/c5775bae40085f67f4c30f8916b0d6e998c304ab/packing/devtools/site_assets.py),
[Squares prose fallback fix](https://github.com/jlevy/squares/commit/ed9d682a28),
[Squares first-screen font checks](https://github.com/jlevy/squares/commit/29a79cd106f7c95b88fe46c24da6878d30fd823e),
[Metabrowser font delivery and asset caching](https://github.com/jlevy/metabrowser/blob/0047ed0abd7037421d2295b3165a7b24de5b912f/src/metabrowser/server.py)

Use the KPress HTTP preview to serve an unpacked review archive at `/kpress/`. It
revalidates HTML and keeps content-addressed CSS, scripts, and fonts fresh between
visits. The asset directory carries a fingerprint of the packaged bytes, which allows
relative font URLs inside CSS to work across reading and source views.
The same path serves every page, and the fingerprint changes whenever the package does.
[Preview the Pages archive](../examples/modules/README.md#review-the-github-pages-homepage)

## Delivery by Host

The first-paint and asset rules apply whether KPress generates the HTML at build time or
a host renders it for a request.
Choose the navigation and HTML cache boundary to match the publication.

| Host | Render and navigation | Delivery trade-offs |
| --- | --- | --- |
| Public static site such as Squares or the explainer | Publish complete HTML at stable URLs and link directly to each page. Publish canonical URLs and a sitemap once the public origin is set. Keep source inspection views accessible, with only the reading edition indexed. | A static host can cache assets at the edge and serve the article without running a renderer. Each click requests a document, so warm assets and scoped prerender matter. |
| Dynamic application such as Metabrowser | Keep the host shell and its resolved theme and preferred fonts in place. Render the selected file into an existing content region with KPress fragments, and load optional assets once. Preserve Back, focus, and deep links at the host boundary. | Shell reuse avoids repeated navigation boot, with extra work to manage fragment cache keys, stale requests, errors, and swaps. Review the transition from the previous file through the complete new view. |
| Public server-rendered site | Generate complete document responses using KPress and the host’s template. Send the public article, metadata, and required CSS on direct entry. Keep scripts optional for reading and navigation. | Request rendering supports fresh content and host routing. Measure server render time and first byte as well as browser paint. Cache public output by content revision and render settings, and use private or revalidated responses for personalized HTML. |

In all three cases, share versioned CSS and assets through the appropriate asset
manifest. Keep the theme and typography configurable through the existing KPress tokens.
Set indexing and HTML cache policy where the host knows which routes are public.
[Static Publishing](kpress-static-publish.runbook.md) ·
[Dynamic Render Contract](kpress-operations-and-host-integration.md#dynamic-render-contract)

### Cache Policy

| Host | HTML and stable URLs | Shared CSS, scripts, and fonts |
| --- | --- | --- |
| GitHub Pages | Pages supplies the response headers. Check them on the public project URL after deployment. | The publication uses the same versioned URLs across routes so caches can reuse assets for the freshness period Pages supplies. |
| Static host or CDN with header rules | Use `Cache-Control: no-cache` and an `ETag` or `Last-Modified` validator on stable HTML and unversioned assets. | Use `Cache-Control: public, max-age=31536000, immutable` on URLs whose path identifies fixed bytes. Keep earlier asset versions available while older HTML may still be served. |
| Dynamic or server-rendered host | Revalidate public HTML according to its content revision. Keep personalized HTML and fragments out of shared caches with `Cache-Control: private, no-cache`. Use `no-store` for sensitive responses that should never be stored. | Apply immutable caching to versioned public assets, and validators to mutable asset routes. Reuse the same asset prefix for documents served by the same host. |

The local preview checks the first render and warm reuse before deployment.
On the published host, inspect the actual response headers for HTML, a stylesheet, and a
font. Then navigate between two pages with caching enabled and confirm those shared URLs
stay fresh. Repeat the header inspection after changing hosts or adding a CDN.
[GitHub Pages header support](https://github.com/orgs/community/discussions/60087) ·
[HTTP caching](https://www.rfc-editor.org/rfc/rfc9111.html) ·
[Immutable responses](https://www.rfc-editor.org/rfc/rfc8246.html)

## Rendering Review

Use the generated site at its intended path prefix.
Review cold entry and warm navigation at desktop and phone widths, in both palettes.
Use Chromium’s Performance panel with screenshots enabled and check the first visible
frame in WebKit as well.

1. Start from a fresh browser context.
   Record direct entry on the homepage and on a nested page.
   Look for the final canvas color, placement of the primary tabs and format chooser,
   and legible text in the first visible frame.
   Repeat with a saved theme opposite the OS preference and with JavaScript disabled
   separately. The standalone head resolves the saved theme before painting the root
   canvas. Its inline reset and the linked stylesheet use the same built-in canvas rules.
2. With caching enabled, record a document tab change, a format change, and Back.
   Compare the filmstrip with the settled page.
   Check that the primary tabs and format chooser stay in place, the canvas avoids a
   flash, and cached styles and fonts avoid a repeat transfer.
   Check keyboard focus and direct URLs for the selected views.
   Hold the shared palette stylesheet with each saved theme opposite the OS preference.
   Check that the incoming canvas already has its settled color while CSS is held.
   With the reader’s webfont held on the first page, compare the navigation boxes before
   and after moving to a warm destination.
   Record whether a speculative navigation actually activated when comparing prerendered
   and ordinary clicks.
3. Delay the upright UI font in a fresh context at 390 px and again near a tab wrap
   width. Verify the tabs and chooser stay on the same rows when the font arrives.
   Review the network waterfall for stylesheet discovery, CSS and font cache hits,
   duplicate requests, and failed assets.
   Record first contentful paint, largest contentful paint, and cumulative layout shift
   with the browser, viewport, cache, and throttling settings alongside them.
   Compare with the previous build under the same conditions.
   Investigate first-frame defects even when aggregate metrics pass.
4. On a wide entry to Design, delay the publication stylesheet and then the TOC module
   separately. Verify the initial styled frame uses the saved theme, title, and controls,
   and the first visible outline has the correct groups before the module binds.
   Block the TOC module and confirm the full outline returns and its links still work.
   Hold the regular and bold reading faces separately when diagnosing disappearing text.
   Compare the shapes of the title, first paragraph, and rail before and after each
   asset arrives. Repeat with saved sans prose and verify the browser receives no serif
   preload hints.

The browser suite checks the wide layout, narrow controls, and script-free reading.
Use the rendering review when changing the publication shell, styles, asset delivery, or
reader initialization, and include the captured results in the PR.
[Squares performance review procedure](https://github.com/jlevy/squares/blob/c5775bae40085f67f4c30f8916b0d6e998c304ab/development.md),
[Metabrowser performance review framework](https://github.com/jlevy/metabrowser/blob/0047ed0abd7037421d2295b3165a7b24de5b912f/docs/web-performance-framework.md)

## Authoring

Start with standard Markdown headings, links, lists, code, and footnotes.
Keep the maintained content as the source for the reading, source, and print views.
Use KPress devices when a visible label or disclosure helps explain a passage.
Use definitions when readers repeatedly need a stable, checked glossary entry.
Both need a useful reading path without JavaScript.
[KPress Block Language](kpress-design.md#block-language)

## Design Sources

The [explainer stylesheet](../examples/modules/explainer.css) loads after KPress’s
reader CSS on the documentation site.
It carries the title, section, and tab roles from the source stylesheets below.
The sample site built by the KPress CLI uses the base KPress styles.

- Squares defines the serif and sans roles, centered sheet, accent, and joined
  navigation geometry.
  [Squares design system](https://github.com/jlevy/squares/blob/c5775bae40085f67f4c30f8916b0d6e998c304ab/packing/devtools/templates/paper-design.md)
- Thinking applies those roles to a real KPress publication, with a narrower measure,
  source actions, tinted reading tabs, and print guidance.
  [Paper 1 publication design](https://github.com/jlevy/thinking/blob/d64afb04c9b19d17dd9a7bb9a98b93c99688c2c0/explorations/homotopical-encryption/design-system.md)
- Metabrowser keeps file information secondary to the source text and applies a
  consistent syntax role across formats and themes.
  Its joined chooser and character-based reading measure inform the publication chrome.
  [Choosing Among Values](https://github.com/jlevy/metabrowser/blob/0047ed0abd7037421d2295b3165a7b24de5b912f/docs/design-system.md#choosing-among-values)
  [Metabrowser source view styles](https://github.com/jlevy/metabrowser/blob/0047ed0abd7037421d2295b3165a7b24de5b912f/src/metabrowser/static/styles.css)
- Ultimate Explainer packages the publication pattern into a repeatable process for
  producing reading editions, source views, and related materials.
  [Ultimate Explainer publication profile](https://github.com/jlevy/ultimate-explainer/blob/e9b2fa510e8067a2b01fdf963549956ce87d5c71/skills/ultimate-explainer/references/publication-profile.md)

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
