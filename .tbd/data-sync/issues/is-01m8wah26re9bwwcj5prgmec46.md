---
type: is
id: is-01m8wah26re9bwwcj5prgmec46
title: Stabilize publication tab navigation and remove the TOC frame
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
review_changed_at: 2026-12-02T21:57:27.159Z
created_at: 2026-12-02T21:28:18.903Z
updated_at: 2026-12-02T21:57:27.159Z
started_at: 2026-12-02T21:39:13.857Z
---
Use stable server-rendered chrome and Squares-style navigation prerendering, center the chooser, and keep TOC framing optional through CSS. Verify desktop and narrow layouts and no-script navigation.

## Notes

PR #101 uses server-rendered native navigation, versioned blocking publication CSS, revalidated stable asset names, a prepaint canvas, and font-independent header tracks. Astra reviewed Squares and Metabrowser, found the fallback wrap thresholds, and checked GET/HEAD/304 behavior. Local Chrome warm CSS and font bodies 407069 to 102200 bytes, CLS .0168 to 0 on the asset-delivery revision. The publication design explains static, fragment, and SSR boundaries. Validate the public host and CDN separately when Pages is enabled. Squares review found no related actionable defect. Metabrowser tracked its distinct system-font hint issue in #1019.
