---
type: is
id: is-01m8wzh0zvkxnvx2qr035zev33
title: Keep the KPress canvas steady during document navigation
kind: bug
status: in_progress
priority: 1
version: 3
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
created_at: 2026-12-03T03:35:17.754Z
updated_at: 2026-12-03T03:49:40.413Z
started_at: 2026-12-03T03:47:37.162Z
---
Production report: the white page canvas fades dark and back to light while clicking document tabs. Isolate native handoff, early scheme and background, and stylesheet timing. Preserve plain navigation and verify browser frames under delayed CSS.

## Notes

Draft PR #106 at c2fe83a makes the root canvas opaque using the resolved startup scheme before style-tokens.css loads. On a dark system with saved Light, the Overview-to-Design browser probe changed from transparent rgba(0, 0, 0, 0) to white rgb(255, 255, 255) before the palette was available. 119 focused local tests passed. Chromium/WebKit delayed-palette CI and Pages packaging are running. https://github.com/jlevy/kpress/pull/106
