from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from tools.doldoc import Command, parse, serialize  # noqa: E402


FIXTURES = (
    ("TERI_DolDoc_FieldNote.DD", ["FG", "TX", "FG", "FG", "FG", "ID", "ID", "UL", "UL", "LK"]),
    ("TERI_DolDoc_Guide.DD", ["FG", "FG", "ID", "ID"]),
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    records = []
    for filename, expected_codes in FIXTURES:
        path = HERE / filename
        raw = path.read_bytes()
        source = raw.decode("utf-8")
        nodes = parse(source)
        rendered = serialize(nodes).encode("utf-8")
        commands = [node for node in nodes if isinstance(node, Command)]
        actual_codes = [command.code for command in commands]
        if rendered != raw:
            raise SystemExit(f"round-trip mismatch: {filename}")
        if actual_codes != expected_codes:
            raise SystemExit(f"command sequence mismatch for {filename}: {actual_codes}")
        if any(command.code == "MA" for command in commands):
            raise SystemExit(f"unexpected executable macro in {filename}")
        links_preserved = []
        for command in commands:
            if command.code == "LK":
                links_preserved.append([arg.value for arg in command.arguments])
        if filename == "TERI_DolDoc_FieldNote.DD":
            expected_link = ['"Read the local guide"', '"FI:::/TERI/TERI_DolDoc_Guide.DD"']
            if links_preserved != [expected_link]:
                raise SystemExit(f"link arguments changed: {links_preserved}")
            if not (HERE / "TERI_DolDoc_Guide.DD").is_file():
                raise SystemExit("local link target fixture is missing")

        records.append(
            {
                "path": filename,
                "bytes": len(raw),
                "sha256": sha256(raw),
                "round_trip_exact": True,
                "command_codes": actual_codes,
                "links_preserved_as_strings": links_preserved,
            }
        )

    parser_path = REPO / "tools" / "doldoc.py"
    result = {
        "schema": "teri-doldoc-fixture-validation-v1",
        "python": platform.python_version(),
        "workspace": str(REPO),
        "parser_sha256": sha256(parser_path.read_bytes()),
        "fixtures": records,
        "host_parse_round_trip": "PASS",
        "native_templeos_parse_render": "NOT_RUN",
        "aiwnios": "NOT_RUN (the current host parser check does not exercise Aiwnios DolDoc rendering)",
        "limitations": [
            "The host parser validates only TERI's documented DolDoc subset and exact serialization.",
            "It does not establish original TempleOS acceptance, layout, link navigation, or rendering.",
            "The link target is a local fixture path; the parser does not resolve or open it.",
        ],
    }
    evidence = HERE / "evidence"
    evidence.mkdir(exist_ok=True)
    output = evidence / "validation.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
