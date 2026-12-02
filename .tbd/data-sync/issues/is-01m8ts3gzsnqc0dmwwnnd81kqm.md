---
type: is
id: is-01m8ts3gzsnqc0dmwwnnd81kqm
title: Record the KPress module language and composition decisions
kind: task
status: in_progress
priority: 1
version: 4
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
updated_at: 2026-12-02T07:09:24.023Z
started_at: 2026-12-02T07:05:21.689Z
---
Accepted for the alpha: use one paired <k-block> source grammar for new modules; reserve k-*; retire the module colon fences and device spans; keep the existing core Markdown containers outside this migration. Reserve term and glossary for Definitions. Claim cataloged device kinds; explicit raw k-block admission preserves host-owned uncataloged controls. Keep file-to-file source adapters, one renderer and per-page asset selection. Use stable authored IDs, normal HTML fallback for unpaired source, a 32-level structural bound and HTML line-ending normalization. Evidence: KPress #98 at 1e7de36, Ojoshe #14 at 97f6a4d and Thinking #15 at c2846d0. Reopen a choice only if a new supported case requires it. The separate graduation bead owns public-contract promotion.

## Notes

The decision record is linked from the current plan spec on KPress PR #98 at 05fe2a8. The distinct implementation queue carries tentative grammar, touch or export UI/API directions and acceptance checks. This is the record of approved alpha scope and reviewed working choices, not a stable-contract release.
