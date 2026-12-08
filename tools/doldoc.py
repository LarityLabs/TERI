"""Lossless parser for a small, non-executing TempleOS DolDoc subset.

This module recognizes plain text, simple color tokens, and selected $-delimited
commands. Argument expressions are preserved as text and are never evaluated.
It is deliberately not a complete TempleOS DolDoc implementation or renderer.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TypeAlias


SUPPORTED_COMMANDS = frozenset({"TX", "FG", "BG", "FD", "BD", "ID", "UL", "IV", "BK", "LK", "SP"})
_COLOR_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
_COMMAND_HEAD = re.compile(r"(?P<code>[A-Z]{2})(?P<tail>.*)\Z")
_FLAG = re.compile(r"(?P<enabled>[+-])(?P<code>[A-Z]{1,2})")
_ARG_KEY = re.compile(r"[A-Z][A-Z0-9]*\Z")


class DolDocParseError(ValueError):
    """Raised when input falls outside the supported DolDoc subset."""


@dataclass(frozen=True)
class Text:
    value: str


@dataclass(frozen=True)
class Flag:
    enabled: bool
    code: str


@dataclass(frozen=True)
class Argument:
    """An argument expression, preserved without interpretation."""

    value: str
    key: str | None = None
    raw: str | None = None


@dataclass(frozen=True)
class Command:
    code: str
    flags: tuple[Flag, ...] = ()
    arguments: tuple[Argument, ...] = ()
    raw_body: str | None = None


@dataclass(frozen=True)
class ColorName:
    name: str
    raw_body: str | None = None


Node: TypeAlias = Text | Command | ColorName


def _find_tag_end(source: str, start: int) -> int:
    quoted = False
    escaped = False
    for index in range(start, len(source)):
        char = source[index]
        if escaped:
            escaped = False
            continue
        if quoted and char == "\\":
            escaped = True
            continue
        if char == '"':
            quoted = not quoted
            continue
        if char == "$" and not quoted:
            return index
    if quoted:
        raise DolDocParseError(f"unterminated quoted argument in tag at offset {start - 1}")
    raise DolDocParseError(f"unterminated DolDoc tag at offset {start - 1}")


def _split_unquoted(value: str, delimiter: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    quoted = False
    escaped = False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if quoted and char == "\\":
            escaped = True
            continue
        if char == '"':
            quoted = not quoted
            continue
        if char == delimiter and not quoted:
            pieces.append(value[start:index])
            start = index + 1
    if quoted:
        raise DolDocParseError("unterminated quoted argument")
    pieces.append(value[start:])
    return pieces


def _first_unquoted(value: str, target: str) -> int:
    quoted = False
    escaped = False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if quoted and char == "\\":
            escaped = True
            continue
        if char == '"':
            quoted = not quoted
        elif char == target and not quoted:
            return index
    if quoted:
        raise DolDocParseError("unterminated quoted argument")
    return -1


def _parse_argument(raw: str) -> Argument:
    stripped = raw.strip()
    if not stripped:
        raise DolDocParseError("empty argument")
    equals = _first_unquoted(stripped, "=")
    if equals < 0:
        return Argument(value=stripped, raw=raw)
    key = stripped[:equals].strip()
    value = stripped[equals + 1 :].strip()
    if not _ARG_KEY.fullmatch(key):
        raise DolDocParseError(f"invalid argument key {key!r}")
    if not value:
        raise DolDocParseError(f"argument {key} has no value")
    return Argument(value=value, key=key, raw=raw)


def _parse_command_body(body: str, offset: int) -> Node:
    stripped = body.strip()
    if not stripped:
        raise DolDocParseError(f"empty tag at offset {offset}")

    # The overview grammar also allows a bare color-name token such as $BLUE$.
    if "," not in stripped and _COLOR_NAME.fullmatch(stripped) and len(stripped) != 2:
        return ColorName(name=stripped, raw_body=body)

    parts = _split_unquoted(body, ",")
    head = parts[0].strip()
    match = _COMMAND_HEAD.fullmatch(head)
    if not match:
        raise DolDocParseError(f"invalid command head {head!r} at offset {offset}")
    code = match.group("code")
    if code not in SUPPORTED_COMMANDS:
        raise DolDocParseError(f"command {code!r} is outside the supported subset at offset {offset}")

    tail = match.group("tail")
    flags: list[Flag] = []
    while tail:
        flag_match = _FLAG.match(tail)
        if not flag_match:
            raise DolDocParseError(f"invalid flag syntax in {head!r} at offset {offset}")
        flags.append(Flag(enabled=flag_match.group("enabled") == "+", code=flag_match.group("code")))
        tail = tail[flag_match.end() :]

    arguments = tuple(_parse_argument(part) for part in parts[1:])
    return Command(code=code, flags=tuple(flags), arguments=arguments, raw_body=body)


def parse(source: str) -> tuple[Node, ...]:
    """Parse supported inline DolDoc markup while preserving all source bytes as text.

    Supported nodes are text, bare color names, and commands in
    ``SUPPORTED_COMMANDS``. Newlines and tabs remain ordinary text. No expression,
    link target, macro, or executable content is run.
    """

    if not isinstance(source, str):
        raise TypeError("DolDoc source must be str")
    nodes: list[Node] = []
    cursor = 0
    while cursor < len(source):
        start = source.find("$", cursor)
        if start < 0:
            nodes.append(Text(source[cursor:]))
            break
        if start > cursor:
            nodes.append(Text(source[cursor:start]))
        end = _find_tag_end(source, start + 1)
        nodes.append(_parse_command_body(source[start + 1 : end], start))
        cursor = end + 1
    return tuple(nodes)


def _format_argument(argument: Argument) -> str:
    if argument.raw is not None:
        return argument.raw
    if argument.key is None:
        return argument.value
    return f"{argument.key}={argument.value}"


def _format_command(command: Command) -> str:
    if command.raw_body is not None:
        return f"${command.raw_body}$"
    if command.code not in SUPPORTED_COMMANDS:
        raise DolDocParseError(f"command {command.code!r} is outside the supported subset")
    if not re.fullmatch(r"[A-Z]{2}", command.code):
        raise DolDocParseError(f"invalid command code {command.code!r}")
    head = command.code + "".join(("+" if flag.enabled else "-") + flag.code for flag in command.flags)
    args = ",".join(_format_argument(argument) for argument in command.arguments)
    return f"${head}{',' if args else ''}{args}$"


def serialize(nodes: tuple[Node, ...] | list[Node]) -> str:
    """Serialize parsed nodes; parsed tag bodies are retained byte-for-byte as text."""

    output: list[str] = []
    for node in nodes:
        if isinstance(node, Text):
            output.append(node.value)
        elif isinstance(node, ColorName):
            output.append(f"${node.raw_body if node.raw_body is not None else node.name}$")
        elif isinstance(node, Command):
            output.append(_format_command(node))
        else:  # pragma: no cover - protects callers constructing foreign node types
            raise TypeError(f"unsupported DolDoc node: {type(node).__name__}")
    return "".join(output)
