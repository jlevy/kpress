---
type: is
id: is-01m8x7xntetptj73cfrj34vx93
title: Investigate intermittent extra Planetaire font request in print checks
kind: bug
status: open
priority: 2
version: 1
spec_path: docs/project/specs/active/plan-2026-12-02-kpress-explainer.md
labels: []
dependencies: []
parent_id: is-01m8w6nmswrkmhkr6amfd9q1be
created_at: 2026-12-03T06:02:00.909Z
updated_at: 2026-12-03T06:02:00.909Z
---
In KPress PR #107, the hosted browser job 144045443564 passed navigation and the platform font assertions but intermittently requested planetaire-mono-text-latin-700-italic.woff2 while exercising screen and print media in test_playwright_mono_face.py. An earlier run on the same implementation passed. Identify when that extra request starts and whether it reflects print-media switching or a rendered bold-italic span. Preserve the expected-font assertions and measure the request separately from the face Chromium used. https://github.com/jlevy/kpress/actions/runs/47045892440/job/144045443564
