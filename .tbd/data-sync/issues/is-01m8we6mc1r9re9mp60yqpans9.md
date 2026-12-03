---
type: is
id: is-01m8we6mc1r9re9mp60yqpans9
title: Upgrade Flowmark and verify KPress document compatibility
kind: task
status: in_progress
priority: 2
version: 6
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
updated_at: 2026-12-03T01:39:12.727Z
started_at: 2026-12-02T22:37:50.920Z
---
Upgrade the pinned first-party formatter and generated skills. Verify canonical module, math, and core Markdown examples retain their meaning. Track any formatter-owned incompatibilities with reproducible evidence.

## Notes

PR #102 pins Python Flowmark 0.8.0 and preserves KPress syntax through formatting. The top layer uses a separate checked script lock for formatting and auditing. Hosted audits at f101fc2 covered the seven formatter packages with no known vulnerabilities or adverse statuses. Flowmark Rust #104 addresses #105 and #106. Python Flowmark #84 and #85 track adjacent footnote definitions and closing fences after lists. https://github.com/jlevy/kpress/actions/runs/47012502001/job/143933650279
