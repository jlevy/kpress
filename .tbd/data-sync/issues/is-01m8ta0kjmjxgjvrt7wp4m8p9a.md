---
type: is
id: is-01m8ta0kjmjxgjvrt7wp4m8p9a
title: Narrow-viewport TOC drawer flashes visible on load
kind: bug
status: open
priority: 3
version: 1
labels: []
dependencies: []
created_at: 2026-12-02T02:40:50.772Z
updated_at: 2026-12-02T02:40:50.772Z
---
Reported by the Ultimate Explainer downstream (kpress 0.3.13): at 360px width [data-kpress-toc] starts visible and fades out over its 0.3s transition after load; a screenshot at ~150ms shows the CONTENTS panel faded over the header and tabs; hidden by 1.5s. The drawer should start hidden without a transition at narrow widths.
