"""The ``kpress definitions check`` command."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pytest import CaptureFixture

from kpress.cli import main
from kpress.definitions import DefinitionDiagnostic

from .support import INVALID_FIXTURE, VALID_FIXTURE


def test_valid_file_exits_zero_with_a_summary(capsys: CaptureFixture[str]) -> None:
    code = main(["definitions", "check", str(VALID_FIXTURE)])

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == ""
    assert captured.err == f"{VALID_FIXTURE}: ok\n"


def test_content_errors_exit_one_with_one_line_each(capsys: CaptureFixture[str]) -> None:
    code = main(["definitions", "check", str(INVALID_FIXTURE)])

    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert code == 1
    assert len(lines) == 6
    assert lines[0] == (
        f"{INVALID_FIXTURE}: glossary.yaml:3: invalid-id: entry id 'Vertex' is not a valid id; "
        "use lowercase letters and digits joined by single hyphens, like "
        "'directed-acyclic-graph' [entries[0].id]"
    )
    # Without an adapter location the entry id says where to look.
    assert lines[4].startswith(f"{INVALID_FIXTURE}: edge: unknown-group: ")
    assert lines[4].endswith(" [entries[1].group]")
    assert captured.err == f"{INVALID_FIXTURE}: 6 errors, 0 warnings\n"


def test_json_format_reports_every_diagnostic(capsys: CaptureFixture[str]) -> None:
    code = main(["definitions", "check", str(INVALID_FIXTURE), "--format", "json"])

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert code == 1
    assert captured.err == ""
    assert set(payload) == {"diagnostics", "file", "ok"}
    assert payload["file"] == str(INVALID_FIXTURE)
    assert payload["ok"] is False
    assert [d["code"] for d in payload["diagnostics"]] == [
        "invalid-id",
        "unknown-related",
        "emphasis-mismatch",
        "invalid-url",
        "unknown-group",
        "emphasis-missing",
    ]
    assert payload["diagnostics"][0] == {
        "code": "invalid-id",
        "entry_id": "Vertex",
        "field": "entries[0].id",
        "location": "glossary.yaml:3",
        "message": (
            "entry id 'Vertex' is not a valid id; use lowercase letters and digits joined "
            "by single hyphens, like 'directed-acyclic-graph'"
        ),
        "severity": "error",
    }


def test_json_format_for_a_valid_file(capsys: CaptureFixture[str]) -> None:
    code = main(["definitions", "check", str(VALID_FIXTURE), "--format", "json"])

    assert code == 0
    assert json.loads(capsys.readouterr().out) == {
        "diagnostics": [],
        "file": str(VALID_FIXTURE),
        "ok": True,
    }


def test_invalid_json_is_a_content_error(tmp_path: Path, capsys: CaptureFixture[str]) -> None:
    path = tmp_path / "glossary.json"
    path.write_text('{"version": 1,\n "entries": [}', encoding="utf-8")

    code = main(["definitions", "check", str(path)])

    assert code == 1
    assert capsys.readouterr().out == (
        f"{path}: 2:14: invalid-json: invalid JSON: Expecting value at line 2, column 14\n"
    )


def test_text_output_keeps_each_diagnostic_on_one_line(
    tmp_path: Path, capsys: CaptureFixture[str]
) -> None:
    path = tmp_path / "glossary.json"
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "entries": [
                    {
                        "id": "edge\nx",
                        "term": "edge",
                        "short_definition": "An **edge**.",
                        "detail": "A <b\n>bold</b> claim.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    code = main(["definitions", "check", str(path)])

    lines = capsys.readouterr().out.splitlines()
    assert code == 1
    assert lines == [
        f"{path}: edge\\x0ax: raw-html-emphasis: detail uses raw HTML bold (<b >); remove it, "
        "since bold is reserved for the defined forms in short_definition [entries[0].detail]",
        f"{path}: edge\\x0ax: invalid-id: entry id 'edge\\nx' is not a valid id; use lowercase "
        "letters and digits joined by single hyphens, like 'directed-acyclic-graph' "
        "[entries[0].id]",
    ]


@pytest.mark.parametrize("output_format", ["text", "json"])
def test_unreadable_file_is_an_invocation_error(
    tmp_path: Path, capsys: CaptureFixture[str], output_format: str
) -> None:
    missing = tmp_path / "absent.json"

    code = main(["definitions", "check", str(missing), "--format", output_format])

    captured = capsys.readouterr()
    assert code == 2
    if output_format == "json":
        payload = json.loads(captured.out)
        assert payload["ok"] is False
        assert payload["diagnostics"] == []
        assert payload["error"] == f"cannot read {missing}: No such file or directory"
    else:
        assert captured.out == ""
        assert captured.err == (
            f"{missing}: error: cannot read {missing}: No such file or directory\n"
        )


def test_a_directory_is_an_invocation_error(tmp_path: Path, capsys: CaptureFixture[str]) -> None:
    assert main(["definitions", "check", str(tmp_path)]) == 2
    assert "cannot read" in capsys.readouterr().err


@pytest.mark.parametrize(
    "argv",
    [
        ["definitions"],
        ["definitions", "check"],
        ["definitions", "lint", "glossary.json"],
        ["definitions", "check", "glossary.json", "--format", "yaml"],
    ],
)
def test_bad_invocations_exit_two(argv: list[str], capsys: CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as caught:
        main(argv)

    assert caught.value.code == 2
    assert "usage: kpress definitions" in capsys.readouterr().err


def test_warnings_alone_exit_zero(
    capsys: CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def only_warnings(_path: object) -> list[DefinitionDiagnostic]:
        return [DefinitionDiagnostic(code="self-related", message="advisory", severity="warning")]

    monkeypatch.setattr("kpress.definitions.check_definitions_file", only_warnings)

    code = main(["definitions", "check", "glossary.json"])

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == "glossary.json: self-related: advisory\n"
    assert captured.err == "glossary.json: 0 errors, 1 warning\n"
