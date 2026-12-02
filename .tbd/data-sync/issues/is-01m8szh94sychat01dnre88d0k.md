---
type: is
id: is-01m8szh94sychat01dnre88d0k
title: Prepare the next KPress maintenance release
kind: task
status: in_progress
priority: 2
version: 2
spec_path: TODO.md
labels:
  - release
dependencies: []
parent_id: is-01kxcpnre3k47pw88htva8xt0d
created_at: 2026-12-01T23:37:42.808Z
updated_at: 2026-12-02T00:08:21.188Z
---
Review of v0.3.12..8b1ec3e found mobile footnote improvements and dependency security updates with no public API or CLI changes. Before tagging 0.3.13, document the Node 22.13 minimum and one-time cold optimizer bootstrap. Make doctor and preflight check the Node version, since a warm cache reports ready on Node 20 while a clean engine-strict install fails. Include the shipped optimizer lock in the automated npm audit; it passed when audited separately in the review. Record WebKit mobile return behavior and track the pre-existing Firefox/WebKit keyboard failures under kpr-vxy5. Keep the stable maturity decision tied to browser/print acceptance (kpr-qmii), accessibility, and the rendering defects kpr-gtv7 and kpr-exv2.
