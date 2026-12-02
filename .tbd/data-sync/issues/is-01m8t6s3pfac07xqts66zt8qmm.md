---
type: is
id: is-01m8t6s3pfac07xqts66zt8qmm
title: "KPress v0.4.0: opt-in alpha modules for devices and definitions"
kind: epic
status: in_progress
priority: 1
version: 20
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
child_order_hints:
  - is-01m8t6sck8zgf0searmc1keeda
  - is-01m8t6sd71fsp76xbfxkh8af2t
  - is-01m8t6sdqtmz63ddj68hnv1wpr
  - is-01m8t6se86wd6q341gnzvtsy8x
  - is-01m8t6sere2d46xfmktjncwgaa
  - is-01m8t6sf83nv2w4amz19wma6fa
  - is-01m8t6sfrgxr2h10vdw248pp66
  - is-01m8t6sg861wx3mjfp09axbwc7
  - is-01m8t6sgv6gp7ptw286xh9t6sk
  - is-01m8t97sp3ns3g0t8kzbwvvnpn
  - is-01m8t97tapy0mwetv2ysazg9tj
  - is-01m8t97tw2wcg6bdb09y3nwfp3
  - is-01m8tanar1zpz3tymwj5642660
  - is-01m8tanb94vv9e2t3rbz5yd1fq
  - is-01m8tanbt6zed3dh8e0st9ngzg
  - is-01m8tn39b4qdnnysm3qcm096x7
  - is-01m8tqmawcwdsd3jzp2dd3ywy6
hold: null
hold_until: null
created_at: 2026-12-02T01:44:19.407Z
updated_at: 2026-12-02T07:03:55.216Z
started_at: 2026-12-02T07:03:55.214Z
---
Implement kpress.devices (labeled structural blocks + icons) and kpress.definitions (records, checker, native entries, term links, alpha previews) as self-contained opt-in alpha modules behind a small module seam, per the v0.4.0 handoff and design PR #93. Each module owns its package, assets, contract, docs and tests so it can be reviewed and released separately. Validate end to end with ojoshe (devices) and a Paper 1 glossary fixture (definitions).

## Notes

The current GitHub stack is #96 → #97 → #98, with a whole-stack guided review on #98. This supersedes #93. Parallel review fixes passed final CI on #97 at de875ee and #98 at c703c8b. Ojoshe #14 and Thinking #15 pin c703c8b and have refreshed verification. Keep the epic open through review and alpha delivery.
