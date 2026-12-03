---
type: is
id: is-01m8wzh0zvkxnvx2qr035zev33
title: Keep the KPress canvas steady during document navigation
kind: bug
status: in_progress
priority: 1
version: 5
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
updated_at: 2026-12-03T03:59:23.647Z
started_at: 2026-12-03T03:47:37.162Z
---
Production report: the white page canvas fades dark and back to light while clicking document tabs. Isolate native handoff, early scheme and background, and stylesheet timing. Preserve plain navigation and verify browser frames under delayed CSS.

## Notes

PR #106 at c2fe83a keeps the standalone canvas opaque before style-tokens.css loads. On a dark system with Light saved, a browser probe at the incoming page showed transparent background before the fix and opaque white after it. Hosted Chromium and WebKit tests independently passed with delayed palette CSS. 96 browser tests passed, one expected failure. All seven checks passed after rerunning the Python 3.13 leg. The Pages preview matches all 131 source files across 48 routes. Owner review and production deployment remain pending. https://github.com/jlevy/kpress/pull/106
