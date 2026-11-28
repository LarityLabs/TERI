#!/usr/bin/env python3
"""Normalize copied TERI configs and current artifact pointers to D:\\TERI."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OLD_WIN = "D:\\Lari-workspace\\TERI"
NEW_WIN = "D:\\TERI"
OLD_POSIX = "D:/Lari-workspace/TERI"
NEW_POSIX = "D:/TERI"
ROOT_PATTERN = re.compile(r"(?i)(D\$?:)(\\+|/+)Lari-workspace(\\+|/+)TERI")
TEXT_SUFFIXES = {
    ".txt", ".pc", ".cmake", ".ninja", ".yaml", ".yml", ".json", ".md",
    ".cfg", ".conf", ".ps1", ".sh", ".bat", ".make", ".mk", ".py",
}


def canonical(value: str) -> str:
    return ROOT_PATTERN.sub(lambda match: match.group(1) + match.group(2) + "TERI", value)


def normalize_value(value: Any, key: str = "") -> Any:
    if isinstance(value, dict):
        result = {}
        for child_key, child_value in value.items():
            if child_key.startswith("historical_"):
                result[child_key] = child_value
            else:
                result[child_key] = normalize_value(child_value, child_key)
        return result
    if isinstance(value, list):
        return [normalize_value(item, key) for item in value]
    if isinstance(value, str):
        return canonical(value)
    return value


def update_experiment_json() -> list[str]:
    updated: list[str] = []
    for path in sorted((ROOT / "experiments").rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        serialized = json.dumps(data, ensure_ascii=False)
        if "Lari-workspace" not in serialized:
            continue
        if isinstance(data, dict):
            data.setdefault("historical_execution_workspace", OLD_WIN)
            data.setdefault("current_artifact_workspace", NEW_WIN)
            for repetition in data.get("repetitions", []):
                if isinstance(repetition, dict) and isinstance(repetition.get("command"), list):
                    if not isinstance(repetition.get("historical_command"), list):
                        repetition["historical_command"] = repetition["command"]
                    if isinstance(repetition.get("canonical_rerun_command"), list):
                        repetition["command"] = repetition["canonical_rerun_command"]
        data = normalize_value(data)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        updated.append(str(path.relative_to(ROOT)))
    return updated


def update_generated_build_text() -> list[str]:
    updated: list[str] = []
    roots = [ROOT / "dependencies" / "build-sdl2",
             ROOT / "aiwnios" / "worktree" / "Aiwnios-main" / "build"]
    for base in roots:
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            normalized = canonical(text)
            if normalized != text:
                path.write_text(normalized, encoding="utf-8", newline="\n")
                updated.append(str(path.relative_to(ROOT)))
    return updated


def main() -> None:
    experiment_files = update_experiment_json()
    build_files = update_generated_build_text()
    print(json.dumps({"experiment_reports_updated": experiment_files,
                      "generated_build_files_updated": build_files,
                      "count": len(experiment_files) + len(build_files)}, indent=2))


if __name__ == "__main__":
    main()
