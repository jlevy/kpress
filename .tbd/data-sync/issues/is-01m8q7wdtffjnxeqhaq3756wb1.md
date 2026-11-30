---
type: is
id: is-01m8q7wdtffjnxeqhaq3756wb1
title: Dock the table of contents when the default reading layout fits
kind: feature
status: closed
priority: 2
version: 4
refs:
  - kind: pr
    url: https://github.com/jlevy/kpress/pull/86
    at: 2026-11-30T22:15:44.002Z
delegate: codex@spud10
labels: []
dependencies: []
hold: null
hold_until: null
created_at: 2026-11-30T22:05:53.357Z
updated_at: 2026-11-30T22:21:20.218Z
started_at: 2026-11-30T22:12:55.013Z
closed_at: 2026-11-30T22:21:20.216Z
close_reason: "KPress PR #86 merged as 071219694b16baf2780ec941bb7c71c44b22b75e after review, native WebKit and Chromium layout validation, and all six checks in CI 46525164675."
resolution: null
duplicate_of: null
---
Move the docked rail from 75 rem of pane width to 70 rem. The 45 rem measure, 5 rem of card insets, 15 rem rail, 3 rem gap and 2 rem pane gutters fit at 70 rem. Keep wide tables bounded by the pane. Metabrowser tracks the matching integration in its Markdown rendering work.
