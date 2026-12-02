---
type: is
id: is-01m8tqmawcwdsd3jzp2dd3ywy6
title: Adopt the shared k-block language and verify module composition
kind: task
status: in_progress
priority: 1
version: 5
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies:
  - type: blocks
    target: is-01m8ts3j53b32chxwqhjky1mxv
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-02T06:50:32.151Z
created_at: 2026-12-02T06:38:48.695Z
updated_at: 2026-12-02T07:05:16.120Z
started_at: 2026-12-02T06:44:16.229Z
---
Replace alpha colon fences and inline attrs with standalone and inline paired k-block, document the shared grammar and ownership, and verify plain, device, glossary and mixed module samples and predecessor parity.

## Notes

KPress #98 at 1e7de36 passed all six jobs, including the five-page browser demo. The plan and code use one paired-tag language and preserve the predecessor capability map. Ojoshe #14 at 97f6a4d passed all four jobs, retained its host fold controller, and verified 20 glossary links, 1,099 same-origin links/assets and zero module diagnostics. Thinking #15 at c2846d0 rebuilt both PDFs, web editions and standalone copies on the same KPress pin, preserving all existing HTML IDs and 53 plus 14 unique glossary destinations. Guided reviews are updated. Editorial grammar choices and the touch-preview comparison remain graduation work.
