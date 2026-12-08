#!/usr/bin/env python3
"""Record current artifact paths and canonical rerun commands for the M0 report."""

from __future__ import annotations

import json
from pathlib import Path
import re


OLD = "historical workspace (path omitted)"
NEW = "."
ROOT_PATTERN = re.compile(r"(?i)[A-Z]:[\\/](?:[^\\/]+[\\/])*TERI(?=[\\/]|$)")
REPORT = Path(__file__).resolve().parents[1] / "experiments" / "m0-reproduction" / "aiwnios-benchmark.json"


def replace_root(value: str) -> str:
    return ROOT_PATTERN.sub(NEW, value)


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report["historical_execution_workspace"] = OLD
    report["current_artifact_workspace"] = NEW
    for section in ("executable", "weights"):
        item = report.get(section)
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            item["historical_path"] = item["path"]
            item["path"] = replace_root(item["path"])
    if isinstance(report.get("last_log"), str):
        report["historical_last_log"] = report["last_log"]
        report["last_log"] = replace_root(report["last_log"])
    for repetition in report.get("repetitions", []):
        command = repetition.get("command")
        if isinstance(command, list):
            repetition["canonical_rerun_command"] = [
                replace_root(value) if isinstance(value, str) else value for value in command
            ]
    report["path_migration_note"] = (
        "The original command arrays record the actual historical execution path. "
        "Current artifact pointers and canonical_rerun_command values use repository-relative paths."
    )
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
