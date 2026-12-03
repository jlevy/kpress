---
type: is
id: is-01m8w7gj7y81qqgrfxcd72reqw
title: Stage the KPress explainer as a reviewable Pages homepage
kind: task
status: in_progress
priority: 1
version: 7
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
updated_at: 2026-12-03T01:02:31.927Z
started_at: 2026-12-02T20:37:39.180Z
---
Prepare a project-subpath-safe Pages homepage, the PR review artifact, and a manual deployment workflow for main. Record rollout steps and keep the stack available for review.

## Notes

Draft PR #104 packages each pull request and restricts public deployment to a manual main-branch dispatch. The current stack top is #105. Pages archive 15673731517 matched all 131 files from an independent source build, including 48 HTML routes and 1,757 references under /kpress/. Production Pages is disabled. The launch runbook records the Pages source setting, manual dispatch and post-deploy checks for HTML, CSS and font cache headers.
