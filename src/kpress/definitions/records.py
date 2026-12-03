"""Definition records: the alpha data model, its JSON interchange, and loading.

The JSON interchange (version 1) uses the dataclass field names as keys and rejects
anything it does not recognize: unknown keys at any level, duplicate keys, wrong
types, and non-standard JSON constants. Loading only checks shape;
``kpress.definitions.check`` owns the semantic and emphasis checks.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Literal, cast

from kpress.definitions.contract import ALTERNATE_KINDS, SCHEMA_VERSION

AlternateKind = Literal["alias", "abbreviation"]
Severity = Literal["error", "warning"]


@dataclass(frozen=True)
class Alternate:
    """Another name for a term: an ``abbreviation`` (DAG) or an ``alias`` (node)."""

    kind: AlternateKind
    text: str

    def to_dict(self) -> dict[str, object]:
        return {"kind": self.kind, "text": self.text}


@dataclass(frozen=True)
class SourceRef:
    """A citation for a definition; ``url`` must be an absolute http(s) URL."""

    label: str
    url: str | None = None
    locator: str | None = None

    def to_dict(self) -> dict[str, object]:
        return _without_defaults(
            {"label": self.label, "url": self.url, "locator": self.locator},
        )


@dataclass(frozen=True)
class DefinitionGroup:
    """A named group that entries can belong to."""

    id: str
    title: str

    def to_dict(self) -> dict[str, object]:
        return {"id": self.id, "title": self.title}


@dataclass(frozen=True)
class DefinitionEntry:
    """One defined term.

    ``short_definition`` is the defining sentence: Markdown that bolds exactly the
    forms ``expected_defined_forms`` returns. ``defined_form`` names the bolded primary
    form when it differs from ``term``, as when an entry titled "Kernel and Image"
    defines **kernel** and, as a co-definition, **image**. ``location`` is an opaque string an
    adapter supplies (for example ``glossary.yaml:87``) for diagnostics only; it is
    never part of an entry's identity.
    """

    id: str
    term: str
    short_definition: str
    alternates: tuple[Alternate, ...] = ()
    co_definitions: tuple[str, ...] = ()
    defined_form: str | None = None
    sources: tuple[SourceRef, ...] = ()
    notation: str | None = None
    detail: str | None = None
    related: tuple[str, ...] = ()
    teaching_href: str | None = None
    teaching_label: str | None = None
    group: str | None = None
    location: str | None = None

    def to_dict(self) -> dict[str, object]:
        return _without_defaults(
            {
                "id": self.id,
                "term": self.term,
                "short_definition": self.short_definition,
                "alternates": [alternate.to_dict() for alternate in self.alternates],
                "co_definitions": list(self.co_definitions),
                "defined_form": self.defined_form,
                "sources": [source.to_dict() for source in self.sources],
                "notation": self.notation,
                "detail": self.detail,
                "related": list(self.related),
                "teaching_href": self.teaching_href,
                "teaching_label": self.teaching_label,
                "group": self.group,
                "location": self.location,
            }
        )


@dataclass(frozen=True)
class DefinitionSet:
    """A versioned collection of definition entries and the groups they use."""

    version: int
    entries: tuple[DefinitionEntry, ...]
    groups: tuple[DefinitionGroup, ...] = ()

    def by_id(self) -> dict[str, DefinitionEntry]:
        """Map entry ids to entries; the first entry wins when an id repeats."""

        index: dict[str, DefinitionEntry] = {}
        for entry in self.entries:
            index.setdefault(entry.id, entry)
        return index

    def to_dict(self) -> dict[str, object]:
        """The JSON interchange form; ``parse_definitions`` reads it back unchanged."""

        out: dict[str, object] = {"version": self.version}
        if self.groups:
            out["groups"] = [group.to_dict() for group in self.groups]
        out["entries"] = [entry.to_dict() for entry in self.entries]
        return out


@dataclass(frozen=True)
class DefinitionDiagnostic:
    """A stable, machine-readable finding about definition data.

    ``code`` is a kebab-case code from ``DIAGNOSTIC_CODES``. ``field`` is a path from
    the document root such as ``entries[3].alternates[0].text``.
    """

    code: str
    message: str
    entry_id: str | None = None
    field: str | None = None
    location: str | None = None
    severity: Severity = "error"

    def as_dict(self) -> dict[str, str | None]:
        """Every field in declaration order, with ``None`` kept as JSON ``null``."""

        return {
            "code": self.code,
            "message": self.message,
            "entry_id": self.entry_id,
            "field": self.field,
            "location": self.location,
            "severity": self.severity,
        }


class KPressDefinitionsError(ValueError):
    """Raised when definition data cannot be loaded; ``.diagnostics`` says why."""

    diagnostics: tuple[DefinitionDiagnostic, ...]

    def __init__(self, diagnostics: Iterable[DefinitionDiagnostic]) -> None:
        self.diagnostics = tuple(sort_diagnostics(diagnostics))
        count = len(self.diagnostics)
        summary = f"{count} definition diagnostic{'' if count == 1 else 's'}"
        if self.diagnostics:
            first = self.diagnostics[0]
            where = f" at {first.field}" if first.field else ""
            summary += f"; first: {first.code}{where}: {first.message}"
        super().__init__(summary)


# ---- Deterministic ordering ----

_SECTION_RANK = {"version": 1, "groups": 2, "entries": 3}
_DIGITS = re.compile(r"(\d+)")


def _field_key(field: str) -> tuple[tuple[str, int], ...]:
    """Natural sort key for a field path, so ``entries[10]`` follows ``entries[9]``."""

    parts = _DIGITS.split(field)
    return tuple(
        (parts[index], int(parts[index + 1]) if index + 1 < len(parts) else -1)
        for index in range(0, len(parts), 2)
    )


def _sort_key(
    diagnostic: DefinitionDiagnostic,
) -> tuple[int, tuple[tuple[str, int], ...], str, str, str, str, str]:
    field = diagnostic.field or ""
    if not field:
        rank = 0
    else:
        head = re.match(r"[A-Za-z_]*", field)
        rank = _SECTION_RANK.get(head.group(0) if head else "", 4)
    return (
        rank,
        _field_key(field),
        diagnostic.code,
        diagnostic.message,
        diagnostic.entry_id or "",
        diagnostic.location or "",
        diagnostic.severity,
    )


def sort_diagnostics(diagnostics: Iterable[DefinitionDiagnostic]) -> list[DefinitionDiagnostic]:
    """Order diagnostics deterministically.

    Document-level findings come first, then ``version``, groups, and entries, each by
    index; within an item by field path, then code, then message.
    """

    return sorted(diagnostics, key=_sort_key)


# ---- Parsing (shape only) ----


@dataclass(frozen=True)
class _Where:
    """Entry context attached to every diagnostic raised inside that entry."""

    entry_id: str | None = None
    location: str | None = None


def _join(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def _json_type(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "a boolean"
    if isinstance(value, int | float):
        return "a number"
    if isinstance(value, str):
        return "a string"
    if isinstance(value, list | tuple):
        return "an array"
    if isinstance(value, Mapping):
        return "an object"
    return type(value).__name__


def _without_defaults(values: dict[str, object]) -> dict[str, object]:
    """Drop ``None`` and empty arrays so ``to_dict`` output stays minimal."""

    return {key: value for key, value in values.items() if value is not None and value != []}


def _field_names(record: type) -> tuple[str, ...]:
    return tuple(field.name for field in fields(record))


_SET_FIELDS = ("version", "groups", "entries")
_SET_REQUIRED = ("version", "entries")
_GROUP_FIELDS = _field_names(DefinitionGroup)
_ALTERNATE_FIELDS = _field_names(Alternate)
_SOURCE_FIELDS = _field_names(SourceRef)
_ENTRY_FIELDS = _field_names(DefinitionEntry)
_ENTRY_REQUIRED = ("id", "term", "short_definition")
_ENTRY_PATH = re.compile(r"entries\[\d+\]")


def _declared_version(data: object) -> int | None:
    """The integer version a document declares, if it declares one."""

    if not isinstance(data, Mapping):
        return None
    version = cast(Mapping[object, object], data).get("version")
    if isinstance(version, int) and not isinstance(version, bool):
        return version
    return None


def _entry_where(value: object) -> _Where:
    """Best-effort entry context for diagnostics, read before the entry is validated."""

    if not isinstance(value, Mapping):
        return _Where()
    raw = cast(Mapping[object, object], value)
    entry_id = raw.get("id")
    location = raw.get("location")
    return _Where(
        entry_id=entry_id if isinstance(entry_id, str) and entry_id else None,
        location=location if isinstance(location, str) and location else None,
    )


class _ShapeReader:
    """Collects every shape diagnostic in one pass instead of stopping at the first."""

    def __init__(self) -> None:
        self.diagnostics: list[DefinitionDiagnostic] = []

    def report(self, code: str, message: str, field: str | None, where: _Where) -> None:
        self.diagnostics.append(
            DefinitionDiagnostic(
                code=code,
                message=message,
                entry_id=where.entry_id,
                field=field or None,
                location=where.location,
            )
        )

    def mapping(
        self,
        value: object,
        path: str,
        record: str,
        allowed: Sequence[str],
        required: Sequence[str],
        where: _Where,
    ) -> dict[str, object] | None:
        if not isinstance(value, Mapping):
            self.report(
                "invalid-shape",
                f"{record} must be a JSON object, not {_json_type(value)}",
                path,
                where,
            )
            return None
        raw = cast(Mapping[object, object], value)
        known: dict[str, object] = {}
        for key, item in raw.items():
            if isinstance(key, str) and key in allowed:
                known[key] = item
                continue
            name = key if isinstance(key, str) else repr(key)
            self.report(
                "unknown-field",
                f"unknown field {key!r} in {record}; allowed fields are {', '.join(allowed)}",
                _join(path, name),
                where,
            )
        for key in required:
            if key not in known:
                self.report(
                    "missing-field",
                    f"{record} is missing the required field '{key}'",
                    _join(path, key),
                    where,
                )
        return known

    def required_string(
        self, obj: Mapping[str, object], key: str, path: str, where: _Where
    ) -> str | None:
        if key not in obj:
            return None  # Already reported as missing-field.
        value = obj[key]
        if isinstance(value, str):
            return value
        self.report(
            "invalid-shape",
            f"'{key}' must be a string, not {_json_type(value)}",
            _join(path, key),
            where,
        )
        return None

    def optional_string(
        self, obj: Mapping[str, object], key: str, path: str, where: _Where
    ) -> tuple[bool, str | None]:
        value = obj.get(key)
        if value is None or isinstance(value, str):
            return True, value
        self.report(
            "invalid-shape",
            f"'{key}' must be a string or null, not {_json_type(value)}",
            _join(path, key),
            where,
        )
        return False, None

    def array(
        self, obj: Mapping[str, object], key: str, path: str, where: _Where
    ) -> list[object] | None:
        if key not in obj:
            return []
        value = obj[key]
        if isinstance(value, list | tuple):
            return list(cast(Sequence[object], value))
        self.report(
            "invalid-shape",
            f"'{key}' must be an array, not {_json_type(value)}",
            _join(path, key),
            where,
        )
        return None

    def string_array(
        self, obj: Mapping[str, object], key: str, path: str, where: _Where
    ) -> tuple[str, ...] | None:
        items = self.array(obj, key, path, where)
        if items is None:
            return None
        values: list[str] = []
        valid = True
        for index, item in enumerate(items):
            if isinstance(item, str):
                values.append(item)
                continue
            valid = False
            self.report(
                "invalid-shape",
                f"'{key}' items must be strings, not {_json_type(item)}",
                f"{_join(path, key)}[{index}]",
                where,
            )
        return tuple(values) if valid else None

    def group(self, value: object, path: str) -> DefinitionGroup | None:
        where = _Where()
        obj = self.mapping(value, path, "group", _GROUP_FIELDS, _GROUP_FIELDS, where)
        if obj is None:
            return None
        group_id = self.required_string(obj, "id", path, where)
        title = self.required_string(obj, "title", path, where)
        if group_id is None or title is None:
            return None
        return DefinitionGroup(id=group_id, title=title)

    def alternate(self, value: object, path: str, where: _Where) -> Alternate | None:
        obj = self.mapping(value, path, "alternate", _ALTERNATE_FIELDS, _ALTERNATE_FIELDS, where)
        if obj is None:
            return None
        kind = self.required_string(obj, "kind", path, where)
        text = self.required_string(obj, "text", path, where)
        if kind is not None and kind not in ALTERNATE_KINDS:
            self.report(
                "invalid-alternate",
                f"unknown alternate kind {kind!r}; use 'abbreviation' or 'alias'",
                _join(path, "kind"),
                where,
            )
            return None
        if kind is None or text is None:
            return None
        return Alternate(kind=kind, text=text)

    def source(self, value: object, path: str, where: _Where) -> SourceRef | None:
        obj = self.mapping(value, path, "source", _SOURCE_FIELDS, ("label",), where)
        if obj is None:
            return None
        label = self.required_string(obj, "label", path, where)
        url_ok, url = self.optional_string(obj, "url", path, where)
        locator_ok, locator = self.optional_string(obj, "locator", path, where)
        if label is None or not (url_ok and locator_ok):
            return None
        return SourceRef(label=label, url=url, locator=locator)

    def entry(self, value: object, path: str) -> DefinitionEntry | None:
        where = _entry_where(value)
        obj = self.mapping(value, path, "entry", _ENTRY_FIELDS, _ENTRY_REQUIRED, where)
        if obj is None:
            return None
        before = len(self.diagnostics)
        entry_id = self.required_string(obj, "id", path, where)
        term = self.required_string(obj, "term", path, where)
        short_definition = self.required_string(obj, "short_definition", path, where)

        alternates: list[Alternate] = []
        for index, item in enumerate(self.array(obj, "alternates", path, where) or ()):
            alternate = self.alternate(item, f"{_join(path, 'alternates')}[{index}]", where)
            if alternate is not None:
                alternates.append(alternate)
        sources: list[SourceRef] = []
        for index, item in enumerate(self.array(obj, "sources", path, where) or ()):
            source = self.source(item, f"{_join(path, 'sources')}[{index}]", where)
            if source is not None:
                sources.append(source)
        co_definitions = self.string_array(obj, "co_definitions", path, where)
        related = self.string_array(obj, "related", path, where)
        _, defined_form = self.optional_string(obj, "defined_form", path, where)
        _, notation = self.optional_string(obj, "notation", path, where)
        _, detail = self.optional_string(obj, "detail", path, where)
        _, teaching_href = self.optional_string(obj, "teaching_href", path, where)
        _, teaching_label = self.optional_string(obj, "teaching_label", path, where)
        _, group = self.optional_string(obj, "group", path, where)
        _, location = self.optional_string(obj, "location", path, where)

        if (
            len(self.diagnostics) != before
            or entry_id is None
            or term is None
            or short_definition is None
            or co_definitions is None
            or related is None
        ):
            return None
        return DefinitionEntry(
            id=entry_id,
            term=term,
            short_definition=short_definition,
            alternates=tuple(alternates),
            co_definitions=co_definitions,
            defined_form=defined_form,
            sources=tuple(sources),
            notation=notation,
            detail=detail,
            related=related,
            teaching_href=teaching_href,
            teaching_label=teaching_label,
            group=group,
            location=location,
        )

    def definition_set(self, data: object) -> DefinitionSet | None:
        where = _Where()
        declared = _declared_version(data)
        if declared is not None and declared != SCHEMA_VERSION:
            # Another version may have another shape: report only this.
            self.report(
                "unsupported-version",
                f"unsupported definitions version {declared}; "
                f"this KPress reads version {SCHEMA_VERSION}",
                "version",
                where,
            )
            return None
        obj = self.mapping(data, "", "definition set", _SET_FIELDS, _SET_REQUIRED, where)
        if obj is None:
            return None
        if "version" in obj:
            version = obj["version"]
            if isinstance(version, bool) or not isinstance(version, int):
                self.report(
                    "invalid-shape",
                    f"'version' must be the integer {SCHEMA_VERSION}, not {_json_type(version)}",
                    "version",
                    where,
                )

        groups: list[DefinitionGroup] = []
        for index, item in enumerate(self.array(obj, "groups", "", where) or ()):
            group = self.group(item, f"groups[{index}]")
            if group is not None:
                groups.append(group)
        entries: list[DefinitionEntry] = []
        for index, item in enumerate(self.array(obj, "entries", "", where) or ()):
            entry = self.entry(item, f"entries[{index}]")
            if entry is not None:
                entries.append(entry)

        if self.diagnostics:
            return None
        return DefinitionSet(version=SCHEMA_VERSION, entries=tuple(entries), groups=tuple(groups))


def _parse(data: object) -> DefinitionSet:
    reader = _ShapeReader()
    definitions = reader.definition_set(data)
    if definitions is None or reader.diagnostics:
        raise KPressDefinitionsError(reader.diagnostics)
    return definitions


def parse_definitions(data: Mapping[str, object]) -> DefinitionSet:
    """Build a ``DefinitionSet`` from the version 1 JSON interchange form.

    Checks shape only (types, required and unknown fields, version) and raises
    ``KPressDefinitionsError`` carrying every shape diagnostic it finds. Use
    ``check_definitions`` for the semantic and emphasis checks.
    """

    return _parse(data)


# ---- JSON loading ----


class _JsonObject(dict[str, object]):
    """A decoded JSON object that remembers which keys its source repeated."""

    duplicate_keys: tuple[str, ...] = ()


def _object_pairs(pairs: list[tuple[str, object]]) -> _JsonObject:
    obj = _JsonObject()
    duplicates: list[str] = []
    for key, value in pairs:
        if key in obj and key not in duplicates:
            duplicates.append(key)
        obj[key] = value
    obj.duplicate_keys = tuple(duplicates)
    return obj


class _NonStandardConstantError(ValueError):
    pass


def _reject_constant(name: str) -> object:
    raise _NonStandardConstantError(name)


def _duplicate_key_diagnostics(root: object) -> list[DefinitionDiagnostic]:
    diagnostics: list[DefinitionDiagnostic] = []
    pending: list[tuple[object, str, _Where]] = [(root, "", _Where())]
    while pending:
        value, path, where = pending.pop()
        if isinstance(value, _JsonObject):
            if _ENTRY_PATH.fullmatch(path):
                where = _entry_where(value)
            for key in value.duplicate_keys:
                diagnostics.append(
                    DefinitionDiagnostic(
                        code="duplicate-key",
                        message=f"key {key!r} appears more than once in one object; "
                        "JSON keys must be unique",
                        entry_id=where.entry_id,
                        field=_join(path, key),
                        location=where.location,
                    )
                )
            pending.extend((item, _join(path, key), where) for key, item in value.items())
        elif isinstance(value, list):
            items = cast(list[object], value)
            pending.extend((item, f"{path}[{index}]", where) for index, item in enumerate(items))
    return diagnostics


def _invalid_json(message: str, location: str | None = None) -> KPressDefinitionsError:
    return KPressDefinitionsError(
        [DefinitionDiagnostic(code="invalid-json", message=message, location=location)]
    )


def _decode_utf8(raw: bytes) -> str:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise _invalid_json(f"invalid JSON: the input is not UTF-8 (byte {exc.start})") from exc
    return text.removeprefix("﻿")


def _decode_json(text: str) -> object:
    try:
        data: object = json.loads(
            text, object_pairs_hook=_object_pairs, parse_constant=_reject_constant
        )
    except json.JSONDecodeError as exc:
        raise _invalid_json(
            f"invalid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}",
            f"{exc.lineno}:{exc.colno}",
        ) from exc
    except _NonStandardConstantError as exc:
        raise _invalid_json(f"invalid JSON: '{exc}' is not a JSON value") from exc
    except RecursionError as exc:
        raise _invalid_json("invalid JSON: the input is nested too deeply") from exc
    duplicates = _duplicate_key_diagnostics(data)
    if duplicates:
        raise KPressDefinitionsError(duplicates)
    return data


def load_definitions(source: str | bytes | os.PathLike[str]) -> DefinitionSet:
    """Load a version 1 JSON definition set.

    A path (any ``os.PathLike``) is read as UTF-8; ``str`` and ``bytes`` are JSON
    text. Raises ``KPressDefinitionsError`` for invalid JSON, duplicate keys, and
    shape problems. ``OSError`` from reading a path propagates unchanged.
    """

    if isinstance(source, os.PathLike):
        text = _decode_utf8(Path(source).read_bytes())
    elif isinstance(source, bytes):
        text = _decode_utf8(source)
    else:
        text = source
    return _parse(_decode_json(text))
