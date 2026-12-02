---
type: is
id: is-01m8wh4s9myz79emsfzzkn270t
title: Unify KPress and explainer interaction colors and CSS ownership
kind: bug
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
review_changed_at: 2026-12-02T23:40:11.189Z
created_at: 2026-12-02T23:23:56.589Z
updated_at: 2026-12-02T23:40:11.189Z
started_at: 2026-12-02T23:26:54.943Z
---
Trace the core reader and publication CSS in load order. Use the core palette roles for hover and selected states across TOC, settings, and navigation. Keep the website stylesheet limited to publication-specific rules and document the ownership in both layers.

## Notes

Draft #103 documents palette groups and cascade ownership in the CSS and the design. A single theme accent drives shared interaction fills, focus, and the active TOC edge. Core provides the standalone canvas and the site imports it.
