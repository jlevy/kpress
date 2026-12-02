---
type: is
id: is-01m8tax1exnp8p4ya34623cab6
title: Document refreshing an editable KPress submodule install
kind: task
status: open
priority: 4
version: 1
labels: []
dependencies: []
created_at: 2026-12-02T02:56:22.493Z
updated_at: 2026-12-02T02:56:22.493Z
---
Hosts that vendor KPress as a submodule with an editable uv path dependency (ojoshe, thinking) keep the old version string after checking out a new commit until 'uv sync --reinstall-package kpress'. Say so in the using-kpress skill's source-pin section and docs/development.md.
