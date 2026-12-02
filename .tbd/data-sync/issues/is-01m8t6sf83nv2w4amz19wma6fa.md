---
type: is
id: is-01m8t6sf83nv2w4amz19wma6fa
title: kpress.definitions alpha previews
kind: task
status: in_progress
priority: 1
version: 4
delegate: codex@spud10.local
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
created_at: 2026-12-02T01:44:31.235Z
updated_at: 2026-12-02T03:26:38.781Z
started_at: 2026-12-02T01:59:02.701Z
---
Page-local sanitized preview pool plus independently loaded ESM behavior with accessible nonmodal panel; zero cost on pages without eligible links.

## Notes

Codex took over locally at PR #98 head 5c8dbde. Commit 9e99834 on codex/kpress-consolidation removes stale listeners and queued hovers at teardown and preserves outside-click dismissal across roots. All 299 Vitest tests passed with the pinned toolchain in the in-memory threads pool. TypeScript and Biome checks passed. The external scratch volume is absent, so the real-browser release check is pending. Original PR #98 is still draft; this commit is local.
