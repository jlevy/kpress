---
type: is
id: is-01m8ta0m6719mym8q9crnptyn0
title: Print hook for link portability in PDF export
kind: feature
status: open
priority: 3
version: 1
labels: []
dependencies: []
created_at: 2026-12-02T02:40:51.399Z
updated_at: 2026-12-02T02:40:51.399Z
---
Downstream hosts (Paper 1, Ultimate Explainer) print pages served from a fake origin or file:// and must rewrite sibling-page links before page.pdf() (to a published URL if configured, else unwrap). A documented print/export hook or option (published base URL) would generalize it.
