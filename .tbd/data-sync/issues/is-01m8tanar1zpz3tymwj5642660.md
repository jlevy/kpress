---
type: is
id: is-01m8tanar1zpz3tymwj5642660
title: GitHub-ready Markdown mode for definitions entry_markdown
kind: feature
status: in_progress
priority: 3
version: 5
spec_path: docs/project/specs/active/plan-2026-12-01-structural-blocks-and-definitions.md
delegate: codex@spud10
labels: []
dependencies: []
parent_id: is-01m8t6s3pfac07xqts66zt8qmm
hold: null
hold_until: null
created_at: 2026-12-02T02:52:09.857Z
updated_at: 2026-12-02T07:10:48.156Z
started_at: 2026-12-02T07:03:55.234Z
---
Paper 1 keeps a tracked glossary.md twin readable on GitHub. It post-processes entry_markdown: removes {.kpress-term-*} lines, resolves term: links to #key, removes blanket punctuation escaping, strips <...> link wrappers. Add a mode (e.g. entry_markdown(entry, flavor='github', link=...)) that emits portable Markdown.

## Notes

Working design: generate portable Markdown from the same checked records as HTML, preserve published heading destinations with checked normal Markdown links, and keep existing KPress output as the default. Prototype against the Thinking glossary twin and GitHub rendering. Confirm explicit anchors, duplicate headings, related terms, escaped prose and external/source links. The exported API shape is a review decision after fixtures; the old cleanup remains shipped host behavior.
