#!/usr/bin/env python3
"""Drive a bounded HolyC procedure-induction and cold-reload pilot in Aiwnios."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE_ROOT = ROOT / "aiwnios" / "worktree" / "Aiwnios-main"
EXE = SOURCE_ROOT / "aiwnios.exe"
RUNTIME_FIXTURE = ROOT / "experiments" / "native-learning-small-network-2026-11-29"
SPEC_PATH = HERE / "spec.json"
LEARN_PATH = HERE / "Learn.HC"
SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def sha(path: Path) -> str:
    return digest(path.read_bytes())


def run_aiwnios(source: Path, log: Path) -> tuple[subprocess.CompletedProcess[str], str, int]:
    if not EXE.is_file():
        raise SystemExit(f"Aiwnios executable not found: {EXE}")
    for name in ("HCRT2.BIN", "Registry.HC.Z"):
        staged = HERE / name
        original = RUNTIME_FIXTURE / name
        if not staged.exists():
            if not original.is_file():
                raise SystemExit(f"Aiwnios runtime fixture missing: {original}")
            shutil.copy2(original, staged)
    env = os.environ.copy()
    mingw = ROOT / "toolchain" / "msys64" / "mingw64" / "bin"
    env["PATH"] = str(mingw) + os.pathsep + env.get("PATH", "")
    command = [str(EXE), "-t", HERE.as_posix(), "-c", source.name]
    process = subprocess.Popen(command, cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    try:
        stdout, stderr = process.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        process.terminate()
        try:
            stdout, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
        raise RuntimeError(f"Aiwnios exceeded 90 seconds; terminated PID {process.pid}")
    run = subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
    output = stdout + stderr
    log.write_text(output, encoding="utf-8", newline="\n")
    return run, output, process.pid


def parse_records(output: str) -> list[dict[str, int]]:
    pattern = re.compile(r"^TERI_LEARNED key=(\d+) op_count=(\d+) op0=(\d+) arg0=(-?\d+) op1=(\d+) arg1=(-?\d+) matching_programs=(\d+)$", re.MULTILINE)
    return [
        {"key": int(m[1]), "op_count": int(m[2]), "op0": int(m[3]), "arg0": int(m[4]), "op1": int(m[5]), "arg1": int(m[6]), "matching_programs": int(m[7])}
        for m in pattern.finditer(output)
    ]


def apply(record: dict[str, int], value: int) -> int:
    result = value
    for index in range(record["op_count"]):
        opcode = record[f"op{index}"]
        argument = record[f"arg{index}"]
        result = result + argument if opcode == 1 else result * argument
    return result


def render_cold_reload(records: list[dict[str, int]]) -> str:
    records = sorted(records, key=lambda item: item["key"])
    if [record["key"] for record in records] != [101, 202]:
        raise RuntimeError("unexpected learned record keys; refusing to serialize")
    keys = ",".join(str(record["key"]) for record in records)
    counts = ",".join(str(record["op_count"]) for record in records)
    op0 = ",".join(str(record["op0"]) for record in records)
    arg0 = ",".join(str(record["arg0"]) for record in records)
    op1 = ",".join(str(record["op1"]) for record in records)
    arg1 = ",".join(str(record["arg1"]) for record in records)
    return f'''// Generated from records emitted by Learn.HC, then compiled in a fresh Aiwnios process.
I64 record_keys[2]={{{keys}}};
I64 record_counts[2]={{{counts}}};
I64 record_op0[2]={{{op0}}};
I64 record_arg0[2]={{{arg0}}};
I64 record_op1[2]={{{op1}}};
I64 record_arg1[2]={{{arg1}}};

I64 FindRecord(I64 key)
{{
  I64 i;
  for(i=0;i<2;i++) if(record_keys[i]==key) return i;
  return -1;
}}
I64 FindWithout101(I64 key)
{{
  if(key==record_keys[1]) return 1;
  return -1;
}}
I64 FindWithout202(I64 key)
{{
  if(key==record_keys[0]) return 0;
  return -1;
}}
I64 ExecuteRecord(I64 index,I64 value)
{{
  I64 result=value;
  if(index<0) return -2147483647;
  if(record_counts[index]>0) {{
    if(record_op0[index]==1) result+=record_arg0[index];
    if(record_op0[index]==2) result*=record_arg0[index];
  }}
  if(record_counts[index]>1) {{
    if(record_op1[index]==1) result+=record_arg1[index];
    if(record_op1[index]==2) result*=record_arg1[index];
  }}
  return result;
}}

I64 test_a[3][2]={{{{-5,-7}},{{2,7}},{{7,17}}}};
I64 test_b[3][2]={{{{6,5}},{{-4,-5}},{{0,-1}}}};
I64 i,idx_a,idx_b,ok_a,ok_b,without_a,without_b,retain_b,retain_a,unknown;
I64 ya0,ya1,ya2,yb0,yb1,yb2;
idx_a=FindRecord(101); idx_b=FindRecord(202);
ya0=ExecuteRecord(idx_a,test_a[0][0]); ya1=ExecuteRecord(idx_a,test_a[1][0]); ya2=ExecuteRecord(idx_a,test_a[2][0]);
yb0=ExecuteRecord(idx_b,test_b[0][0]); yb1=ExecuteRecord(idx_b,test_b[1][0]); yb2=ExecuteRecord(idx_b,test_b[2][0]);
ok_a=(ya0==test_a[0][1]) && (ya1==test_a[1][1]) && (ya2==test_a[2][1]);
ok_b=(yb0==test_b[0][1]) && (yb1==test_b[1][1]) && (yb2==test_b[2][1]);
without_a=FindWithout101(101)<0; retain_b=FindWithout101(202)>=0;
without_b=FindWithout202(202)<0; retain_a=FindWithout202(101)>=0;
unknown=FindRecord(999)<0;
"TERI_COLD key=101 values=%d,%d,%d\\n",ya0,ya1,ya2;
"TERI_COLD key=202 values=%d,%d,%d\\n",yb0,yb1,yb2;
"TERI_COLD_CHECKS heldout101=%d heldout202=%d ablate101=%d retain202=%d ablate202=%d retain101=%d reject_unknown=%d\\n",ok_a,ok_b,without_a,retain_b,without_b,retain_a,unknown;
Exit;
'''


def main() -> int:
    if platform.system() != "Windows":
        raise SystemExit("this recorded Aiwnios command is Windows-specific")
    first_run, first_output, first_pid = run_aiwnios(LEARN_PATH, HERE / "learn-run.log")
    learned = parse_records(first_output)
    data_records = SPEC["records"]
    keys_match = [record["key"] for record in learned] == [item["key"] for item in data_records]
    unique_searches = len(learned) == 2 and all(record["matching_programs"] == 1 for record in learned)
    examples_fit = keys_match and all(
        all(apply(procedure, int(x)) == int(y) for x, y in source["training_examples"])
        for procedure, source in zip(learned, data_records)
    )
    if not (first_run.returncode == 0 and keys_match and unique_searches and examples_fit):
        raise SystemExit(f"native learner did not produce exactly two unique fitting procedures; inspect {HERE / 'learn-run.log'}")

    generated = HERE / "ColdReload.HC"
    generated.write_text(render_cold_reload(learned), encoding="utf-8", newline="\n")
    cold_run, cold_output, cold_pid = run_aiwnios(generated, HERE / "cold-reload-run.log")
    parsed_outputs = {}
    for key in (101, 202):
        match = re.search(rf"^TERI_COLD key={key} values=(-?\d+),(-?\d+),(-?\d+)$", cold_output, re.MULTILINE)
        parsed_outputs[str(key)] = [int(value) for value in match.groups()] if match else []
    checks_match = re.search(r"^TERI_COLD_CHECKS heldout101=(\d) heldout202=(\d) ablate101=(\d) retain202=(\d) ablate202=(\d) retain101=(\d) reject_unknown=(\d)$", cold_output, re.MULTILINE)
    observed_checks = [bool(int(value)) for value in checks_match.groups()] if checks_match else []
    expected_outputs = {
        str(item["key"]): [int(y) for _, y in item["heldout_examples"]]
        for item in data_records
    }
    heldout_match = parsed_outputs == expected_outputs
    check_names = ["heldout_101", "heldout_202", "ablate_101", "retain_202_after_ablation", "ablate_202", "retain_101_after_ablation", "reject_unknown_key"]
    checks = {
        "learner_process_exit_zero": first_run.returncode == 0,
        "two_keyed_records_induced": keys_match,
        "each_record_has_unique_fit_in_bounded_grammar": unique_searches,
        "all_training_examples_match_independent_integer_oracle": examples_fit,
        "generated_record_compiled_in_distinct_process": cold_run.returncode == 0 and first_pid != cold_pid,
        "cold_reload_heldout_outputs_match": heldout_match,
    }
    checks.update({name: value for name, value in zip(check_names, observed_checks)})
    checks["cold_reload_process_exit_zero"] = cold_run.returncode == 0
    record_path = HERE / "learned_record.json"
    record = {
        "experiment_id": SPEC["experiment_id"],
        "status": "pass" if all(checks.values()) else "fail",
        "records": learned,
        "record_origin": "induced_by_TERI-authored_HolyC_enumerator_from_TERI-authored_synthetic_examples",
        "second_record_added_incrementally": True,
        "source_examples": "spec.json; no third-party corpus",
        "heldout_expected_outputs": expected_outputs,
        "cold_reload_observed_outputs": parsed_outputs,
        "cold_reload_checks": dict(zip(check_names, observed_checks)),
        "execution": {
            "runtime": "Aiwnios on Windows; not original TempleOS",
            "first_process_id": first_pid,
            "cold_reload_process_id": cold_pid,
            "command_template": [str(EXE), "-t", str(HERE), "-c", "<HolyC source filename>"],
            "working_directory": str(HERE),
            "python": sys.version,
            "python_executable": sys.executable,
            "aiwnios_source_revision": subprocess.run(["git", "-C", str(SOURCE_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip(),
            "aiwnios_executable_sha256": sha(EXE),
        },
        "persistence": {
            "representation": "learned procedures emitted as generated HolyC source and compiled after starting a separate Aiwnios process",
            "serializer": "Python experiment harness rendered the native learner's emitted opcode/constant records",
            "native_holyc_file_write_verified": False,
            "record_key": "integer task key",
            "ablation": "each exact key excluded from a one-record shadow store while the other key is checked for retention",
        },
        "checks": checks,
        "hashes": {},
        "limitations": [
            "This is bounded integer program synthesis, not a neural-model learning result or autonomous TERI capability acquisition.",
            "Task examples, finite grammar, key identifiers, and held-out cases were authored by Larity Labs for this experiment.",
            "Only ADD-constant and MULTIPLY-constant programs of length at most two are searched; no natural-language reasoning is evaluated.",
            "Cold reload compiles a generated HolyC record source in a fresh Aiwnios process. Native HolyC file writing, original TempleOS execution, and crash-safe persistent memory are unverified.",
            "Ablation verifies key-level route removal in a one-record shadow store, not a general memory database implementation.",
            "No LARI code/runtime, external corpus, historical checkpoint, final-evaluation data, or paid compute was used.",
        ],
    }
    for path in [SPEC_PATH, LEARN_PATH, generated, Path(__file__), EXE, HERE / "HCRT2.BIN", HERE / "Registry.HC.Z", HERE / "learn-run.log", HERE / "cold-reload-run.log"]:
        record["hashes"][str(path.relative_to(ROOT)).replace("\\", "/")] = sha(path)
    record["checks"] = checks
    record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    write_report(record)
    print(json.dumps({"status": record["status"], "checks": checks, "records": learned, "cold_reload_outputs": parsed_outputs, "report": str(HERE / "REPORT.md")}, indent=2))
    return 0 if record["status"] == "pass" else 1


def write_report(record: dict[str, object]) -> None:
    checks = record["checks"]
    lines = [
        "# HolyC executable-knowledge pilot — 2026-12-03",
        "",
        f"**Status:** {record['status']}; two bounded procedures were induced and cold-reloaded under Aiwnios.",
        "",
        "## Method",
        "",
        "`Learn.HC` searches a finite typed integer procedure grammar: add a constant or multiply by a constant, with at most two operations and constants from −3 through 3. It induces a keyed record from four input/output examples for key 101, then adds a second keyed record from three examples for key 202. Identity operations and adjacent repeated operation kinds are removed from the grammar. Each training rule had exactly one matching canonical program.",
        "",
        "The generated records were serialized by the Python harness to `ColdReload.HC`. A separate Aiwnios process compiled that HolyC source and applied both procedures to three held-out inputs each. It then removed each exact key from a one-record shadow store, checked that the other record still routed, and rejected an unknown key. This is a cold-process source reload, not verified native HolyC file persistence.",
        "",
        "## Results",
        "",
        "| Record key | Induced program | Training examples | Held-out outputs |",
        "|---:|---|---:|---|",
    ]
    for item in record["records"]:
        ops = []
        for index in range(item["op_count"]):
            op = "ADD" if item[f"op{index}"] == 1 else "MULTIPLY"
            ops.append(f"{op} {item[f'arg{index}']}")
        source_spec = next(item_spec for item_spec in SPEC["records"] if item_spec["key"] == item["key"])
        outputs = ", ".join(str(value) for value in record["cold_reload_observed_outputs"].get(str(item["key"]), []))
        lines.append(f"| {item['key']} | `{' → '.join(ops)}` | {len(source_spec['training_examples'])} | {outputs} |")
    lines.extend(["", "### Checks", "", "| Check | Result |", "|---|---:|"])
    lines.extend(f"| `{name}` | {'PASS' if value else 'FAIL'} |" for name, value in checks.items())
    lines.extend([
        "",
        "## Provenance and limits",
        "",
        "All integer examples and held-out cases are TERI-authored synthetic data. No training corpus, existing model weight, LARI code or runtime, final-evaluation split, or paid compute was used. The program synthesizer and procedure executor are original TERI HolyC experiment code.",
        "",
        "This demonstrates only exact induction in a tiny bounded arithmetic grammar. It does not demonstrate neural learning, natural-language reasoning, autonomous capability acquisition, safe general-purpose executable knowledge, or TempleOS compatibility. Key ablation is a controlled routing experiment over these two records. Record serialization is performed by the Python harness; native HolyC file writing and durable restart are still unverified. Aiwnios is not original TempleOS.",
        "",
        "The design follows general research principles of typed procedures, held-out checks, cold reload, exact-record ablation, and transactional separation; no LARI implementation or runtime code was copied.",
        "",
        "Exact source, generated record, interpreter output, process IDs, versions, and SHA-256 values are in `learned_record.json`.",
        "",
    ])
    (HERE / "REPORT.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    raise SystemExit(main())
