---
type: is
id: is-01m8tqmawcwdsd3jzp2dd3ywy6
title: Adopt the shared k-block language and verify module composition
kind: task
status: in_progress
priority: 1
version: 3
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-02T06:50:32.151Z
created_at: 2026-12-02T06:38:48.695Z
updated_at: 2026-12-02T06:50:32.151Z
started_at: 2026-12-02T06:44:16.229Z
---
Replace alpha colon fences and inline attrs with standalone and inline paired k-block, document the shared grammar and ownership, and verify plain, device, glossary and mixed module samples and predecessor parity.

## Notes

PR #98 at 1e7de36 uses the shared paired k-block source grammar. The rewritten plan maps predecessor capabilities and intentional boundaries, the module designs live beside their code, and the five demo pages exercise plain Markdown, each module, and composition. All six KPress CI jobs passed. Thinking #15 was rebuilt on the exact pin and preserved its HTML IDs and 53 plus 14 unique glossary destinations. Ojoshe integration is in progress.
