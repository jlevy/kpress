# Makefile for easy development workflows.
# See docs/development.md for docs.
# GitHub Actions use these targets so local and CI gates stay aligned.

.DEFAULT_GOAL := default
# Keep install and quality stages ordered even when callers pass `-j`.
.NOTPARALLEL:

# Safe default for every dependency resolution invoked through this Makefile.
UV_EXCLUDE_NEWER ?= 14 days
export UV_EXCLUDE_NEWER
# Prevent machine-global uv policy from changing the repository lock. Pass the
# checked-in configuration explicitly so every command is self-contained and
# reviewable instead of depending on an inherited UV_CONFIG_FILE setting.
UV := uv --config-file $(CURDIR)/uv.toml
UV_RUN := $(UV) run --frozen
# Use the Python reference while the Rust port changes nested HTML containers.
# Formatting and auditing share this script's isolated, locked dependency graph.
FLOWMARK_SCRIPT := devtools/format_markdown.py
FLOWMARK := $(UV) run --locked --no-build --script $(FLOWMARK_SCRIPT)

# Some managed agent environments export pnpm-style npm variables that npm 11
# treats as unknown configuration. Repository policy lives in .npmrc, so prevent
# those ambient aliases from adding warnings or changing command behavior.
unexport NPM_CONFIG_FROZEN_LOCKFILE
unexport NPM_CONFIG_MINIMUM_RELEASE_AGE
# A host-level publication cutoff conflicts with the repository's release-age gate in
# npm 11. Repository installs must use the reviewed .npmrc policy instead.
unexport NPM_CONFIG_BEFORE

.PHONY: default install hooks-install biome-fix browser-types format format-markdown lint lint-check test test-browser audit lock upgrade build verify clean

default: install format lint test

install:
	# --locked also asserts uv.lock matches pyproject.toml and uv.toml, so a
	# stale or locally contaminated lock fails here instead of shipping.
	$(UV) sync --all-extras --all-groups --locked
	npm ci

hooks-install: install
	npx --no-install lefthook install

biome-fix:
	npx --no-install biome check --write --unsafe --no-errors-on-unmatched $(STAGED_FILES)

browser-types:
	npx --no-install tsc --noEmit -p tsconfig.json

format lint lint-check test audit build: | install

format:
	$(MAKE) format-markdown
	$(UV_RUN) ruff format src tests devtools
	npx --no-install biome format --write src tests biome.json package.json tsconfig.json

format-markdown:
	$(FLOWMARK) --auto --inplace --nobackup .

lint:
	$(UV_RUN) python -m devtools.lint
	$(UV_RUN) python -m devtools.check_supply_chain
	$(UV_RUN) python -m devtools.public_hygiene
	$(UV_RUN) python -m devtools.katex_text_metrics --check
	$(UV_RUN) python -m devtools.instance_sans --check
	$(UV_RUN) python -m devtools.subset_quotes --check
	$(UV_RUN) python -m devtools.subset_mono --check

# Check-only lint, matching CI (does not modify files).
lint-check:
	$(UV_RUN) python -m devtools.lint --check
	$(UV_RUN) python -m devtools.check_supply_chain
	$(UV_RUN) python -m devtools.public_hygiene
	$(UV_RUN) python -m devtools.katex_text_metrics --check
	$(UV_RUN) python -m devtools.instance_sans --check
	$(UV_RUN) python -m devtools.subset_quotes --check
	$(UV_RUN) python -m devtools.subset_mono --check
	$(FLOWMARK) --auto --check .
	$(UV_RUN) python -m devtools.check_flowmark_compatibility $(FLOWMARK)

test:
	$(UV_RUN) pytest
	npx --no-install vitest run --config tests/js/vitest.config.mjs

# The separate CI browser job installs the locked Playwright browser explicitly.
# Required mode fails rather than skipping if the package or browser is absent.
test-browser:
	KPRESS_REQUIRE_BROWSER=1 $(UV_RUN) --extra optimize --extra pdf pytest tests/test_playwright_math_loading.py tests/test_playwright_math_text_face.py tests/test_playwright_sans_math_face.py tests/test_playwright_list_marker.py tests/test_playwright_task_box.py tests/test_playwright_mono_face.py tests/test_playwright_print_pdf_fonts.py tests/test_playwright_history.py tests/test_playwright_diagrams.py tests/test_playwright_toc_rail.py tests/test_playwright_toc_collapse.py tests/test_playwright_tooltips.py tests/test_playwright_modules.py

audit:
	npm audit --audit-level=moderate
	npm --prefix src/kpress/publish/optimizer_tool audit --package-lock-only --audit-level=moderate
	$(UV) --preview-features audit-command audit --frozen
	$(UV) --preview-features audit-command audit --locked --no-build --script $(FLOWMARK_SCRIPT)

lock:
	$(UV) lock
	$(UV) lock --no-build --script $(FLOWMARK_SCRIPT)

upgrade:
	$(UV) lock --upgrade
	$(UV) sync --all-extras --all-groups --frozen

build:
	$(UV) build --clear --no-build-isolation
	$(UV_RUN) python -m devtools.check_distribution

verify: install lint-check test audit build

clean:
	-rm -rf dist/
	-rm -rf *.egg-info/
	-rm -rf .pytest_cache/
	-rm -rf .ruff_cache/
	-rm -rf .mypy_cache/
	-rm -rf .venv/
	-rm -rf node_modules/
	-find . -type d -name "__pycache__" -exec rm -rf {} +
