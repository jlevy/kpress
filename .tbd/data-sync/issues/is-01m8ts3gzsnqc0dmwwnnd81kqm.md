---
type: is
id: is-01m8ts3gzsnqc0dmwwnnd81kqm
title: Record the KPress module language and composition decisions
kind: task
status: in_progress
priority: 1
version: 5
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-02T07:05:26.352Z
created_at: 2026-12-02T07:04:35.065Z
updated_at: 2026-12-02T07:10:52.638Z
started_at: 2026-12-02T07:05:21.689Z
---
The alpha uses one paired <k-block> grammar for new modules and reserves k-* for future specs. The tag replaces the module colon fences and attributed device spans. Existing core Markdown containers were outside this migration. Reserve term and glossary for Definitions. The device module claims cataloged kinds, while explicit raw k-block admission preserves host-owned uncataloged controls. Use file-to-file source adapters, one renderer, per-page asset selection, and stable authored IDs. Unpaired source follows normal HTML fallback. Bound structural nesting to 32 levels and document HTML line-ending normalization. The verified runtime is KPress #98 at 1e7de36, with Ojoshe #14 at 97f6a4d and Thinking #15 at c2846d0. Reopen a choice only when a supported case requires it. Track stable-contract promotion separately.

## Notes

The decision record is linked from the current plan spec on KPress PR #98 at 05fe2a8. The distinct implementation queue carries tentative grammar, touch or export UI/API directions and acceptance checks. This is the record of approved alpha scope and reviewed working choices, not a stable-contract release.
