---
type: is
id: is-01m8t97tw2wcg6bdb09y3nwfp3
title: Native fold support for devices
kind: feature
status: open
priority: 2
version: 3
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
review: pending
review_changed_at: 2026-12-02T03:56:12.309Z
created_at: 2026-12-02T02:27:19.042Z
updated_at: 2026-12-02T03:56:12.309Z
---
Obsidian +/- callouts fold. ojoshe enhances .kpress-device[data-st-fold] itself. Consider a native fold (details/summary or a KPress behavior) with print and no-JS expansion.

## Notes

ojoshe's host-side fold toggle broke when the device label became kind + separator + title (fixed host-side with a wrapping row). Folds stay fragile while they live outside KPress; native support would remove that coupling.
