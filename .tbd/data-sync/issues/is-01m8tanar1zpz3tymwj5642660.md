---
type: is
id: is-01m8tanar1zpz3tymwj5642660
title: GitHub-ready Markdown mode for definitions entry_markdown
kind: feature
status: in_progress
priority: 3
version: 3
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
created_at: 2026-12-02T02:52:09.857Z
updated_at: 2026-12-02T07:03:55.234Z
started_at: 2026-12-02T07:03:55.234Z
---
Paper 1 keeps a tracked glossary.md twin readable on GitHub. It post-processes entry_markdown: removes {.kpress-term-*} lines, resolves term: links to #key, removes blanket punctuation escaping, strips <...> link wrappers. Add a mode (e.g. entry_markdown(entry, flavor='github', link=...)) that emits portable Markdown.
