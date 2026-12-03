---
type: is
id: is-01m8wn8jn75qm646dbx2ewap94
title: Stabilize the first styled frame of the published KPress site
kind: bug
status: in_progress
priority: 1
version: 6
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-03T00:37:58.708Z
created_at: 2026-12-03T00:35:55.174Z
updated_at: 2026-12-03T01:04:56.105Z
started_at: 2026-12-03T00:37:53.792Z
---
Exercise cold CSS and late TOC inputs at the Pages subpath. Emit the default outline before binding, prioritize first-screen fonts, and use the same cache-aware preview for a downloaded artifact.

## Notes

Draft PR #105 at d277802 tops native stack #100. A held TOC script changed the baseline Design outline from 86 to 23 visible rows. The corrected publication has 23 before and after binding. Browser guards delay CSS, the TOC module and the reading font, and exercise warm navigation. The preview recorded zero transfers for 11 shared stylesheets and six shared fonts. The Combined sample preserves already-focused keyboard links when its definition preview attaches. The publication design specifies cache policy for Pages, configurable static hosts and dynamic rendering. All six hosted CI jobs passed with 92 browser tests passing and one existing expected failure. CI: https://github.com/jlevy/kpress/actions/runs/47007882490.
