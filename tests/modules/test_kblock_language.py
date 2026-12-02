"""Pair module tags without crossing Markdown boundaries or claiming literal source."""

from __future__ import annotations

import pytest

from kpress.definitions import DefinitionSet, DefinitionsModule
from kpress.devices import DevicesModule
from kpress.format.markdown import parse_markdown


@pytest.mark.parametrize(
    "source",
    [
        '- <k-block kind="tip">\n\n- </k-block>',
        '> <k-block kind="tip">\n\nOutside the quote.\n\n> </k-block>',
        '*<k-block kind="tip">inside* outside</k-block>',
        '`<k-block kind="tip">` inline code `</k-block>`',
        '```markdown\n<k-block kind="tip">\n\nBody.\n\n</k-block>\n```',
        '<!--\n<k-block kind="tip">\n\n</k-block>\n-->',
        '<k-block kind="tip" kind="warning">\n\nAmbiguous.\n\n</k-block>',
    ],
)
def test_literals_and_invalid_pairs_never_claim_module_usage(source: str) -> None:
    enabled = parse_markdown(source, title="Probe", modules=(DevicesModule(),))
    plain = parse_markdown(source, title="Probe")
    assert enabled.html == plain.html
    assert not enabled.module_usage
    assert not enabled.diagnostics


def test_a_disabled_modules_paired_tags_use_normal_html_fallback() -> None:
    source = '<k-block kind="glossary">\n\n**Fallback.**\n\n</k-block>'
    for trust_mode in ("trusted", "sanitized"):
        enabled = parse_markdown(
            source, title="Probe", trust_mode=trust_mode, modules=(DevicesModule(),)
        )
        plain = parse_markdown(source, title="Probe", trust_mode=trust_mode)
        assert enabled.html == plain.html
        assert not enabled.module_usage
        assert enabled.diagnostics == plain.diagnostics


def test_excessive_kblock_nesting_has_a_readable_nonrecursive_fallback() -> None:
    depth = 1_100
    source = (
        '<k-block kind="term" ref="missing">\n\n' * depth
        + "Readable inner body.\n\n"
        + "</k-block>\n\n" * depth
    )
    definitions = DefinitionsModule(DefinitionSet(version=1, entries=()))
    tree = parse_markdown(source, title="Probe", trust_mode="sanitized", modules=(definitions,))
    assert "Readable inner body." in tree.html
    assert [d.location for d in tree.diagnostics if d.type == "kblock_nesting_limit"] == ["line 65"]
