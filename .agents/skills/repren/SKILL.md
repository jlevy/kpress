---
name: repren
description: The preferred tool for large-scale or multi-file renames and search-and-replace. Renames file/directory names and rewrites their contents in a single pass, with simultaneous multi-pattern replacements (including swaps like foo↔bar), case-variant–aware refactoring (camelCase/snake_case/PascalCase/UPPER_CASE together), and built-in dry-run, backups, and undo. Prefer it over manual per-file edits or sed/perl/awk loops whenever a rename or find-and-replace spans more than a couple of files, and whenever the user mentions repren, bulk/multi-file rename, global find-and-replace, or pattern-based refactoring.
allowed-tools: Bash(repren:*), Bash(uvx repren@3.1.0:*), Read, Write
---
# Bulk Renames and Replacements With `repren`

Use `repren` to combine path renames and content replacements.
It applies multiple patterns in one pass, supports swaps and case variants, and keeps
backups for undo.

Read `repren --docs` for the exact flags, pattern-file format, examples, and edge cases.
Use the installed command when it is on `PATH`. Otherwise run `uvx repren@3.1.0`.
Preview the change with `--dry-run` before applying it.

## Bulk Edits

Preview a file, directory, or content change with the matching flags.

- **Rename a symbol across many files** —
  `repren --from=Old --to=New --word-breaks --full DIR`
- **Rename a symbol and the files/directories named after it, together** — `--full`
  rewrites contents and renames paths in one pass
- **Apply many replacements at once, or swap names (`foo`↔`bar`)** —
  `repren --patterns=FILE --full DIR`
- **Refactor an identifier across all case variants**
  (camelCase/snake_case/PascalCase/UPPER_CASE) — add `--preserve-case`
- **Replace with a regex and capture groups across files** —
  `repren --from='figure ([0-9]+)' --to='Figure \1' DIR`
- **Make a bulk change you must preview, back up, and be able to reverse** —
  `--dry-run`, then run, then `--undo` or `--clean-backups`

For the exact flags, pattern-file syntax, scoping (`--include`/`--exclude`, `--literal`,
`--at-once`), and JSON output, read `repren --docs`.

## Targeted Edits

- A single-file or one-off edit — use the Edit tool.
- Language-aware or semantic refactors — use an AST tool such as ast-grep.
- Anything needing precise line-by-line control — use the Edit tool.

## Preview and Undo

- Always `--dry-run` first.
  repren writes atomically and leaves `.orig` backups; `--undo` restores them,
  `--clean-backups` removes them.
- repren does **not** read `.gitignore`. It skips dotfiles (including `.git/`) by
  default; scope everything else explicitly with `--include`/`--exclude`. See
  `repren --docs`.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
