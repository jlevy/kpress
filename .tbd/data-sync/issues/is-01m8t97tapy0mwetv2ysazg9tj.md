---
type: is
id: is-01m8t97tapy0mwetv2ysazg9tj
title: Inline (list-item) device form for kpress.devices
kind: feature
status: open
priority: 3
version: 5
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
review: pending
review_changed_at: 2026-12-02T03:56:12.310Z
created_at: 2026-12-02T02:27:18.486Z
updated_at: 2026-12-02T07:09:25.097Z
started_at: 2026-12-02T07:09:19.191Z
---
ojoshe renders list-item callouts inline (icon + label before item text). kpress.devices has only block devices, so ojoshe copies KPress tone/icon rules into its head for inline k-blocks. Design an inline device syntax or an asset-selecting hook so icon/tone rules apply outside .kpress-device.

## Notes

The reviewed alpha revision 1e7de36 uses an inline paired k-block with a catalog kind and shared icon/label handling. Ojoshe #14 at 97f6a4d uses this renderer for known list-item callouts. Existing host controls still have explicit raw-tag admission. The paired-tag language specifies the boundary and replaces the earlier attributed-span syntax.
