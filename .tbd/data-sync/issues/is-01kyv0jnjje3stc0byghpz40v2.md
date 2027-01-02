---
type: is
id: is-01kyv0jnjje3stc0byghpz40v2
title: "tooltips.js: copy resolved theme onto portaled overlays"
kind: feature
status: closed
priority: 3
version: 4
spec_path: docs/done/declarative-embedding.plan.md
labels: []
dependencies: []
review: null
created_at: 2026-07-31T02:38:13.073Z
updated_at: 2027-01-02T07:57:06.372Z
closed_at: 2027-01-02T07:57:06.371Z
close_reason: Implemented and verified in commit 784a95c on feat/host-ergonomics-hygiene (plan-2027-01-01-host-ergonomics-and-hygiene.md)
resolution: null
duplicate_of: null
---
Follow-up per PR #40 review finding 3 ('better' option): tooltips portal to document.body and escape non-:root theme scopes. Have tooltips.js copy data-kpress-resolved-theme from the anchor's nearest themed scope onto the portaled element at creation/show so the element form wins and wrapper-scoped hosts get themed overlays without stamping :root.
