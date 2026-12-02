---
type: is
id: is-01m8t97sp3ns3g0t8kzbwvvnpn
title: Surface page render diagnostics in build_site reports
kind: task
status: in_progress
priority: 2
version: 6
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
created_at: 2026-12-02T02:27:17.827Z
updated_at: 2026-12-02T07:10:48.174Z
started_at: 2026-12-02T07:03:55.251Z
---
build_site's BuildReport and build manifest always carry diagnostics=[] (publish/build.py), so module diagnostics such as unknown_device_kind, invalid_device_attributes, unknown_term never reach a host. Collect each page's RenderedPage.diagnostics with route/source, decide how existing sanitized-mode html_sanitized warnings are reported, update manifest goldens. Found by the ojoshe devices adoption.

## Notes

At alpha pin 1e7de36, per-page diagnostics are already available in rendered HTML and Ojoshe verifies them, while BuildReport and the publish manifest still emit empty diagnostics. Working direction: aggregate deterministically with route, source and severity; preserve existing successful publish and exit behavior. Define duplication and treatment of sanitizer warnings, then verify eligible page problems, no-diagnostic builds and manifest goldens.
