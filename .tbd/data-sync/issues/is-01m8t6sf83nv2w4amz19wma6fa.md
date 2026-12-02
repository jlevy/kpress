---
type: is
id: is-01m8t6sf83nv2w4amz19wma6fa
title: kpress.definitions alpha previews
kind: task
status: in_progress
priority: 1
version: 3
delegate: codex@spud10.local
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
created_at: 2026-12-02T01:44:31.235Z
updated_at: 2026-12-02T03:25:17.637Z
started_at: 2026-12-02T01:59:02.701Z
---
Page-local sanitized preview pool plus independently loaded ESM behavior with accessible nonmodal panel; zero cost on pages without eligible links.

## Notes

Codex took over the preview review on local branch codex/kpress-consolidation from PR #98 head 5c8dbde. The branch fixes stale listeners and queued hovers after teardown, and preserves outside-click dismissal across separate roots. Three reproductions pass against the project-pinned Happy DOM version. TypeScript and Biome pass. The project Vitest and browser runs need the external scratch volume or CI on the fix.
