---
type: is
id: is-01m8xda0121g6vbe2pqvfzp5e3
title: Consolidate the KPress Features guide and live samples
kind: feature
status: in_progress
priority: 1
version: 3
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
hold: null
hold_until: null
created_at: 2026-12-03T07:36:07.455Z
updated_at: 2026-12-03T07:56:08.378Z
started_at: 2026-12-03T07:36:19.210Z
---
Publish one maintained author guide with live sample documents and a project GitHub link. Preserve direct module routes and all three format views.

## Notes

PR #108 is layer 2 of GitHub stack #109 above #107. The guide embeds same-origin previews from canonical Markdown with lazy disclosure and exact source views. Mermaid uses a drawing generated with locked Mermaid 12.3.0 plus the original fence, so the site does not need an additional build or runtime dependency. The publication title uses the local navigation face so cold font loads cannot move the format chooser. Astra review A found no remaining issues at be4461b.
