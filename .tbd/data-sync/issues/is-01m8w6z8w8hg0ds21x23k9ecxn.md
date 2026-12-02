---
type: is
id: is-01m8w6z8w8hg0ds21x23k9ecxn
title: Verify the explainer chooser, source fidelity and live examples
kind: task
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
review_changed_at: 2026-12-02T21:07:00.919Z
created_at: 2026-12-02T20:26:10.183Z
updated_at: 2026-12-02T21:07:00.919Z
started_at: 2026-12-02T20:29:17.958Z
---
Verify source selection, raw reference fidelity, linked assets and source routes. Exercise the chooser without scripts, narrow browser layout, the native fold and term previews. Launch the built page in the default browser.

## Notes

All six hosted checks passed on PR #101 at 4f15571. Browser coverage includes centered wide-page geometry, narrow chooser, keyboard focus, technique examples and highlighted source without JavaScript. The local crawl resolved 51 HTML pages without broken local links. Inspected the 133-entry Pages archive from CI run 46969813213.
