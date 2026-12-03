---
type: is
id: is-01m8w7gj7y81qqgrfxcd72reqw
title: Stage the KPress explainer as a reviewable Pages homepage
kind: task
status: closed
priority: 1
version: 10
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
review: null
review_changed_at: 2026-12-03T03:23:38.463Z
created_at: 2026-12-02T20:35:36.825Z
updated_at: 2026-12-03T03:23:38.463Z
started_at: 2026-12-02T20:37:39.180Z
closed_at: 2026-12-03T03:23:38.462Z
close_reason: Merged, deployed from main, and verified publicly through the GitHub Pages URL.
resolution: null
duplicate_of: null
---
Prepare a project-subpath-safe Pages homepage, the PR review artifact, and a manual deployment workflow for main. Record rollout steps and keep the stack available for review.

## Notes

Native stack #100 merged into main at 0a8b6baa191a52bef485bccb15fcb1573a03d9a4. GitHub Actions deployed the reviewable package publicly at https://jlevy.github.io/kpress/ in run 47026855221. The github-pages environment accepts only main. All 48 live HTML routes match the deployment archive. The live Math chooser worked in Rendered, Source, and HTML. The sampled HTML, stylesheet, and WOFF2 font carried max-age=600 and valid ETags that returned 304. Deployment: https://github.com/jlevy/kpress/actions/runs/47026855221.
