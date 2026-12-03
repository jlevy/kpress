---
type: is
id: is-01m8wzh0zvkxnvx2qr035zev33
title: Keep the KPress canvas steady during document navigation
kind: bug
status: in_progress
priority: 1
version: 11
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: null
review_changed_at: 2026-12-03T04:39:50.625Z
created_at: 2026-12-03T03:35:17.754Z
updated_at: 2026-12-03T04:39:56.085Z
started_at: 2026-12-03T03:47:37.162Z
closed_at: null
close_reason: null
resolution: null
duplicate_of: null
---
Production report: the white page canvas fades dark and back to light while clicking document tabs. Isolate native handoff, early scheme and background, and stylesheet timing. Preserve plain navigation and verify browser frames under delayed CSS.

## Notes

Reopened after the owner still saw color shifts when clicking tabs on the deployment of PR #106. Previous verification established the incoming DOM canvas, print behavior, and live archive integrity. It did not capture native navigation frames. Public Square Math Overview and News use the outer document as the scroll viewport, override html/body and main height/overflow, and retain a page-colored sticky header. KPress Overview and Design use a fixed viewport inside main, paint its root explicitly from the resolved scheme, and keep separate fingerprinted reader styles. Both use ordinary links, moderate prerender, render-blocking styles, and Pages caching; Squares bundles the reader CSS and prerenders page URLs, while KPress prerenders document/samples/format links. Built-in browser access was unavailable during the comparison. Next evidence: compare filmstrips in the same browser and saved theme on both sites, then A/B the root versus inner viewport on KPress without changing fonts, colors, or prerender settings. Record whether the shift affects the canvas, header, or content before changing the default shell.
