---
type: is
id: is-01m8wfv3arfh7fw3h82g79qqaj
title: Make expand and collapse standard for nested tables of contents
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
review_changed_at: 2026-12-02T23:12:23.655Z
created_at: 2026-12-02T23:01:10.615Z
updated_at: 2026-12-02T23:40:09.282Z
started_at: 2026-12-02T23:01:38.413Z
---
Restore the TOC expand/collapse control in the explainer and use the standard KPress TOC interaction without creating an initial layout shift.

## Notes

Draft #103 defaults to Adaptive and opens only the current section. The control switches between Adaptive and Expanded. Python, YAML and dynamic hosts can select Collapsed or Expanded initially. Squares reference pinned KPress 515f4a08 and followed its active section with no host override.
