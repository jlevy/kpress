# Contributing to KPress

KPress is developed with a package-local quality gate.

Start with the [development guide](docs/development.md) for the supported toolchain and
common commands. Follow the [supply-chain policy](SUPPLY-CHAIN-SECURITY.md) before
installing or upgrading a dependency.

Run these checks from the repository root before submitting changes:

```bash
make lint-check
make test
```

For documentation-only changes, format the maintained Markdown tree and run the same
check-only gate:

```bash
make format-markdown
make lint-check
git diff --check
```

The formatter also checks maintained examples.
`make format-markdown` uses Flowmark’s Python reference implementation, which preserves
HTML tags and blank lines inside a quoted list item.
The formatter uses the exact pins and artifact hashes in the lock beside
`devtools/format_markdown.py`. `make audit` checks that graph alongside the project
dependencies. `make lock` refreshes both Python locks.

Use the [paired-tag form](docs/kpress-design.md#block-language) in Markdown for the
devices and definitions modules.
Leave a blank line before the closing `:::` of a core container when its body ends with
a Markdown list. This keeps the closing fence separate from the final list item when the
document is formatted.
Separate consecutive footnote definitions with a blank line so each keeps its own label.

Documentation follows `tbd guidelines common-doc-guidelines` and ends with the exact
guideline footer used in this file.

KPress browser assets are source-first native ESM. Do not add a host build step or a
runtime JavaScript bundler requirement without updating `docs/kpress-design.md`, tests,
and the package lint gate in the same change.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
