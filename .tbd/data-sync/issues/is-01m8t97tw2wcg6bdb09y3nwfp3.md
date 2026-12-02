---
type: is
id: is-01m8t97tw2wcg6bdb09y3nwfp3
title: Native fold support for devices
kind: feature
status: in_progress
priority: 2
version: 5
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-02T03:56:12.309Z
created_at: 2026-12-02T02:27:19.042Z
updated_at: 2026-12-02T07:03:55.261Z
started_at: 2026-12-02T07:03:55.261Z
---
Obsidian +/- callouts fold. ojoshe enhances .kpress-device[data-st-fold] itself. Consider a native fold (details/summary or a KPress behavior) with print and no-JS expansion.

## Notes

ojoshe's host-side fold toggle broke when the device label became kind + separator + title (fixed host-side with a wrapping row). Folds stay fragile while they live outside KPress; native support would remove that coupling.
