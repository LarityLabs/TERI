#!/usr/bin/env python3
"""Compile/execute generated HolyC and parse generated DolDoc with local Aiwnios.

The runtime is used only as a validator. No Aiwnios source or documentation is
read into generated corpus records. Test-only runtime links live under ignored
datasets/cleanroom-teri-synthetic-v2/validation/T.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "datasets" / "cleanroom-teri-synthetic-v2"
VALIDATION = OUT / "validation"
TROOT = VALIDATION / "T"
V2DOC = VALIDATION / "doldoc_sources"
AIWNIOS_ROOT = ROOT / "aiwnios" / "worktree" / "Aiwnios-main"
AIWNIOS_EXE = AIWNIOS_ROOT / "aiwnios.exe"
HCRT = AIWNIOS_ROOT / "HCRT2.BIN"
MARKER_HC = "V2_HOLYC_ALL_200_OK"
MARKER_DD = "V2_DOLDOC_PARSE_ALL_200_OK"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ensure_junction(link: Path, target: Path) -> None:
    if link.exists():
        if not link.is_dir():
            raise RuntimeError(f"expected a directory link at {link}")
        return
    link.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_dir():
        raise RuntimeError(f"junction target is missing: {target}")
    command = f"New-Item -ItemType Junction -Path '{link}' -Target '{target}' | Out-Null"
    result = subprocess.run(["powershell.exe", "-NoProfile", "-Command", command], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"could not create validation junction {link}: {result.stdout}{result.stderr}")


def load_rows() -> list[dict]:
    data = (OUT / "records.jsonl").read_bytes()
    if any(byte > 0x7F for byte in data):
        raise RuntimeError("records JSONL is not ASCII")
    return [json.loads(line) for line in data.decode("ascii").splitlines() if line]


def prepare_runtime() -> None:
    if not AIWNIOS_EXE.is_file() or not HCRT.is_file():
        raise RuntimeError("pinned local Aiwnios executable/HCRT2.BIN is unavailable")
    TROOT.mkdir(parents=True, exist_ok=True)
    V2DOC.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HCRT, TROOT / "HCRT2.BIN")
    shutil.copy2(AIWNIOS_ROOT / "Src" / "Headers.HH", TROOT / "Headers.HH")
    for name in ("Src", "Doc", "God"):
        ensure_junction(TROOT / name, AIWNIOS_ROOT / name)
    ensure_junction(TROOT / "V2Doc", V2DOC)


def run_suite(rows: list[dict], domain: str, filename: str, marker: str) -> tuple[subprocess.CompletedProcess, Path]:
    source_path = VALIDATION / filename
    source_path.parent.mkdir(parents=True, exist_ok=True)
    suite = []
    if domain == "holyc":
        selected = [row for row in rows if row["domain"] == "holyc"]
        if len(selected) != 200:
            raise RuntimeError(f"expected 200 HolyC records, found {len(selected)}")
        for row in selected:
            suite.append(row["holyc_code"])
            args = ", ".join(str(value) for value in row["call_args"])
            call = f"{row['holyc_code'].split('(')[0].split()[-1]}({args})"
            suite.append(f'if ({call} != {row["expected_integer"]}) {{ Print("FAIL_{row["id"]}"); ExitAiwnios(81); }}')
    else:
        selected = [row for row in rows if row["domain"] == "doldoc"]
        if len(selected) != 200:
            raise RuntimeError(f"expected 200 DolDoc records, found {len(selected)}")
        V2DOC.mkdir(parents=True, exist_ok=True)
        for row in selected:
            doc_name = row["id"] + ".DD"
            doc_data = row["doldoc_source"].encode("ascii")
            (V2DOC / doc_name).write_bytes(doc_data)
            suite.append(f'if (!DocRead("V2Doc/{doc_name}")) {{ Print("FAIL_{row["id"]}"); ExitAiwnios(82); }}')
    suite.append(f'Print("{marker}");')
    suite.append("ExitAiwnios(0);")
    suite_data = ("\n".join(suite) + "\n").encode("ascii")
    source_path.write_bytes(suite_data)
    shutil.copy2(source_path, TROOT / filename)
    command = [str(AIWNIOS_EXE), "-c", "-t", str(TROOT), filename]
    result = subprocess.run(command, cwd=AIWNIOS_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    output = result.stdout.decode("ascii", errors="replace")
    (VALIDATION / f"{domain}_aiwnios_output.txt").write_bytes(output.encode("ascii", errors="replace"))
    if result.returncode != 0:
        raise RuntimeError(f"Aiwnios exited {result.returncode} for {domain}; inspect {domain}_aiwnios_output.txt")
    if marker not in output:
        raise RuntimeError(f"success marker absent for {domain}; inspect {domain}_aiwnios_output.txt")
    if "FAIL_V2-" in output or "Exception" in output or "ERROR:" in output:
        raise RuntimeError(f"Aiwnios reported a validation error for {domain}; inspect {domain}_aiwnios_output.txt")
    return result, source_path


def main() -> None:
    rows = load_rows()
    prepare_runtime()
    hc_result, hc_path = run_suite(rows, "holyc", "holyc_suite.HC", MARKER_HC)
    dd_result, dd_path = run_suite(rows, "doldoc", "doldoc_suite.HC", MARKER_DD)
    data = {
        "validator": "local Aiwnios command-line runtime; compiler/parser exercised via generated source and runtime calls",
        "validator_script_sha256": sha(Path(__file__).read_bytes()),
        "aiwnios_exe": str(AIWNIOS_EXE.relative_to(ROOT)),
        "aiwnios_exe_sha256": sha(AIWNIOS_EXE.read_bytes()),
        "hcrt_sha256": sha(HCRT.read_bytes()),
        "aiwnios_source_archive_sha256": "CD7DEF3296819E49C5E013A83342DE7AA04E664AC1F54837A24D93D6AB3D2181",
        "working_directory": "aiwnios/worktree/Aiwnios-main (local validation source tree)",
        "run_command_holyc": "aiwnios.exe -c -t <validation-root> holyc_suite.HC",
        "run_command_doldoc": "aiwnios.exe -c -t <validation-root> doldoc_suite.HC",
        "holyc_record_count": 200,
        "holyc_suite_sha256": sha(hc_path.read_bytes()),
        "holyc_marker": MARKER_HC,
        "holyc_exit_code": hc_result.returncode,
        "doldoc_record_count": 200,
        "doldoc_suite_sha256": sha(dd_path.read_bytes()),
        "doldoc_marker": MARKER_DD,
        "doldoc_exit_code": dd_result.returncode,
        "limitations": [
            "Aiwnios verification does not establish behavior or compatibility on original TempleOS.",
            "DolDoc verification uses Aiwnios DocRead parsing in command-line mode; visual rendering and layout were not verified.",
            "The local HCRT emits pre-existing function-header mismatch warnings; current successful outputs contain no ERROR diagnostics.",
            "The copied HCRT2.BIN and runtime junctions are validation-only and are not corpus records or training inputs.",
        ],
    }
    report = Path(__file__).resolve().parent / "tool_validation.json"
    report.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="ascii")
    print(f"PASS: Aiwnios exited 0 and emitted {MARKER_HC} after compiling and running 200 HolyC functions.")
    print(f"PASS: Aiwnios exited 0 and emitted {MARKER_DD} after DocRead parsed 200 generated DolDoc samples.")
    print(f"Report: {report}")


if __name__ == "__main__":
    main()
