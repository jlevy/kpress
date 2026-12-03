---
type: is
id: is-01m8wzh0zvkxnvx2qr035zev33
title: Keep the KPress canvas steady during document navigation
kind: bug
status: in_progress
priority: 1
version: 18
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-03T06:05:27.910Z
created_at: 2026-12-03T03:35:17.754Z
updated_at: 2026-12-03T07:24:09.124Z
started_at: 2026-12-03T03:47:37.162Z
closed_at: null
close_reason: null
resolution: null
duplicate_of: null
---
Production report: the white page canvas fades dark and back to light while clicking document tabs. Isolate native handoff, early scheme and background, and stylesheet timing. Preserve plain navigation and verify browser frames under delayed CSS.

## Notes

The owner still sees navigation color shifts on the live release of PR #106. The released fix establishes the incoming CSS canvas and preserves print; the original verification did not record pixels during browser navigation. Live Squares uses document scrolling with a page-colored sticky header. KPress scrolls an inner pane and paints the root in the head. Both use ordinary links, moderate prerendering, render-blocking styles, the identical KPress canvas colors, and Pages caching. Squares bundles its reader CSS and prerenders page URLs; KPress uses separate versioned reader styles and prerenders navigation links. Built-in browser access was unavailable, so a 4.1s side-by-side headless Chrome 152 compositor recording used isolated profiles, saved Light, emulated dark OS, 1080 by 680 CSS pixels per view, and a quarter-speed click interval. The recording shows Overview to Design and Squares Overview to News. The sampled KPress gutters stayed near white (luma 248–255) and no dark viewport frame was reproduced in that capture. Chrome retained the prior KPress content until the incoming frame around 330 ms in this single take. This Chrome content capture does not cover the owner's native browser window. Reproduce in the affected browser and A/B the root and inner scroll ownership before changing the default shell.

Square Math history follow-up: #341 moved repeated 1.8 MB inlined designs to shared content-hashed files, with reported warm first paint about 900 ms to 170–350 ms. #442's 29a79cd added first-screen emphasis preloads and metric-matched sans fallback to address reproduced layout shifts. #462 deferred header sizing until ResizeObserver, removed an inherited offset write, and restored the header baseline after native fragment arrival. #740 retained native navigation and allowed page-only moderate prerender, measured with DevTools detached, caught a broad rule fetching an 8 MB SVG, and deferred cross-document transitions after a headless first-frame regression. #255's ea788279 paired document scrolling with moving data-kpress-viewport from main to html for TOC and popovers. #788 used one-script controls to identify startup layout work. Inspecting the existing KPress filmstrip at 1080 px found the tab strip border narrowed 576 to 554 px while the canvas remained near white. The cause of that observed layout change and the owner's full-window color shift remain unverified. Astra recommends keeping native links and shared assets, separating non-prerendered crossings from confirmed activation, checking actual fonts and header geometry, and testing root scrolling independently before changing the default. A native whole-window capture is needed for the reported color symptom.

Implemented and tested on draft PR #107 at 8cf9ed6. At 1080 px with a controlled 500 ms cold Source Sans font delay, released tabs shrank from 576.77 to 553.44 px. Patched tabs held 606.80 px and the chooser held 237.70 px. The document-scroll variant also held geometry and showed no additional benefit in this comparison, so the fix targets the navigation font and the built-in early canvas rules. Both phases use the same canonical CSS for the built-in canvas. Exact Pages archive 15690043126 matches 131 files and 48 routes, including 1,713 same-site references. All seven applicable checks passed, including 102 browser tests with one existing expected failure. Retry required for the intermittent unrelated Planetaire font request, tracked as kpr-hymu. The PR is awaiting review. The reported native-window color shift has not been reproduced in Chromium content capture. https://github.com/jlevy/kpress/pull/107

Owner narrowed the intermittent light flash on the PR #107 localhost preview to Overview → Design. Design → Devices appears cleaner. Both routes load the same ordered set of 11 stylesheets. Design HTML is 316,332 bytes with about 4,116 elements, Devices 51,725 bytes with about 751 elements, and Overview 27,990 bytes with about 302 elements. Isolated Chromium captures of both real clicks in saved Light and Dark (opposite the emulated OS scheme) found stable measured tab and chooser bounds and steady post-click canvas gutter samples (white 255 or dark 20 luma). Both destinations fired identical transitions on an active TOC link only, for background-color, border-left-color and color. No authored page transition declarations. Neither recorded click activated prerendering. The native in-app browser tab could not be accessed by the browser tool, so its intermittent light frame remains unreproduced. The page size difference is a route characteristic, not causal evidence.

Owner now reports a text fade between every tab in Arc and clean navigation in Safari. Reviewed Chromium's native Paint Holding, same-origin moderate prerender, and CSS Fonts font-display. Controlled Overview to Design in isolated Chromium with a 1.4 s delay of the regular PT Serif asset and otherwise identical pages: at the first captured Design paragraph after browser paint, block had 0 foreground pixels and swap had 10,869; after the font loaded both had 11,322. The measured paragraph box remained 133 px tall throughout both variants. This demonstrates a content-level invisible-font frame under delay, separate from confirmation in the owner's Arc profile. A local no-delay preview changes PT Serif and Source Sans 3 text faces to swap and leaves print and math font declarations untouched. Keep native same-origin anchors and browser paint holding, compare actual Arc behavior before promoting the font-policy preview, and measure wrap/CLS and print for a shared default change. https://developer.chrome.com/blog/paint-holding/ https://drafts.csswg.org/css-fonts-4/#font-display-desc

Browser comparison reported by the owner: standard Chrome and Safari render smoothly; Arc visibly fades the page on each click; the ChatGPT in-app browser shows an intermittent effect. Similar Chrome and Arc engines do not prove identical compositor or profile behavior; the Arc trigger is not verified. The owner prefers avoiding visible fallback fonts and prioritizing Chrome and Safari. Keep PR #107's bundled reader font policy and native navigation. The swap preview remains an isolated diagnostic, not the proposed default. Existing warm navigation checks cover reuse of shared styles and fonts. No Arc-specific workaround requested.
