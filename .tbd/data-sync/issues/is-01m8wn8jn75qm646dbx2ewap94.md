---
type: is
id: is-01m8wn8jn75qm646dbx2ewap94
title: Stabilize the first styled frame of the published KPress site
kind: bug
status: in_progress
priority: 1
version: 4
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
updated_at: 2026-12-03T00:37:58.708Z
started_at: 2026-12-03T00:37:53.792Z
---
Exercise cold CSS and late TOC inputs at the Pages subpath. Emit the default outline before binding, prioritize first-screen fonts, and use the same cache-aware preview for a downloaded artifact.

## Notes

Draft PR #105 tops stack #100. At the same controlled delays, the archived Design page painted 86 TOC rows and settled at 23 after binding. The corrected preview had 23 rows before and after binding. The cold CI test holds CSS and the TOC module, and the warm test checks stylesheet cache reuse. The shared preview serves unpacked Pages artifacts with HTTP validators and immutable versioned assets.
