---
type: is
id: is-01m8wn8jn75qm646dbx2ewap94
title: Stabilize the first styled frame of the published KPress site
kind: bug
status: in_progress
priority: 1
version: 7
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-03T00:37:58.708Z
created_at: 2026-12-03T00:35:55.174Z
updated_at: 2026-12-03T01:39:11.985Z
started_at: 2026-12-03T00:37:53.792Z
---
Exercise cold CSS and late TOC inputs at the Pages subpath. Emit the default outline before binding, prioritize first-screen fonts, and use the same cache-aware preview for a downloaded artifact.

## Notes

PR #105 at f101fc2. Controlled first paint retains 23 TOC rows. A failed or blocked script restores the native outline, and the saved sans choice skips the extra serif hints. Browser CI passed 94 cases with one existing expected failure. https://github.com/jlevy/kpress/actions/runs/47012502001
