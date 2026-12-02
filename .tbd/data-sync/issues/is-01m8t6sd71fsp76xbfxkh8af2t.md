---
type: is
id: is-01m8t6sd71fsp76xbfxkh8af2t
title: "Module seam: RenderOptions.modules with usage facts and page-scoped assets"
kind: task
status: in_progress
priority: 1
version: 4
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: claude-code@vm
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-02T03:56:12.308Z
created_at: 2026-12-02T01:44:29.153Z
updated_at: 2026-12-02T05:14:25.682Z
started_at: 2026-12-02T01:45:46.291Z
---
Small internal protocol so an opt-in module can register Markdown syntax, record usage facts on DocumentTree, and contribute a feature asset manifest only on consuming documents; zero bytes on unrelated pages; kpress.yml format.modules.
