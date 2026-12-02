---
type: is
id: is-01m8wah26re9bwwcj5prgmec46
title: Stabilize publication tab navigation and remove the TOC frame
kind: task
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
review_changed_at: 2026-12-02T21:57:27.159Z
created_at: 2026-12-02T21:28:18.903Z
updated_at: 2026-12-02T22:08:33.458Z
started_at: 2026-12-02T21:39:13.857Z
---
Use stable server-rendered chrome and Squares-style navigation prerendering, center the chooser, and keep TOC framing optional through CSS. Verify desktop and narrow layouts and no-script navigation.

## Notes

PR #101 applies complete server-rendered navigation, versioned blocking CSS, revalidated stable URLs, a prepaint canvas, and measured container-width tracks. Astra traced Squares and Metabrowser, verified GET/HEAD/304 and measured enough text width for fallback and platform fonts. Two local Chrome desktop comparisons reduced warm CSS and font response bodies from 407069 to 102200 bytes. At 539px with a 500ms UI-font delay, baseline chooser y changed 140 to 108px, whereas the final chooser stayed at y=140px and warm-navigation CLS fell from .383 to 0. Timings are local and the target host needs its own measurement once Pages is enabled. Static, fragment, and SSR host practices are documented. Squares had no confirmed related defect. Metabrowser’s distinct System-mode preload defect is addressed in #1019.
