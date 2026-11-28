#!/usr/bin/env python3
"""Run and hash the isolated TERI TempleLM app-function smoke under Aiwnios."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
RUN = EXP / "run"
EXE = ROOT / "aiwnios" / "worktree" / "Aiwnios-main" / "aiwnios.exe"
FIXTURE_SOURCE = ROOT / "experiments" / "m1-format-smoke" / "aiwnios-generation-run" / "model.teri"
EXPECTED_FIXTURE_SHA256 = "66380B5E8EBF28134A3D18D602EB029F5E9FFFBA47872C6E8F8EE6FE8AFF4CE6"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> int:
    fixture_hash = sha256(RUN / "model.teri")
    if sha256(FIXTURE_SOURCE) != EXPECTED_FIXTURE_SHA256 or fixture_hash != EXPECTED_FIXTURE_SHA256:
        raise SystemExit("Fixture hash mismatch; refusing to run")
    command = [str(EXE), "-t", RUN.as_posix(), "-c", "TempleLMAppSmoke.HC"]
    env = os.environ.copy()
    env["PATH"] = str(ROOT / "toolchain" / "msys64" / "mingw64" / "bin") + os.pathsep + env.get("PATH", "")
    result = subprocess.run(command, cwd=RUN, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", timeout=120, check=False)
    log = EXP / "aiwnios-run.log"
    log.write_text(result.stdout, encoding="utf-8", newline="\n")
    passed = result.returncode == 0 and "APP_SMOKE_PASS" in result.stdout
    paths = [
        EXE, RUN / "TempleLMAppSmoke.HC", RUN / "apps" / "TempleLM.HC",
        RUN / "src" / "TLMSha256.HC", RUN / "src" / "TLMModelV1.HC",
        RUN / "src" / "TLMTokenizer.HC", RUN / "src" / "TLMGeneration.HC",
        RUN / "model.teri", RUN / "HCRT2.BIN", RUN / "Registry.HC.Z",
        ROOT / "templeos" / "apps" / "TempleLM.HC",
        ROOT / "experiments" / "m1-templelm-chat-smoke-20261128" / "TempleLMAppSmoke.HC",
        EXP / "run_smoke.py",
        log,
    ]
    report = {
        "experiment_id": "TERI-M1-TEMPLELM-CHAT-APP-SMOKE-20261128",
        "status": "pass" if passed else "fail",
        "runtime": "Aiwnios on Windows x64; not original TempleOS",
        "command": command,
        "working_directory": str(RUN),
        "python": sys.version,
        "platform": platform.platform(),
        "exit_code": result.returncode,
        "checks": {
            "verified_fixture_sha256": fixture_hash == EXPECTED_FIXTURE_SHA256,
            "synthetic_prompt_through_app_reply_function": "APP_SMOKE_SYNTHETIC_PROMPT_OK" in result.stdout,
            "bounded_context_rejection": "APP_SMOKE_BOUNDS_AND_EXIT_OK" in result.stdout,
            "explicit_exit_command_recognized": "APP_SMOKE_BOUNDS_AND_EXIT_OK" in result.stdout,
            "pass_marker": "APP_SMOKE_PASS" in result.stdout,
        },
        "artifacts_sha256": {str(path): sha256(path) for path in paths},
        "limitations": [
            "This executes the app's shared bounded reply and exit-command functions with synthetic input; the interactive GetStr/GetI64/GetF64 dialog was compiled but not manually driven.",
            "The fixture is a tiny baseline smoke artifact; output quality is poor and greedy output is whitespace-heavy.",
            "Aiwnios results do not establish compatibility or performance on original TempleOS, which remains gated by separate VM tests.",
            "Aiwnios emits existing missing T:/Headers.HH and God startup diagnostics plus function-signature warnings.",
        ],
    }
    (EXP / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "exit_code": result.returncode,
                      "log": str(log), "fixture_sha256": fixture_hash}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
