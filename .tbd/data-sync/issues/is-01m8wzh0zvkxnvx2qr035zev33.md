---
type: is
id: is-01m8wzh0zvkxnvx2qr035zev33
title: Keep the KPress canvas steady during document navigation
kind: bug
status: in_progress
priority: 1
version: 6
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-03T03:59:23.647Z
created_at: 2026-12-03T03:35:17.754Z
updated_at: 2026-12-03T04:15:07.515Z
started_at: 2026-12-03T03:47:37.162Z
---
Production report: the white page canvas fades dark and back to light while clicking document tabs. Isolate native handoff, early scheme and background, and stylesheet timing. Preserve plain navigation and verify browser frames under delayed CSS.

## Notes

PR #106 at df2af22 extends the opaque startup canvas to the shared standalone renderer and the maintained fragment-host example. Screen scrolling is confined to screen media, and print applies the paper palette to the page shell and article. The operations guide, mirrored using-kpress skills, and explainer plan record the recommended startup, cache, and print checks. Astra follow-up found no remaining blockers. All seven applicable checks passed. Hosted browser job 144002865226 reports 99 passed and one existing expected failure, including held-palette navigation and a multi-page PDF. Pages archive 15683299888 matches all 131 source files across 48 pages. PR review and production deployment remain pending. https://github.com/jlevy/kpress/pull/106
