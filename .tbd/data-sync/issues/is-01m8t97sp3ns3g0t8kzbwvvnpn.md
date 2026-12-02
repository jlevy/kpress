---
type: is
id: is-01m8t97sp3ns3g0t8kzbwvvnpn
title: Surface page render diagnostics in build_site reports
kind: task
status: open
priority: 2
version: 1
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
created_at: 2026-12-02T02:27:17.827Z
updated_at: 2026-12-02T02:27:17.827Z
---
build_site's BuildReport and build manifest always carry diagnostics=[] (publish/build.py), so module diagnostics such as unknown_device_kind, invalid_device_attributes, unknown_term never reach a host. Collect each page's RenderedPage.diagnostics with route/source, decide how existing sanitized-mode html_sanitized warnings are reported, update manifest goldens. Found by the ojoshe devices adoption.
