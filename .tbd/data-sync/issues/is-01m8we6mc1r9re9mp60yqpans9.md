---
type: is
id: is-01m8we6mc1r9re9mp60yqpans9
title: Upgrade Flowmark and verify KPress document compatibility
kind: task
status: in_progress
priority: 2
version: 4
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-02T22:44:31.373Z
created_at: 2026-12-02T22:32:31.357Z
updated_at: 2026-12-02T22:44:31.373Z
started_at: 2026-12-02T22:37:50.920Z
---
Upgrade the pinned first-party formatter and generated skills. Verify canonical module, math, and core Markdown examples retain their meaning. Track any formatter-owned incompatibilities with reproducible evidence.

## Notes

Draft PR jlevy/kpress#102 pins Flowmark Python 0.8.0 with exact release runtime constraints, refreshes both generated repo skills, includes canonical example docs in formatting, and checks KPress HTML before and after a formatting round trip. Python preserves the quoted device, while Rust 0.4.0 changes nested containers. Flowmark Rust #105 and #106 explain the two bugs and are covered by upstream draft #104. Flowmark #84 and #85 explain adjacent footnotes and colon closures after a list. KPress uses ordinary blank lines to preserve those boundaries. All maintained examples and the curated showcase were probed for semantic preservation.
