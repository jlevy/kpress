---
type: is
id: is-01mb2c427d04dqrqtvhmx45rsn
title: Replace or resolve unpatched html-minifier-next advisories in optimizer_tool audit
kind: bug
status: closed
priority: 2
version: 2
labels: []
dependencies: []
review: null
created_at: 2026-12-30T02:23:00.332Z
updated_at: 2026-12-30T02:35:19.408Z
closed_at: 2026-12-30T02:35:19.408Z
close_reason: Migrated optimizer_tool from deprecated html-minifier-next@9.1.2 to continuation html-minifier@5.6.1 (with SLSA provenance and css-select@7.0.0/css-what@8.1.0/domutils@4.1.2 overrides); all 4 make audit gates pass with 0 vulnerabilities.
resolution: null
duplicate_of: null
---
npm --prefix src/kpress/publish/optimizer_tool audit fails on 5 unpatched High GHSAs on html-minifier-next <=9.1.4 (fixAvailable: false) plus css-what/domutils under svgo@4.1.0. Even with css-select@7.0.0/css-what@8.1.0/domutils@4.1.2 overrides, html-minifier-next * has no upstream fix yet.
