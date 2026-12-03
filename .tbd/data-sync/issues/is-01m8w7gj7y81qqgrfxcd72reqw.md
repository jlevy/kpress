---
type: is
id: is-01m8w7gj7y81qqgrfxcd72reqw
title: Stage the KPress explainer as a reviewable Pages homepage
kind: task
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
review_changed_at: 2026-12-02T21:02:06.688Z
created_at: 2026-12-02T20:35:36.825Z
updated_at: 2026-12-03T00:25:22.385Z
started_at: 2026-12-02T20:37:39.180Z
---
Prepare a project-subpath-safe Pages homepage, the PR review artifact, and a manual deployment workflow for main. Record rollout steps and keep the stack available for review.

## Notes

Draft PR #104 is the final layer of native stack #100. The workflow packages the site for each draft and deploys only on a manual dispatch from main. Astra independently reproduced all 131 files. Local validation checked 48 routes, 1,673 references under /kpress/, and browser navigation across the Math sample formats. GitHub Pages source enablement and the first deployment follow stack review.
