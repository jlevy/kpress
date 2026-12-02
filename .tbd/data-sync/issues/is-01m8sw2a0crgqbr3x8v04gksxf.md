---
type: is
id: is-01m8sw2a0crgqbr3x8v04gksxf
title: Land KPress dependency security upgrades
kind: task
status: closed
priority: 2
version: 3
labels: []
dependencies: []
created_at: 2026-12-01T22:37:06.444Z
updated_at: 2026-12-01T22:43:41.832Z
closed_at: 2026-12-01T22:43:41.830Z
close_reason: "KPress #91 and #92 merged at 2a61a607 and 8b1ec3ee. All PR checks passed, both frozen audits were clean, and the final main tree matched the locally tested combined tree (260 targeted tests passed)."
resolution: null
duplicate_of: null
---
Review Terser in KPress #91 under the approved package-specific exception. Land the Markdown parser and HTML sanitizer releases that clear the 14-day cool-off. Verify exact heads and CI before merging.

## Notes

KPress #91 carries the exact Terser 5.51.4 exception. Registry signatures, package contents and source tag were verified. KPress #92 updates the Markdown parser, plugins and sanitizer. Both PRs have pinned reviews and CI is running.
