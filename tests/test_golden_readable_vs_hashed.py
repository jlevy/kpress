"""Readable and hashed publishing agree on page and asset identities."""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

from .equivalence_helpers import build_hashed_tree, build_readable_tree

_SOURCES = {
    "index.md": "# Home\n\nIntro paragraph with a [link](#details).\n\n## Details\n\n- first item\n- second item\n",
    "about.md": "# About\n\nStatic publishing fixture.\n",
}

_CONTENT_HASH_RE = re.compile(r"\.[0-9a-f]{16}\.")
_ASSET_URL_RE = re.compile(r'_kpress/assets/[^"\s]+')
_IMPORT_MAP_RE = re.compile(r'<script type="importmap">(.*?)</script>', re.DOTALL)
_PRECOMPRESSIBLE_SUFFIXES = (".html", ".css", ".js")


def _file_paths(root: Path) -> set[str]:
    return {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}


def test_readable_and_hashed_output_trees(tmp_path: Path) -> None:
    readable_root = build_readable_tree(_SOURCES, tmp_path / "readable")
    hashed_root = build_hashed_tree(_SOURCES, tmp_path / "hashed")
    readable_files = _file_paths(readable_root)
    hashed_files = _file_paths(hashed_root)

    readable_assets = {path for path in readable_files if path.endswith((".css", ".js"))}
    hashed_assets = {path for path in hashed_files if path.endswith((".css", ".js"))}
    assert readable_assets and hashed_assets
    assert all(_CONTENT_HASH_RE.search(path) is None for path in readable_assets)
    assert all(_CONTENT_HASH_RE.search(path) is not None for path in hashed_assets)
    asset_renames = {_CONTENT_HASH_RE.sub(".", path): path for path in hashed_assets}
    assert len(asset_renames) == len(hashed_assets)
    assert readable_assets == asset_renames.keys()

    assert not any(path.endswith((".gz", ".br")) for path in readable_files)
    gzip_files = {path for path in hashed_files if path.endswith(".gz")}
    assert gzip_files == {
        f"{path}.gz" for path in hashed_files if path.endswith(_PRECOMPRESSIBLE_SUFFIXES)
    }
    for path in sorted(gzip_files):
        original = hashed_root / path.removesuffix(".gz")
        assert gzip.decompress((hashed_root / path).read_bytes()) == original.read_bytes(), path

    assert readable_files - readable_assets == hashed_files - hashed_assets - gzip_files
    readable_pages = {path for path in readable_files if path.endswith(".html")}
    assert readable_pages == {"about.html", "index.html"}
    readable_to_hashed = {path: asset_renames.get(path, path) for path in sorted(readable_files)}
    hashed_to_readable = {path: original for original, path in readable_to_hashed.items()}
    for page in sorted(readable_pages):
        readable_html = (readable_root / page).read_text(encoding="utf-8")
        hashed_html = (hashed_root / page).read_text(encoding="utf-8")
        import_map = _IMPORT_MAP_RE.search(hashed_html)
        assert import_map is not None, page
        imports: dict[str, str] = json.loads(import_map[1])["imports"]
        assert imports, page
        for source, target in imports.items():
            assert readable_to_hashed[source.lstrip("/")] == target.lstrip("/"), page

        hashed_page = _IMPORT_MAP_RE.sub("", hashed_html)
        normalized = _ASSET_URL_RE.sub(lambda match: hashed_to_readable[match[0]], hashed_page)
        assert normalized.split() == readable_html.split(), page
