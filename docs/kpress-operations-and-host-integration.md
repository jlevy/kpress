# KPress Operations and Host Integration

Local runtime operations, browser-asset quality gates, acceptance evidence,
accessibility, and the dynamic embedding boundary live here; the core architecture,
format, CSS, and static-publishing contracts remain in
[KPress Design](kpress-design.md).

## Local Document Workflows

KPress provides local document workflows without hosted-service coupling.

Commands:

```bash
kpress init
kpress convert INPUT --output OUTPUT.md
kpress format INPUT --output-dir DIR
kpress render INPUT.md --output OUTPUT.html
kpress paste --title TITLE --text TEXT
kpress files
kpress export INPUT.md --html OUT.html
kpress clean --config kpress.yml
kpress build --config kpress.yml
kpress build --config kpress.yml --asset-mode hashed --optimizer full --precompress gzip
kpress doctor --config kpress.yml
kpress optimize INPUT --output OUTPUT --backend full
```

Relevant flags:

- the global `--work-root` option appears before the subcommand
- `format`, `render`, and `build` accept `--asset-mode` where they shape package assets
- `export --pdf` adds an optional browser-backed PDF when `kpress[pdf]` and Chromium are
  installed

The workflow layer owns workspace paths, cache semantics, output names, local reports,
paired Markdown/HTML output, and emission of package assets and eligible local media
without rewriting authored media URLs.
Hosted login, upload, accounts, and public service URLs stay outside KPress core.

## Doctor

`kpress doctor` is a runtime-capability readiness probe, not a development quality gate
(it never runs Biome, `tsc --checkJs`, Vitest, Ruff, basedpyright, supply-chain checks,
or formatting; those stay in the repository tooling).
It answers whether the installed package can render, publish, optimize, precompress, or
export PDF on this machine with the dependencies currently present.

`kpress.publish.probe_capability`/`probe_all` and the dataclass `ProbeResult` (status
one of `ok`/`unavailable`/`skipped`/`fail`, optional snake_case `reason`) are the single
source of truth, shared with the `optimizer=full` preflight in
`build_site()`/`build_html()`.

- Default `kpress doctor`: lightweight, no network, discovery only; never fails the
  process.
- `--profile {render,publish,optimize,pdf}`: probe one capability; a requested profile
  that is not `ok` exits non-zero.
- `--config kpress.yml`: config-aware aggregate.
  There is no `dev`/`production` mode; doctor reads the resolved explicit axes and fails
  only when a capability the config actually requires (optimizer `full`, `br`
  precompression, or PDF enabled) is unavailable.
- `--allow-network`: the only gate that bootstraps a cold optimizer cache with the
  shipped lock. It is accepted by `doctor`; build and direct optimizer paths remain
  network-free. Warm-cache and Node/npm presence checks are always no-network.
- `--json`: stable `{kpress_version, platform, python_version, capabilities}` with the
  closed status set.

Capability semantics mirror the runtime contract: `optimizer=none` without Node is OK;
`optimizer=full` without the toolchain, `br` without `brotli`, or PDF without Playwright
are failures only when that path is requested, otherwise reported as unavailable or
skipped.

## Browser Asset Quality Gate

KPress browser JavaScript and CSS are first-class package source.

Required tooling:

- repository supply-chain checks for exact npm pins, lock integrity, release cool-offs,
  and safe publishing workflows
- Biome 2 for JS/CSS/JSON formatting and linting, run from the locked package toolchain
- `tsc --checkJs` for native JavaScript type checking with JSDoc
- Vitest with `happy-dom` for browserless DOM behavior tests
- Ruff and basedpyright for Python
- codespell for docs/source
- CI job `lint`
- lefthook staged-file formatting and validation for KPress Python, JS, CSS, and JSON

Runtime JavaScript is native ESM and requires no build step for dynamic hosts.
Any proposal to introduce TypeScript source must first define a stale-build check and a
generated-output policy.

## Document Acceptance and Regression Harness

Accepted KPress output is the regression contract.
Each scenario compares current output with a reviewed KPress baseline.

Required layers:

- representative source scenarios under `tests/golden/scenarios/`
- accepted KPress golden artifacts under `tests/golden/accepted/`
- normalized DOM structural diffs
- HTML validity checks: duplicate IDs, broken anchors, ARIA references, landmarks,
  sanitizer expectations
- CSS selector coverage and validity checks
- JavaScript checks: Biome, `tsc --checkJs`, browserless Vitest/`happy-dom` behavior
  tests
- manual Playwright-assisted checks for browser-load errors, unhandled promises, missing
  modules, unexpected globals, interactions, console/network state, mobile, dark mode,
  print media, screenshots as review evidence, and PDF probes

The [validation runbook](kpress-validation.runbook.md) defines the automated, agent, and
human acceptance evidence required for document components, browser behavior, and print
output.

## Accessibility

Current KPress output provides:

- document landmarks while preserving the author’s heading order
- accessible settings and TOC controls
- keyboard-operable details, tabs, and popovers
- live-region feedback for transient copy status
- reduced-motion behavior for animated reader controls
- tooltip triggers that degrade cleanly on touch/mobile
- print output that excludes screen-only controls

The reader-feature accessibility contract adds: heading landmarks and skip-friendly
structure, `aria` state on tabs, TOC, and copy controls, focus-visible interactive
elements, and semantic tooltip markup (`<aside role="tooltip">`).

Browserless tests cover deterministic interaction and ARIA state.
The validation runbook covers manual keyboard, light/dark contrast, responsive, and
print review. The broader accessibility audit remains tracked as `kpr-vxy5`.

## Host Integration

The embedding host should call KPress through the dynamic runtime and serve KPress
assets. It should not copy component CSS or JavaScript into host-specific selectors.

Host responsibilities:

- read files and frontmatter
- choose active view and printability
- map host view names to KPress profiles
- serve KPress package assets
- hide host chrome during print
- handle dependency or import failure if the host deliberately makes KPress optional
- keep navigation and shell controls outside KPress fragments

KPress responsibilities:

- render document fragments/pages
- own document CSS and JS
- own document print profile
- declare required assets
- provide diagnostics
- generate static outputs and PDFs when called through publisher APIs

An embedding host app keeps KPress’s vendored PT Serif / Source Sans reader faces by
default, so an embed keeps the KPress reading look rather than the host’s UI fonts.
A host overrides a font per role through the `--kpress-host-font-*` hooks (see the
font-role table under [Theme and Fonts](kpress-design.md#theme-and-fonts)); a host app
can use this for a serif/sans reading-font toggle, which sets
`--kpress-host-font-prose`. Hosts customize colors by setting the public
`--kpress-doc-*` tokens on the document scope.
The sans role has one further hook that applies under print only,
`--kpress-host-font-sans-print`; a host that changes the sans weights owes its printed
pages a set of static faces, described in
[Print Sans Faces and Host Weights](#print-sans-faces-and-host-weights).
The serif role has one too: `--kpress-host-font-punctuation` names the family that
answers the quotation marks and the apostrophe, which lead the prose stack because PT
Serif draws those six glyphs badly.
Setting it to `"PT Serif"` gives them back to the reading face; the reasoning is in
[Quotation Marks](kpress-design.md#quotation-marks).
The two serif hooks interact, and a host that sets only the first loses the quote face
without being told:
[The Prose Hook and the Quote Face](#the-prose-hook-and-the-quote-face).

Mathematics carries two further font seams, both for a host that has pinned a reading
face of its own (full contract: [Math Text Face](kpress-design.md#math-text-face)). The
first is CSS: redeclare the `KPress Math Text` faces after KPress’s
`katex/katex-text-face.css`, and the host’s faces win for the Latin and digit ranges
they declare while KPress’s KaTeX fallbacks keep the symbols.
`katex-math-runtime.js` waits for the composite by description
(`700 1em 'KPress Math Text'` and its three siblings) rather than face by face, so the
browser matches the host’s faces and those are the ones waited on and fetched; the
host’s mathematics paints once as well, and the KPress faces it replaced are not pulled
onto the page. `KPress Math Text` is the whole of that seam: the same wait takes the
`KaTeX_Main` and `KaTeX_Math` faces off `document.fonts` by name, on the assumption that
the pinned bundle is the only thing declaring them, so a host that redeclares either
family gets both sets loaded and KPress’s shadowed files fetched onto pages that never
draw them. Substitute a math face through the composite, not by redeclaring the KaTeX
families. The second is JS: regenerate `globalThis.kpressKatexTextMetrics` for that face
with `devtools/katex_text_metrics.py` and load it before `katex-math-runtime.js`, since
KaTeX lays out from those tables and faces swapped without them leave Computer Modern
boxes around the host’s glyphs.
Both seams have a sans twin, `KPress Math Text Sans` and the generator’s `sans` table
set, which is what a caption, a footnote, a table and the reader’s sans reading face
draw from.
A host that pins only its serif leaves them alone and keeps Source Sans there;
a host that pins its sans as well redeclares both families and regenerates both sets,
and must keep the `sans` key present — `katex-math-runtime.js` treats a missing sans set
the way it treats missing tables anywhere else and turns the whole face off, since sans
faces laid out from serif numbers is the state the design forbids.
A host that redeclares the sans faces gives each slot a single `font-weight`, not a
range: the table it ships describes one weight, and a variable face is clamped to the
range its `@font-face` declares.
A host that inlines assets into one self-contained file has two obligations beyond the
usual: when it inlines `@font-face` sources it must rewrite the composite’s KaTeX-face
URLs as well as the `../fonts/…` reading-face ones, and it must include
`katex-text-metrics.js` before any script of its own that calls `katex.render` — the
tables have to be set before the first render.

A host that renders its own mathematics loads `katex-math-runtime.js` after the bundle
and metrics asset, then calls
`await globalThis.kpressMathText.render(source, node, options, context)`. The runtime
initializes independently of the native render loop, selects and restores the metric
tables, and waits for the fonts used by the rendered result before showing it.
This also covers early event callbacks and large operators whose fonts the initial
warmup does not request.
A host can extend the sans-context decision with `context.isSansContext(node)` and
prepare a batch with `ready(nodes, context)`. Call `complete()` once the initial batch
settles, to release the head bootstrap’s pending MathML state.
See [Rendering Mathematics in a Host](math-rendering-api.md) for the complete API, error
fallback and self-contained-page options.

Document sizing is one knob, not many: every KPress font size derives from
`--kpress-font-size-base` (default `1rem`), so a host that pins its own typography
(px-based app chrome, for example) sets `--kpress-host-font-size-base: 17px` once on
`:root` and the entire document — prose, headings, code, labels, bullets — scales as one
proportional unit, independent of the browser’s root font size.
Scale through the base, never through individual size tokens
(`--kpress-font-size-normal` and the rest of the ramp derive from it); the public ramp,
label, and bullet tokens are the sanctioned seam for *deliberate design divergence* — a
host aligning mono or label sizes with its own chrome scale overrides those tokens and
keeps everything else derived.
The `:root`-level hook also reaches the body-appended overlays (tooltips, footnote
previews), which a `.kpress`-scoped override cannot; prefer the hook over redeclaring
the base, which would also override the print re-rooting (redeclare only to own print
sizing too).
See [Sizing Policy](kpress-design.md#sizing-policy) for the contract and the
deliberately root-relative layout lengths.

Code is the one role with an asset-pruning setting rather than only a display switch.
By default a document declares four Planetaire Mono Text faces — regular, bold, italic
and bold-italic, 57,260 bytes of woff2, about 56KB — plus their four
`mono-planetaire-*.css` stylesheets.
That is what a **static build copies**, not what a reader downloads: a browser fetches a
declared face only when a glyph resolves to it, so a prose page with no code fetches
none of the four, and a page of Python fetches three.
No asset mode base64s a font — inline mode leaves woff2 external and `single-file`
export is refused — so a declared face costs a page nothing until its style appears on
it. A host that sets `mono_font: "system"` gets none of it: the faces and their
stylesheets never enter the manifest, so there is nothing to link, copy, or inline, and
`--kpress-font-mono` resolves to the platform stack.
That prunes all seven subsets, about 104KB, from the built tree.
A host that wants the three heavier upright weights names them in `mono_weights`
(`medium`, `semibold`, `extrabold`) and pays about 16 KB each in the built tree.
Narrowing below the four is refused rather than accepted: KPress’s own stylesheets ask
for all four, and a style they ask for and a document withholds is drawn by synthesis —
which on the weight axis puts `/Type3` outlines in an exported PDF. See
[Mono Face](kpress-design.md#mono-face) for the table of what is refused and why.
The reader-facing `font_mode: "system"` is a different lever: it also puts code in the
platform mono, but it changes only the cascade, so the faces stay in the manifest.
Sizing the mono against a family of its own goes through `--kpress-host-font-size-mono`,
which carries the small and tiny rungs with it; see
[Mono Face](kpress-design.md#mono-face) for how the default ratio is derived.

Theming is equally declarative: rendered fragments carry no baked theme or palette
attributes, so a host stamps `data-kpress-resolved-theme` (and optionally
`data-kpress-palette`) on one scope — `:root` or a wrapper — and updates it on toggle;
element-level attributes win, `color-scheme` follows the palette automatically, and one
cached render serves every theme.
Automatic fragment manifests are host-owned by default: they omit `theme.js` and the
page-default settings widget.
A host may explicitly request settings chrome without acquiring the resolver; its theme
controls emit `theme:request`, which the host handles by stamping its chosen scope and
then emitting `theme:change`. Set `include_theme_resolver=True` only when KPress should
instead own root attributes, theme persistence, and the OS-color-scheme listener.
See [Theme and Fonts](kpress-design.md#theme-and-fonts) for the full embedder contract
and the wrapper-scope note about body-portaled overlays.

### The Prose Hook and the Quote Face

The two serif hooks interact, and the interaction is silent, so it is worth its own
lines.

**Setting `--kpress-host-font-prose` replaces the quote face along with the reading
face.** The hook is the first entry inside `--kpress-font-prose`, so a value discards
the rest of the list, and `var(--kpress-font-punctuation)` is the head of that list.
Measured in Chromium: a default page draws its quotation marks from `KPress Quotes` and
every other character from PT Serif; with `--kpress-host-font-prose` set, the marks come
from the host’s face and the quote face is not resolved at all.
Nothing in the page reports it, and nothing in a host’s diff shows it.

A host that wants to keep the shipped marks puts them back at the head of its own stack:

```css
:root {
  --kpress-host-font-prose: var(--kpress-font-punctuation), "Host Serif", Georgia, serif;
}
```

A host that wants its own face to set its own marks says so deliberately instead, which
also stops the shipped face from being downloaded:

```css
:root {
  --kpress-host-font-punctuation: "Host Serif";
}
```

**Migration.** A host that already sets `--kpress-host-font-prose` upgrades into this
without a code change of its own.
Before the quote face shipped, the head of that list was `LocalPunct`, a
`local("Georgia")` borrowing that resolved to nothing on a machine without Georgia and
never reached a PDF, so replacing the stack gave up little and no test measured it.
It now gives up a face KPress ships and embeds.
Either declaration above settles it; a host that does nothing keeps drawing the marks it
was already drawing.

**Sans reading mode gives the marks up on purpose.** The built-in reading-font chooser
(`data-kpress-prose-font="sans"`) repoints `--kpress-font-prose` at the sans stack by
the same mechanism, so quotation marks in sans reading mode come from Source Sans 3 on
screen and from `KPress Print Sans` in print.
Both are shipped faces, and a serif quote face inside a sans paragraph would be the
mismatch the punctuation token exists to prevent.

### Collapsible TOC

Nested TOCs show all top-level sections and the subsections of the current section.
The chevron beside Contents opens the full outline; pressing it again resumes following
the reader. Flat outlines omit the chevron.
Without JavaScript, all TOC links remain available.

Set `format.toc_mode` in `kpress.yml`, `RenderOptions(toc_mode=...)` in a Python render,
or `KPressRenderRequest(toc_mode=...)` in a dynamic request.
Use `adaptive` for the standard reading behavior, `collapsed` to keep subsections closed
until the reader expands them, or `expanded` to start with every entry visible.
The collapsed setting restores the top-level outline after an expand/collapse cycle.
With no explicit mode, `toc_expand_on_scroll: false` retains that collapsed behavior.

Use `toc_collapse_depth` to keep more levels visible.
In a document with a single H1 title, depth 1 usually keeps the H2 sections visible and
depth 2 includes H3 subsections.

An embedding host can configure `kpress.behaviors.configure("toc", { collapseDepth: 2,
expandOnScroll: false })` before applying behaviors.
Use `collapseDepth: 0` to hide the control and keep every entry visible.
See [Collapsible TOC](kpress-design.md#collapsible-toc).

### Suppressing the TOC in an Embedded Document

A host that embeds a document inside its own navigation — a README shown in a folder
summary, a description panel beside a list — usually wants no TOC in the embed at all.
The surrounding chrome is the navigation there, and a second one inside the document
competes with it.
Suppress it rather than hiding it with host CSS, so the layout is never
built and then covered up (full contract:
[When a Document Earns a TOC](kpress-design.md#when-a-document-earns-a-toc)):

- **Static publish:** `format.toc: off` in `kpress.yml`.
- **Python render:** `RenderOptions(include_toc="off")`.
- **Dynamic path:** `KPressRenderRequest(include_toc="off")`; any value outside
  `auto`/`on`/`off` fails the request with `KPressInvalidRequestError`.

The same three surfaces carry `toc_min_headings` and `toc_min_words` for hosts that want
a different bar rather than no TOC. Both are validated as integers ≥ 0 on the dynamic
path, and both take part in the render cache identity, so two hosts rendering one
document under different TOC settings do not share a cache entry.

### Reserved TOC Rail

A host that shows one document after another — a file browser, a docs site — usually
wants the reading column in the same place on every document, whether or not that
document earned a TOC sidebar (full contract:
[Reserved TOC Rail](kpress-design.md#reserved-toc-rail)):

- **Static publish:** `format.toc_rail: reserved` in `kpress.yml`.
- **Python render:** `RenderOptions(toc_rail="reserved")`.
- **Dynamic path:** `KPressRenderRequest(toc_rail="reserved")`; any other value fails
  the request with `KPressInvalidRequestError`.

Without it, documents that miss either TOC threshold fall back to a centred column that
is both offset and 5rem narrower than their TOC-bearing neighbours.
The default (`auto`) keeps that fallback and renders byte-identical markup, so enabling
this is a pure opt-in.
It has no effect below the 70 rem wide band or when `format.toc` is `off`.

### Client Runtime (`window.kpress`)

The client runtime (`static/js/runtime.js`, loaded first in the default JS assets) is
the host-facing JS surface, the same one KPress’s own built-ins use (dogfood rule).
It assembles the `kpress` global from per-module namespaces:

- `kpress.model()`: the parsed `#kpress-page-model` page model (empty in fragments;
  embedding hosts get the same data in the `render_view` payload).
- `kpress.on` / `kpress.off` / `kpress.emit`: events (`kpress:ready` after the runtime
  applies registrations; `widget:change` from widgets; `theme:request` from
  behavior-neutral settings controls; `theme:change` after the owning layer applies
  theme state).
- `kpress.storage`: `{get, set, use(adapter)}`; localStorage default.
  An embedding host swaps persistence with one call (e.g. a cookie adapter for
  cross-port sharing) and every primitive and widget follows.
- `kpress.theme`: the optional KPress theme engine, present when `theme.js` is loaded
  (see [Theme and Fonts](kpress-design.md#theme-and-fonts)).
- `kpress.menu`: the popover-behavior primitive.
- `kpress.widgets`:
  `{register(id, {mount}), configure(id, config), mount(id, el, config?)}`; mounting is
  explicit in embeds (host picks the element), automatic in the standalone page
  (server-emitted mounts).
- `kpress.behaviors`:
  `{register(id, {bind}), override(id, binding), configure(id, config), rebind(id)}`
  over the server-rendered markup.
  A `bind(root)` may return a **disposer**; the runtime calls it before re-binding on
  `override`/`rebind`, so replacement is real: the old binding’s observers and listeners
  are gone, not shadowed.

Lifecycle: modules register at import (no DOM work, no storage I/O); the runtime applies
all registrations on `DOMContentLoaded` and emits `kpress:ready`. Application is
fault-isolated: a throwing mount, bind, or event listener is logged (`console.error`)
and skipped; it never blocks other registrations or `kpress:ready`. Host scripts
injected via `head_extra_html` run before apply, so a host
`register`/`override`/`configure` (and `storage.use`) replaces a built-in cleanly; later
scripts use `rebind`/`mount`. The exported ES-module parts of built-ins (TOC visibility
policy, tooltip placement, …) are importable through the same import map the assets
already publish, and the stability-pinned subset is `contract.py::PUBLIC_JS_EXPORTS`.

Asset shipping is manifest-driven under the default `auto` policy: standalone defaults
and rendered features select entry points, while fragments select only explicit widgets
and rendered features.
Turning settings off removes both its mount and, when no other selection needs it, its
entry point. A host widget’s own JS and CSS ship through host channels: a
`head_extra_html` `<script type="module">`/`<link>` plus `sources[].static` passthrough
for the files. That is the supported delivery contract (the static-site example’s
`demo/extensions.js` is the reference).

An embedding host can mount the same settings widget used by a standalone page:
`kpress.widgets.mount("settings", el, {choosers: [...]})` plus
`kpress.storage.use(cookieAdapter)`, and keeps only its font-stack choices via the
`--kpress-host-font-*` vars.
Theme choices emit `theme:request`, so a host-owned resolver needs no behavior override.
If `include_theme_resolver=True`, theme init is the registered `theme` behavior: it
reads persisted state through the current storage adapter at apply time, binds the OS
listener, and exposes the engine API (`kpress.theme.set`, …).

In-document hash navigation is covered by the registered `history` behavior: because the
document scrolls in the `[data-kpress-viewport]` pane (which browsers exclude from
native Back/Forward scroll restoration), it stamps the pane offset into session-history
entry state and restores it on `popstate`, falling back to the fragment target (document
top for a fragmentless entry).
Reader panes also flush that existing state before departure and restore it after
`pageshow`, so reloading preserves a saved offset.
The restore is confirmed once on the following animation frame because WebKit can finish
a fragment landing after the first frame; the second write is bounded, so later reader
scrolling remains untouched.
The pane’s `beforeunload` listener never prompts or cancels navigation, but can reduce
Firefox’s back/forward-cache eligibility.
A host that marks the document as its viewport keeps the browser’s native reload
restoration; these pane lifecycle hooks are not installed there.
The stamp is written only when the entry’s state is `null` or a plain record without a
conflicting non-numeric `kpressScroll` key; any other host state shape (a `Date`, `Map`,
array, class instance, or a host-owned `kpressScroll`) is left exactly as the host
stored it, and traversal for those entries uses the fragment fallback.
A host that swaps documents per view must call the bind’s disposer on unmount (as with
every behavior), and an SPA host that owns history/router state overrides the id before
apply: `kpress.behaviors.override("history", () => {})`.

### Mermaid Diagrams

A `mermaid` fence renders as a figure that holds its source:

```html
<figure class="kpress-diagram kpress-mermaid" data-kpress-diagram="mermaid"
  data-kpress-diagram-provider="mermaid" data-kpress-diagram-status="source">
  <pre class="kpress-diagram-source"><code class="language-mermaid">…</code></pre>
</figure>
```

KPress does not ship Mermaid.
`static/js/diagrams.js` draws the figures with the Mermaid a page or host supplies, and
moves `data-kpress-diagram-status` through `source`, `rendering`, and `rendered` or
`error`. A drawing is a `.kpress-diagram-rendered` element inserted before the source,
which is then hidden.
A failure inserts a `.kpress-diagram-error` note (`role="note"`) holding Mermaid’s
message in `.kpress-diagram-error-detail`, as text, and leaves the source shown.

**Zero configuration.** The `diagrams` behavior draws with `globalThis.mermaid` when a
page defines it, and does nothing otherwise.

**A host-supplied Mermaid.** A host that loads Mermaid itself calls
`initKpressDiagrams(root, options)` or passes the same options to
`kpress.behaviors.configure("diagrams", options)`:

```js
import { initKpressDiagrams } from "./js/diagrams.js";
import { diagramControls } from "./js/diagram-controls.js";

const binding = initKpressDiagrams(root, {
  mermaid: () => import("./vendor/mermaid.esm.min.mjs"),
  config: { flowchart: { curve: "basis" } },
  theme: () => hostTheme(),
  subscribeTheme: (listener) => host.onThemeChange(listener),
  placement: "document",
  controls: diagramControls(),
});
await binding.ready;
binding.rerender();
binding.dispose();
```

- `mermaid` is the Mermaid API, an ES module namespace whose `default` is the API, or a
  function returning either, called once and only when `root` holds a diagram.
  Without it the global is used.
- `config` is merged, recursively, over `kpressMermaidConfig(theme, placement)`,
  GitHub’s settings with `securityLevel: "strict"`, and applied before each figure.
  Mermaid’s configuration is page-wide, so every binding’s `initialize` and `render`
  take turns in one queue, and one binding’s configuration never leaks into another’s. A
  diagram’s own `%%{init}%%` still wins, except for the keys in `secure`, which a host
  can add to but not remove from.
- `theme` returns `"light"` or `"dark"`; it defaults to the nearest
  `data-kpress-resolved-theme`. `subscribeTheme` defaults to the runtime’s
  `theme:change`, after which the binding redraws.
- `placement: "image"` shows each drawing as `<img class="kpress-diagram-image">` from a
  `data:image/svg+xml` URL, where the finished drawing can run no script and load
  nothing: the choice for content the host does not trust.
  Mermaid still lays the diagram out in the host page, where an HTML label is live
  markup while it is measured, so its `<img src>` would load.
  Image placement therefore keeps a label to formatting tags, with no attribute but
  `class`: Mermaid’s `dompurifyConfig` is forced after the host’s `config` merges,
  together with `securityLevel: "strict"`, and joins `secure`, so a diagram cannot
  loosen it. A label’s `<b>` and `<br/>` format as GitHub formats them; its `<img>`,
  link, or `style` is dropped before it can load anything.
  Mermaid’s image shape (`A@{ img: "…" }`) is the exception: Mermaid loads its URL
  itself while it lays the shape out, so a host that shows untrusted diagrams bounds it
  with its `img-src` policy.
  Mermaid measures labels in an off-screen host element whose inline style, set through
  the CSSOM, carries Mermaid’s font, so it works under a policy that admits neither a
  `<style>` element nor `style` attributes.
- `ready` settles when every figure has drawn or failed; `rerender()` draws them all
  again; `dispose()` stops drawing, removes listeners and controls’ dialogs, and leaves
  the figures as they are.
  A rebind keeps a drawing made in the current theme, placement, and `config` and
  redraws the rest; a redrawn figure keeps its old drawing until the new one replaces
  it.
- `mermaidFigureFor(pre)` wraps a host’s bare Mermaid `<pre>` in the figure markup, so a
  sanitized render that lost the figure can still be drawn.
- `MAX_DIAGRAM_TEXT` (Mermaid’s own `maxTextSize`) bounds a source; a longer one gets an
  error note instead of a render.
  `config.maxTextSize` replaces it.

**Controls** (opt-in, `static/js/diagram-controls.js`, which registers nothing at
import). `diagramControls(options)` gives each figure a `.kpress-diagram-toolbar`
(`kpress-no-print`) with copy (`.kpress-diagram-copy`, carrying
`data-kpress-copy-state`), a source toggle (`.kpress-diagram-toggle-source`, which sets
`data-kpress-diagram-show-source` on the figure), and expand (`.kpress-diagram-expand`).
Expand opens a modal `dialog.kpress-diagram-dialog` inside the figure with zoom, reset,
and pan buttons (each `data-kpress-diagram-action`), wheel and pinch zoom, drag, and
keys (`+`, `-`, `0`, arrows); the view arithmetic is exported as pure functions.
Options:

- `icon(name)` returns a button’s glyph markup; the default references the KPress
  sprites. The server inlines them, and a render that lost them, as a host’s sanitizer
  removes inline SVG, gets them from `ensureDiagramSprites(document)`, which the
  controls call: it fetches each missing sprite from beside the module, once per
  document. A host that passes its own `icon` loads neither.
- `decorate(button, name)` runs when a button is made and whenever its label changes,
  for a host’s own classes or tooltip attributes.
- `copy(button, text)` takes the copy button over: KPress attaches no handler and the
  host copies however it copies.
  `copy: null` omits the button.
- `expand: false` omits expand and the dialog.

**Under a strict Content-Security-Policy.** A page that draws diagrams with controls
loads the modules in `contract.py::PUBLIC_DIAGRAM_SCRIPT_MODULES` and may fetch the
sprites in `PUBLIC_DIAGRAM_SPRITES`, so a host whose `script-src` names exact URLs
admits those modules and its `connect-src` admits the sprites.
Image placement needs no `<style>` element; Mermaid still adds one to its measuring
host, and a policy that blocks it is reported but changes nothing drawn.

### Dynamic Render Contract

The host calls `kpress.runtime.render_view(KPressRenderRequest)` and receives a
JSON-ready dict. Fields and semantics:

| `KPressRenderRequest` field | Required | Meaning |
| --- | --- | --- |
| `source_text` | yes | Document text the host has already decoded |
| `source_path` | yes | Relative path inside the host’s worktree; used for diagnostics, metadata, and the source-profile header |
| `kind` | yes | Host-side file kind (`markdown`, `text`, `structured`, etc.); carried in render metadata |
| `view` | yes | Host-side view name (`rendered`, `source`, `tree`, …); normalized via `normalize_print_profile` into a KPress profile |
| `ext` | yes | Lowercase file extension including the dot; carried in render metadata |
| `mtime_hash` | yes | Host-supplied content fingerprint; part of the in-process render-cache key |
| `size` | yes | Byte size of the source; reported when a source-profile preview is truncated |
| `frontmatter` | no | Parsed YAML metadata the host already extracted; KPress treats this as authoritative |
| `frontmatter_error` | no | Host-side YAML parse error string; surfaced as a visible reader banner |
| `profile` | no | Optional explicit KPress profile override; bypasses the view-name mapping |
| `include_theme_resolver` | no | Whether automatic asset selection includes KPress’s standalone `theme.js` resolver; defaults to `false`, preserving host ownership |
| `host` | no | Free-form host identifier for diagnostics; KPress never special-cases this value |
| `asset_url_prefix` | no | URL prefix the host uses to serve `/kpress-static/...`; defaults to `/kpress-static/` |
| `show_doc_header` | no | Whether a document-profile fragment renders its title header; defaults to `true` |
| `toc_collapse_depth` | no | Deepest normalized TOC depth always visible; defaults to the shallowest emitted level |
| `toc_expand_on_scroll` | no | With no explicit mode, follow the active section (default true) |
| `toc_mode` | no | Initial outline: `adaptive`, `collapsed`, or `expanded` |
| `toc_rail` | no | `"reserved"` keeps the wide-band reading column in the sidebar layout’s position and measure on documents that earned no TOC; defaults to `"auto"` (centred fallback) |
| `widgets` | no | Widget presence + opaque config map (same shape as `format.widgets`); defaults to `{}` for fragments and is echoed in the response payload so host-mounted widgets read the same config the standalone page model carries |
| `extra_tags` | no | Additional inert HTML/XML tags admitted by the sanitized render path |
| `extra_attributes` | no | Additional inert attributes admitted only on pass-through tags |
| `diagrams` | no | Which fences draw as diagrams: `"auto"` (default) draws Mermaid and inline SVG, `"mermaid"` draws only Mermaid and leaves `svg` fences as highlighted code, as GitHub does, and `"off"` leaves both as code; any other value fails with `KPressInvalidRequestError` |

Render response shape:

```jsonc
{
  "type": "kpress-rendered-document",
  "html": "<!-- HTML fragment to inject into the document body -->",
  "profile": "document" | "source" | "table" | "tree" | "plain",
  "printable": true,
  "assets": {
    "schema_version": "kpress-asset-manifest-v2",
    "assets": [
      {
        "id": "css/document.css",
        "kind": "package",
        "path": "css/document.css",
        "mode": "hosted",
        "media_type": "text/css",
        "content_hash": "<sha256-prefix>",
        "output_path": "css/document.css",
        "public_url": "<asset_url_prefix>v<version>/css/document.css",
        "entry_point": true,
        "loading": "stylesheet"
      },
      {
        "id": "js/runtime.js",
        "kind": "package",
        "path": "js/runtime.js",
        "mode": "hosted",
        "media_type": "text/javascript",
        "content_hash": "<sha256-prefix>",
        "output_path": "js/runtime.js",
        "public_url": "<asset_url_prefix>v<version>/js/runtime.js",
        "entry_point": false,
        "loading": "module"
      }
    ],
    "import_map": {}
  },
  "widgets": { "settings": { "choosers": ["theme"] } },  // normalized presence + opaque config
  "model": { "version": 1, "title": "...", "route": "", "profile": "document",
             "headings": [...], "widgets": { ... } },    // same keys as #kpress-page-model
  "diagnostics": []
}
```

The `model` field carries exactly the static page model
(`contract.py::PUBLIC_PAGE_MODEL_KEYS`; `route` is empty, as fragments have no site
route), so a widget reading `kpress.model()`-shaped data works identically when the host
feeds it the payload’s `model`.

The response is JSON-round-trippable.
The host injects `html` into a container, serves every manifest asset, emits tags only
for assets with `entry_point: true`, and honors each entry point’s `loading` value:
`stylesheet`, `module`, or `classic`. If `import_map` is non-empty, its mappings must be
installed before any module entry point.
Dependency-only assets and `resource` entries are served but do not receive direct
browser tags. There is no per-request mutation of global state.

### Asset Serving

KPress package assets live at `/kpress-static/v<version>/<rel_path>`. The host mounts a
route that calls `kpress.runtime.get_static_asset(rel_path)` and returns the resulting
`KPressAsset` (`content`, `media_type`, `etag`, `cache_control`). The runtime
guarantees:

- Path traversal is rejected (paths with `..` or absolute prefixes raise
  `KPressAssetNotFoundError`).
- Versioned URLs (`/kpress-static/v<version>/...`) return
  `cache-control: public, max-age=31536000` (long-lived, but **not** `immutable`);
  unversioned URLs return `no-cache`. The version segment is only a coarse fingerprint,
  so the host can revalidate against the ETag rather than being locked to stale bytes;
  see [Static Asset Caching](kpress-design.md#static-asset-caching) for the rationale.
- `etag` is content-stable; the host can honor `If-None-Match` (the route answers a
  matching conditional request with `304`).

A host that wants to point at a CDN-hosted KPress bundle passes a different
`asset_url_prefix` in `KPressRenderRequest`; KPress URL-builds against that prefix
without any code change.

### `postMessage` Protocol (Embedded Reader → Host)

When the reader runs inside an iframe (or any sandboxed host), `js/host.js` posts the
following messages to the parent window so the host can resize, expand, or close the
embedded surface:

| Message type | Payload | When |
| --- | --- | --- |
| `kpress:ready` | `{ id?, height }` | First paint settled; the host can size the iframe |
| `kpress:resize` | `{ id?, height }` | Reader content size changed (DOM mutation, font swap, viewport change) |
| `kpress:expand` | `{ id?, expanded: bool }` | User toggled the standalone expand control |
| `kpress:close` | `{ id?, reason: “control” | “escape” }` |  |

The host opts into Escape-to-close behavior; KPress does not assume it.
All messages include the document id when one was provided.

### Fragment Theme Ownership

Dynamic fragments carry no theme inputs or resolved theme state.
By default, `KPressRenderRequest(include_theme_resolver=False)` omits `theme.js`, so
loading every declared entry point cannot stamp `<html>`, read or write the
`kpress.theme` preference, or bind `prefers-color-scheme`. The host resolves its own
`system | light | dark` preference, stamps `data-kpress-resolved-theme="light|dark"` on
`:root` or a wrapper, and owns no-flash initialization.

Settings presentation is independent of resolver ownership.
If a fragment explicitly enables `widgets={"settings": "on"}`, the settings module and
its behavior-neutral controls are included, but `theme.js` is not.
A theme choice emits `theme:request` with `{mode: "system" | "light" | "dark"}`. The
host applies the request, then emits `theme:change` with `{mode, resolved}` so settings
and other presentation layers synchronize.
After mounting settings, the host also announces its current state once so the chooser
does not momentarily show its default:

```js
function applyHostTheme(mode) {
  const resolved = resolveHostTheme(mode);
  document.documentElement.dataset.kpressResolvedTheme = resolved;
  kpress.emit("theme:change", { mode, resolved });
}

kpress.on("theme:request", ({ mode }) => applyHostTheme(mode));
kpress.widgets.mount("settings", settingsElement, { choosers: ["theme"] });
applyHostTheme(readHostThemeMode());
```

Set `include_theme_resolver=True` only for an embedded surface where KPress should own
the root attributes, the `kpress.theme` storage key, and the OS-color-scheme listener.
Standalone pages make that choice automatically and retain their pre-paint bootstrap,
settings gear, and System/Light/Dark behavior.
`asset_policy="all"` remains the explicit complete-reader bundle and includes the
resolver regardless of feature flags; host-owned embeds should use the default `auto`
policy or `none`.

### Web Page Startup and Print

Use `render_page` or `build_site` when KPress owns the whole page.
The standard template resolves the theme in the head and uses the built-in palette’s
canvas color before the linked styles load. It loads the reader styles in manifest
order.
A site’s CSS can follow those styles.
Use ordinary document links for static navigation and stable, versioned URLs for shared
scripts, stylesheets, and fonts.
Use a local system font for navigation shared across routes so its geometry stays the
same when the webfont cache warms. Preload faces used by the document’s opening text
when the browser trace shows a paint or layout benefit.

When embedding `render_fragment`, the host owns the root canvas and any surrounding
layout. Resolve the host’s theme in the generated HTML or in a small synchronous head
script before painting the shell.
Set the root `color-scheme` to the resolved value and give the root an opaque screen
background. Use the same color in the startup and final styles. A fixed-light host can
set `color-scheme: light` directly in its critical CSS. Keep this startup CSS in the
head, keep the reader links render-blocking, and use the same theme on the incoming
document as on the outgoing one.
A persistent application shell can keep its canvas in place while swapping document
fragments.

Put screen scrolling, sticky chrome, and the canvas inside `@media screen`. For an
embedded print view, hide host navigation, release fixed heights and overflow, and let
KPress’s print stylesheet provide the paper palette and document layout.
Use the standard browser print dialog or KPress’s browser-backed PDF export.
Check a multi-page document in print preview and open an exported PDF. For screen
review, switch real routes with cold and warm caches and with a saved theme opposite the
OS preference. Hold the shared palette stylesheet to check the incoming canvas.

[Wrapped Site Example](../examples/README.md#2-wrapped-site-kpress-as-an-inner-library)
· [Rendering Review](design-publication-system.md#rendering-review) ·
[Cache Policy](design-publication-system.md#cache-policy)

### Print Profile Mapping

The host’s `view` (or explicit `profile`) maps to a KPress print profile via
`normalize_print_profile`. The accepted KPress profiles are
`{document, source, table, tree, plain}`. Host aliases that already work:

| Host view | KPress profile |
| --- | --- |
| `rendered`, `doc`, `markdown` | `document` |
| `text`, `code` | `source` |
| any unrecognized name | rejected with `KPressInvalidRequestError` |

The print profile drives `print.css` rules: `document` strips chrome and prepares for
A4/Letter pagination; `source` keeps line numbers and switches to mono; `table` / `tree`
reuse the source profile with structural overrides.
The host hides its own chrome (`.app-header`, `.tab-bar`, `.tree-pane`, `.file-header`)
via its own `@media print` rules.
KPress does not reach outside its `.kpress` container.

### Print Sans Faces and Host Weights

Under print the sans stack leads with the static `KPress Print Sans` instances rather
than the variable `Source Sans 3 Variable` used on screen, because Chromium’s PDF writer
draws a variable face at a non-default weight as outline paths instead of embedding it,
and a viewer that smooths embedded text leaves those paths thin.
The instances are modified versions of Source Sans 3 under a family name of KPress’s
own, which is what the OFL asks of a derived font whose original reserves its name.
The full argument and the measurements are in
[Print Sans Faces](kpress-design.md#print-sans-faces).
Four consequences for a host:

- **A host that keeps KPress’s weights has nothing to do.** The instances ship as
  package assets and `print-fonts.css` is part of the default stylesheet set, so linked
  and hashed builds carry them and print correctly.
- **A host that sets `--kpress-host-font-sans` must also set
  `--kpress-host-font-sans-print`.** The screen hook names the sans for both media, and
  under print it replaces the whole default list, static family included — a host’s own
  family is not overruled on paper.
  So a host that pins its own sans and stops there prints whatever that family prints,
  outline paths and all if it is a variable webfont, with no warning anywhere.
  Set the print hook to the host’s own instances, or to
  `"KPress Print Sans", <its own stack>` to keep KPress’s set in front of it.
- **A host that overrides the sans weight tokens** (`--kpress-font-weight-sans-regular`
  / `-medium` / `-bold`, or any `font-weight` of its own on a sans context) has two
  options. Instance its own set and declare it: load `devtools/instance_sans.py` by file
  path from a KPress checkout — it is a development tool and is not in the wheel — and
  install fontTools, which is its only dependency;
  `instance_face(variable, weight, family)` returns the woff2 bytes and
  `face_rule(weight, style, url, family)` the matching `@font-face` rule, for the
  weights in `WEIGHTS` crossed with the two styles in `STYLES`. `REGULAR_WEIGHT` reads
  the authoritative token from the checkout’s `style-tokens.css`; a host loading the
  tool by file path can use it for its own regular instances.
  Regular math is fixed to the generated weight.
  To change it together with prose, change that source token and regenerate both the
  instancer and metric tool as described in
  [Math Text Face](kpress-design.md#math-text-face).
  Declare those faces inside `@media print` after KPress’s stylesheets, under a family
  name of the host’s own (the same OFL obligation applies to the host’s derived files),
  and point `--kpress-host-font-sans-print` at it.
  Or skip the instancing and point `--kpress-host-font-sans-print` at a family the host
  already ships. A weight with no instance is not an error: CSS font matching falls to
  the nearest one KPress ships, so the printed page is a step off the screen rather than
  broken. The set now tops out at 650, so a host that raises
  `--kpress-font-weight-sans-bold` to 700 prints at 650 until it instances its own; the
  700 pair was dropped on 2026-09-07 because nothing in KPress requested it.
- **A host that inlines assets into one self-contained file** pays for faces that only a
  printed copy uses: twelve instances at about 15KB each, which base64 grows by a third.
  Supplying them at PDF time (linked assets for the print or export path, inlined assets
  for the page) is a supported choice: without them the printed sans falls back to the
  variable face and its outline paths, which is exactly the behavior before this
  feature.
- **A host that drives its own browser print** should let the print faces load before it
  prints. A face declared inside `@media print` starts loading only when print layout
  asks for it, and a face used by an `@page` margin box never enters
  `document.fonts.ready` at all, so a print issued right after the media switch draws
  before the instances arrive.
  After switching to print media, force layout, await `document.fonts.ready`, then
  `document.fonts.load` each family and weight pair the margin boxes name
  (`--kpress-font-sans` with `--kpress-font-weight-sans-regular`, and
  `--kpress-font-prose` with `--_kpress-font-weight-prose`, read from the root under
  print media) and await it again.
  `kpress.format.pdf.render_pdf` performs that KPress-owned font wait, with a 15-second
  recovery ceiling; an unavailable face falls back rather than certifying that the
  intended face loaded.
  A host using `render_pdf` must materialize required data, canvas, and prepared-math
  state into the input artifact before the call.
  Work triggered only after print media activates requires a host-driven browser export
  because `render_pdf` exposes no host-readiness callback.
  Skipping the wait is not a broken page: the faces carry `font-display: swap`, so what
  has not arrived falls back to the variable face and its outline paths.
  The same is true of a reader who prints from the browser’s own dialog, where nothing
  can wait on the host’s behalf.

### Static Export Seam

For “render this document into a publishable artifact” use cases, the host calls
`kpress.runtime.export_document(KPressExportRequest)` rather than `render_view`. The
current implementation supports the single-page export path.

| `KPressExportRequest` field | Choices | Meaning |
| --- | --- | --- |
| `path` | logical source path | Document identity and base directory for relative assets |
| `source_text` | text or `None` | Host-decoded document text; when omitted, KPress reads `path` as UTF-8 |
| `print_profile` | `document`/`source`/`table`/`tree`/`plain` | Same as the render contract |
| `export_mode` | `page` | Supported output shape. `single-file` fails explicitly; the other declared literals are reserved and do not yet select distinct implementations. |
| `asset_mode` | `linked` (default), `hashed` | Package-asset shape. The declared low-level `inline` mode is not self-contained and is not a supported portable export. |
| `optimize` | bool | Maps to `optimizer=full` when true |
| `destination` | path | Where to write the artifact; KPress derives a default from `path` if omitted |
| `extra_tags` | tag names | Additional pass-through tags admitted by the sanitizer |
| `extra_attributes` | attribute names | Additional inert attributes admitted on pass-through tags |

The dataclass also carries `kind`, `view`, and `theme_mode`; the current single-page
implementation does not use those fields.
PDF export is available through the local `kpress export --pdf` workflow, not through
this runtime request.
A host surfaces the returned build report or a typed publishing error to the user.

### Failure Modes the Host Must Handle

| Exception | Origin | Host response |
| --- | --- | --- |
| `KPressInvalidRequestError` | Malformed request (e.g. unknown print profile) | 400 with the underlying message |
| `KPressRenderError` | Render pipeline raised | 502 with diagnostics |
| `KPressAssetNotFoundError` | Asset path rejected as unsafe or missing | 404 |
| `KPressPublishError` | Static export cannot complete safely, including unsupported modes | Surface as an export failure |
| `KPressMissingOptionalDependencyError` | Requested optimizer or PDF dependency is unavailable | Surface as a setup error; do not silently downgrade |
| `KPressOptimizerError` | The selected optimizer fails | Surface as an export failure with the original diagnostic |

`KPressInvalidRequestError` is a `ValueError` subclass for ergonomic catching, but hosts
should catch it specifically rather than catching all `ValueError`s.

### Embedding Adapter Guidance

An embedding adapter should import `kpress.runtime` as a required dependency, translate
KPress exceptions only at an application boundary that needs application-specific error
types, serve the full asset closure, and keep host chrome outside the KPress fragment.
If an application deliberately makes KPress optional, its availability probe and
fallback are application-owned; KPress itself does not provide a fail-quiet adapter.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
