---
type: is
id: is-01m8ts3jt13jn08za0r6dd9shd
title: Measure cold-cache transfer and request costs for the modules
kind: task
status: open
priority: 2
version: 2
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
labels: []
dependencies:
  - type: blocks
    target: is-01m8ts3k54bz2xajenpn5bpxnp
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
created_at: 2026-12-02T07:04:36.928Z
updated_at: 2026-12-02T07:05:16.453Z
---
Compare byte-identical unused HTML/manifests, loaded resource sizes and network requests with modules disabled, enabled but unused, and consumed in a mixed site. Use fresh browser contexts, identical optimization settings, fixed mode and outputs, and exclude unrelated font/browser noise. Test removing the last recognized use and a page with core tooltips. Capture asset paths, resource hashes, import/preload entries and exact revision. Zero incremental requests and bytes when unused are the acceptance criteria.
