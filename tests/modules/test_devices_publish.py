"""A mixed static site: device assets reach only the pages that render a device."""

from __future__ import annotations

from pathlib import Path

import pytest

from kpress.publish import build_site, load_config

CONFIG = """\
sources:
  - path: content
publish:
  output_dir: public
  asset_mode: {mode}
{format}"""

MODULES = """\
format:
  modules:
    devices:
      kinds:
        worked-example: {label: Worked example, icon: flask-conical, tone: purple}
"""


def _site(root: Path, *, mode: str, modules: bool) -> Path:
    (root / "content").mkdir(parents=True)
    (root / "content" / "plain.md").write_text(
        """# Plain

No devices, but `<k-block kind="tip">` in code.
""",
        encoding="utf-8",
    )
    (root / "content" / "with.md").write_text(
        """# With

<k-block kind="worked-example">

Two plus two.

</k-block>
""",
        encoding="utf-8",
    )
    config = root / "kpress.yml"
    config.write_text(CONFIG.format(mode=mode, format=MODULES if modules else ""), encoding="utf-8")
    build_site(load_config(config))
    return root / "public"


@pytest.mark.parametrize("mode", ["linked", "hashed"])
def test_unused_pages_stay_byte_identical_in_a_site_with_devices(tmp_path: Path, mode: str) -> None:
    baseline = _site(tmp_path / "baseline", mode=mode, modules=False)
    enabled = _site(tmp_path / "enabled", mode=mode, modules=True)

    assert (enabled / "plain.html").read_bytes() == (baseline / "plain.html").read_bytes()
    with_page = (enabled / "with.html").read_text(encoding="utf-8")
    assert "modules/devices/devices" in with_page
    assert "modules/devices/device-icons" in with_page
    assert "Worked example" in with_page
    shipped = sorted(p.name for p in (enabled / "_kpress/assets/modules/devices").iterdir())
    assert len(shipped) == 2
    assert not (baseline / "_kpress/assets/modules").exists()
