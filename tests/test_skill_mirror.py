"""The using-kpress skill has one source (.agents) and an identical mirror (.claude)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_claude_skill_mirror_matches_the_agents_source() -> None:
    source = ROOT / ".agents" / "skills" / "using-kpress"
    mirror = ROOT / ".claude" / "skills" / "using-kpress"
    source_files = sorted(path.relative_to(source) for path in source.rglob("*") if path.is_file())
    mirror_files = sorted(path.relative_to(mirror) for path in mirror.rglob("*") if path.is_file())
    assert mirror_files == source_files
    for relative in source_files:
        assert (mirror / relative).read_bytes() == (source / relative).read_bytes(), (
            f"{relative}: edit .agents/skills/using-kpress and copy it to .claude"
        )


def test_skill_links_work_outside_the_checkout() -> None:
    text = (ROOT / ".agents" / "skills" / "using-kpress" / "SKILL.md").read_text(encoding="utf-8")
    assert "](../" not in text
    assert "](docs/" not in text
