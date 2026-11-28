#!/usr/bin/env python3
"""Load the clean-room model through TERI's HolyC chat path under Aiwnios."""
from __future__ import annotations
import hashlib, json, os, platform, shutil, subprocess, sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
RUN = EXP / "runtime-smoke" / "run"
EXE = ROOT / "aiwnios" / "worktree" / "Aiwnios-main" / "aiwnios.exe"
MODEL = EXP / "TERI-cleanroom-v2.teri"
SOURCE_RUN = ROOT / "experiments" / "m1-templelm-chat-smoke-20261128" / "run"
SMOKE = b'''#include "T:/apps/TempleLM.HC";\n\nU8 prompt[32]="Hello";\nU8 too_long[257],reply[288];\nI64 i,reply_bytes;\nif(!TLMModelLoadV1("T:/model.teri")) {\n  "CLEANROOM_MODEL_REJECT %d\\n",TLMModelError; Exit;\n}\nif(!TLMChatReply(prompt,reply,288,6,0,1,1.0,1.0,77,&reply_bytes)) {\n  "CLEANROOM_REPLY_FAIL\\n"; Exit;\n}\nif(reply_bytes!=6) { "CLEANROOM_REPLY_LENGTH_FAIL %d\\n",reply_bytes; Exit; }\n"CLEANROOM_SYNTHETIC_PROMPT_OK GENERATED_BYTES=%d\\n",reply_bytes;\nfor(i=0;i<257;i++) too_long[i]='A';\ntoo_long[256]=0;\nif(TLMChatReply(too_long,reply,288,6,0,1,1.0,1.0,77,&reply_bytes)||reply_bytes) {\n  "CLEANROOM_CONTEXT_BOUND_FAIL\\n"; Exit;\n}\nif(!TLMChatIsExit("/exit")||TLMChatIsExit("/exitx")) {\n  "CLEANROOM_EXIT_COMMAND_FAIL\\n"; Exit;\n}\n"CLEANROOM_BOUNDS_AND_EXIT_OK\\n";\n"CLEANROOM_RUNTIME_SMOKE_PASS\\n";\nTLMModelFree;\nExit;\n'''

def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest().upper()

def main() -> int:
    if not EXE.is_file() or not MODEL.is_file():
        raise SystemExit("Aiwnios executable or clean-room .teri export is missing")
    (RUN / "apps").mkdir(parents=True, exist_ok=True)
    (RUN / "src").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "templeos" / "apps" / "TempleLM.HC", RUN / "apps" / "TempleLM.HC")
    for name in ("TLMSha256.HC", "TLMModelV1.HC", "TLMTokenizer.HC", "TLMGeneration.HC"):
        shutil.copy2(ROOT / "templeos" / "src" / name, RUN / "src" / name)
    for name in ("HCRT2.BIN", "Registry.HC.Z"):
        shutil.copy2(SOURCE_RUN / name, RUN / name)
    shutil.copy2(MODEL, RUN / "model.teri")
    (RUN / "CleanroomAppSmoke.HC").write_bytes(SMOKE)
    command = [str(EXE), "-t", RUN.as_posix(), "-c", "CleanroomAppSmoke.HC"]
    env = os.environ.copy()
    env["PATH"] = str(ROOT / "toolchain" / "msys64" / "mingw64" / "bin") + os.pathsep + env.get("PATH", "")
    result = subprocess.run(command, cwd=RUN, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", timeout=120, check=False)
    log_path = EXP / "runtime-smoke" / "aiwnios-run.log"
    log_path.write_text(result.stdout, encoding="utf-8", newline="\n")
    passed = result.returncode == 0 and "CLEANROOM_RUNTIME_SMOKE_PASS" in result.stdout
    paths = [EXE, MODEL, RUN / "CleanroomAppSmoke.HC", RUN / "model.teri",
             RUN / "apps" / "TempleLM.HC", *(RUN / "src" / n for n in
             ("TLMSha256.HC", "TLMModelV1.HC", "TLMTokenizer.HC", "TLMGeneration.HC")),
             RUN / "HCRT2.BIN", RUN / "Registry.HC.Z", log_path]
    report = {
        "experiment_id": "TERI-CLEANROOM-V2-AIWNIO-SMOKE-20261128",
        "status": "pass" if passed else "fail",
        "runtime": "Aiwnios on Windows x64; not original TempleOS",
        "command": command,
        "working_directory": str(RUN),
        "python": sys.version,
        "platform": platform.platform(),
        "exit_code": result.returncode,
        "checks": {
            "cleanroom_model_loaded": "CLEANROOM_MODEL_REJECT" not in result.stdout,
            "synthetic_prompt_through_tlmlm_reply": "CLEANROOM_SYNTHETIC_PROMPT_OK" in result.stdout,
            "bounded_context_rejection": "CLEANROOM_BOUNDS_AND_EXIT_OK" in result.stdout,
            "explicit_exit_recognized": "CLEANROOM_BOUNDS_AND_EXIT_OK" in result.stdout,
            "pass_marker": "CLEANROOM_RUNTIME_SMOKE_PASS" in result.stdout,
        },
        "artifacts_sha256": {str(path): sha(path) for path in paths},
        "limitations": [
            "Exercises a synthetic Hello prompt through the shared HolyC chat function under Aiwnios; it is not a quality benchmark.",
            "The interactive dialogs are not manually driven.",
            "Aiwnios success does not establish original TempleOS compatibility; the separate original TempleOS probe failed before model load.",
        ],
    }
    report_path = EXP / "runtime-smoke" / "report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "exit_code": result.returncode,
                      "log": str(log_path), "model_sha256": sha(MODEL)}, indent=2))
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
