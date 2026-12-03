---
type: is
id: is-01m8wfv2nc169n0zrsqammbey7
title: Place the publication controls in the site header
kind: bug
status: closed
priority: 2
version: 8
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: null
review_changed_at: 2026-12-03T17:50:18.869Z
created_at: 2026-12-02T23:01:09.932Z
updated_at: 2026-12-03T17:50:18.869Z
started_at: 2026-12-02T23:01:38.380Z
closed_at: 2026-12-03T17:50:18.868Z
close_reason: "Fixed in PR #108 with a verified Pages artifact."
resolution: null
duplicate_of: null
---
Keep GitHub, PDF, and contrast together in the normal header layout, following the Squares site. Keep the action row clear of the reading area when scrolling and let it wrap alongside navigation at narrow widths.

## Notes

The previous viewport inset solution was superseded by the normal-flow Squares-style header in PR #108, commit 399d931. Chromium verified menu placement, scrolling, and stable widget startup at phone through desktop widths. Astra signed off and all seven applicable hosted checks passed.
