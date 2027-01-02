---
type: is
id: is-01mb2fd5rv4mm194xt6bn1w34v
title: Tighten extractFontFamily regex against multiline whitespace backtracking and weight 1000 (Review B1)
kind: task
status: open
priority: 4
version: 1
labels: []
dependencies: []
created_at: 2026-12-30T03:20:24.595Z
updated_at: 2026-12-30T03:20:24.595Z
---
Follow-up for Review B1 on PR #111: replace trailing \\s+(.+)$ with \\s+(\\S[\\s\\S]*)$ and \\d{1,3} with \\d{1,4}(?:\\.\\d+)? in katex-math-runtime.js extractFontFamily.
