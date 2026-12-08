#!/usr/bin/env python3
"""Run an isolated one-step HolyC neuron experiment under Aiwnios."""
from __future__ import annotations
import hashlib, json, os, platform, re, subprocess, sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
EXE = ROOT / "aiwnios" / "worktree" / "Aiwnios-main" / "aiwnios.exe"
DATA = EXP / "dataset.json"
HC = EXP / "SingleNeuron.HC"
LOG = EXP / "aiwnios-run.log"
REPORT = EXP / "result.json"

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()

def loss(w: float, b: float, xs: list[float], ys: list[float]) -> float:
    return sum(0.5 * (w*x+b-y)**2 for x,y in zip(xs,ys)) / len(xs)

def main() -> int:
    cfg = json.loads(DATA.read_text(encoding="utf-8"))
    xs = [row["x"] for row in cfg["examples"]]
    ys = [row["target"] for row in cfg["examples"]]
    w0, b0 = cfg["initial"]["weight"], cfg["initial"]["bias"]
    lr, eps, tol = cfg["learning_rate"], cfg["finite_difference_epsilon"], cfg["absolute_tolerance"]
    n = len(xs)
    residuals = [w0*x+b0-y for x,y in zip(xs,ys)]
    l0 = loss(w0,b0,xs,ys)
    gw = sum(e*x for e,x in zip(residuals,xs))/n
    gb = sum(residuals)/n
    fdw = (loss(w0+eps,b0,xs,ys)-loss(w0-eps,b0,xs,ys))/(2*eps)
    fdb = (loss(w0,b0+eps,xs,ys)-loss(w0,b0-eps,xs,ys))/(2*eps)
    w1, b1 = w0-lr*gw, b0-lr*gb
    cmd = [str(EXE), "-t", str(EXP.as_posix()), "-c", HC.name]
    env = os.environ.copy()
    env["PATH"] = str(ROOT / "toolchain" / "msys64" / "mingw64" / "bin") + os.pathsep + env.get("PATH", "")
    try:
        run = subprocess.run(cmd, cwd=EXP, env=env, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=90, check=False)
        output = run.stdout + run.stderr
        LOG.write_text(output, encoding="utf-8", newline="\n")
    except Exception as exc:
        output = f"EXECUTION_EXCEPTION {type(exc).__name__}: {exc}\n"
        LOG.write_text(output, encoding="utf-8", newline="\n")
        run = None
    observed = {}
    match = re.search(r"TERI_NEURON n=(\d+) loss=([-+0-9.eE]+) grad_w=([-+0-9.eE]+) grad_b=([-+0-9.eE]+)", output)
    update = re.search(r"TERI_UPDATE weight=([-+0-9.eE]+) bias=([-+0-9.eE]+)", output)
    if match:
        observed = {"count": int(match.group(1)), "loss": float(match.group(2)),
                    "grad_weight": float(match.group(3)), "grad_bias": float(match.group(4))}
    if update:
        observed.update({"updated_weight": float(update.group(1)), "updated_bias": float(update.group(2))})
    errors = {}
    expected = {"loss": l0, "grad_weight": gw, "grad_bias": gb, "updated_weight": w1, "updated_bias": b1}
    for key, value in expected.items():
        if key in observed:
            errors[key] = abs(observed[key]-value)
    checks = {
        "aiwnios_exit_zero": run is not None and run.returncode == 0,
        "runtime_markers_present": match is not None and update is not None,
        "count_matches": observed.get("count") == n,
        "holyC_matches_python_within_tolerance": len(errors) == len(expected) and max(errors.values(), default=float("inf")) <= tol,
        "finite_difference_weight_matches_analytical": abs(fdw-gw) <= tol,
        "finite_difference_bias_matches_analytical": abs(fdb-gb) <= tol,
    }
    report = {
        "experiment_id": cfg["dataset_id"], "status": "pass" if all(checks.values()) else "fail",
        "runtime": "Aiwnios on Windows; not original TempleOS",
        "command": cmd, "working_directory": str(EXP), "exit_code": None if run is None else run.returncode,
        "environment": {"python": sys.version, "platform": platform.platform(), "cwd": str(EXP)},
        "loss_and_gradient": {"definition": "L(w,b)=sum_i 0.5*(w*x_i+b-y_i)^2 / N",
          "hand_derivation": "dL/dw=sum_i (w*x_i+b-y_i)*x_i/N; dL/db=sum_i (w*x_i+b-y_i)/N",
          "initial": {"weight": w0, "bias": b0}, "loss": l0,
          "analytical_gradient": {"weight": gw, "bias": gb},
          "central_finite_difference": {"epsilon": eps, "weight": fdw, "bias": fdb},
          "expected_update": {"learning_rate": lr, "weight": w1, "bias": b1}},
        "aiwnios_observed": observed, "absolute_errors_vs_python": errors,
        "absolute_tolerance": tol, "checks": checks,
        "sha256": {str(p.name): digest(p) for p in
                   (DATA, HC, Path(__file__), EXE, EXP / "HCRT2.BIN", EXP / "Registry.HC.Z", LOG)},
        "limitations": ["One linear neuron, one batch, one SGD update; not full-model training.",
                        "Synthetic numeric values only; no corpus or token/model integration.",
                        "Aiwnios execution does not establish original TempleOS behavior."],
    }
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "exit_code": report["exit_code"], "checks": checks,
                      "observed": observed, "errors": errors, "report": str(REPORT)}, indent=2))
    return 0 if report["status"] == "pass" else 1

if __name__ == "__main__":
    raise SystemExit(main())
