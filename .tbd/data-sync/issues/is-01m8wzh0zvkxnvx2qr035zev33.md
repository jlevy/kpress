---
type: is
id: is-01m8wzh0zvkxnvx2qr035zev33
title: Keep the KPress canvas steady during document navigation
kind: bug
status: closed
priority: 1
version: 8
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: null
review_changed_at: 2026-12-03T04:31:14.855Z
created_at: 2026-12-03T03:35:17.754Z
updated_at: 2026-12-03T04:31:14.855Z
started_at: 2026-12-03T03:47:37.162Z
closed_at: 2026-12-03T04:31:14.854Z
close_reason: Reviewed, merged, and verified on the live GitHub Pages site
resolution: null
duplicate_of: null
---
Production report: the white page canvas fades dark and back to light while clicking document tabs. Isolate native handoff, early scheme and background, and stylesheet timing. Preserve plain navigation and verify browser frames under delayed CSS.

## Notes

PR #106 merged into main at c0a587d after the senior and performance reviews, Astra follow-up at df2af22, and seven passing checks. GitHub Pages workflow 47035549271 deployed the merged tree. The signed-off Pages archive contains 131 files across 48 routes, with 1,713 same-site references verified. Eight public responses matched the deployed artifact byte for byte, including the homepage, Design, math views, print CSS, palette CSS, and serif font. Public responses carried ETags and max-age=600. https://jlevy.github.io/kpress/
