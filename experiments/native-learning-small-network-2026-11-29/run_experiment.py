#!/usr/bin/env python3
"""Run and independently check a tiny HolyC network under Aiwnios."""
import hashlib, json, os, platform, re, subprocess, sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
EXE = ROOT / "aiwnios" / "worktree" / "Aiwnios-main" / "aiwnios.exe"
HC = EXP / "SmallNetwork.HC"
CFG = json.loads((EXP / "dataset.json").read_text(encoding="utf-8"))
TOL = CFG["absolute_tolerance"]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()

def calc(params):
    w1, b1, w2, b2 = params[:4], params[4:6], params[6:8], params[8]
    gw1, gb1, gw2, gb2, loss, preds = [0.0]*4, [0.0]*2, [0.0]*2, 0.0, 0.0, []
    for x, y in zip(CFG["inputs"], CFG["targets"]):
        h = [b1[j] + sum(w1[j*2+k]*x[k] for k in range(2)) for j in range(2)]
        pred = b2 + sum(w2[j]*h[j] for j in range(2))
        e = pred-y
        preds.append(pred)
        loss += 0.5*e*e/len(CFG["inputs"])
        gb2 += e/len(CFG["inputs"])
        for j in range(2):
            gw2[j] += e*h[j]/len(CFG["inputs"])
            d = e*w2[j]
            gb1[j] += d/len(CFG["inputs"])
            for k in range(2): gw1[j*2+k] += d*x[k]/len(CFG["inputs"])
    return loss, gw1+gb1+gw2+[gb2], preds

def main():
    init = CFG["initial"]
    params = init["w1"]+init["b1"]+init["w2"]+[init["b2"]]
    loss, grad, preds = calc(params)
    eps, lr = CFG["finite_difference_epsilon"], CFG["learning_rate"]
    fd = []
    for i in range(len(params)):
        plus, minus = params[:], params[:]
        plus[i] += eps; minus[i] -= eps
        fd.append((calc(plus)[0]-calc(minus)[0])/(2*eps))
    updated = [p-lr*g for p,g in zip(params,grad)]
    env = os.environ.copy()
    env["PATH"] = str(ROOT/"toolchain"/"msys64"/"mingw64"/"bin")+os.pathsep+env.get("PATH", "")
    cmd = [str(EXE), "-t", EXP.as_posix(), "-c", HC.name]
    source = ROOT / "aiwnios" / "worktree" / "Aiwnios-main"
    try:
        aiwnios_revision = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
          capture_output=True, text=True, timeout=10, check=True).stdout.strip()
    except Exception as exc:
        aiwnios_revision = f"unavailable: {type(exc).__name__}: {exc}"
    try:
        run = subprocess.run(cmd, cwd=EXP, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        output, exit_code = run.stdout+run.stderr, run.returncode
    except Exception as exc:
        output, exit_code = f"EXECUTION_EXCEPTION {type(exc).__name__}: {exc}\n", None
    (EXP/"aiwnios-run.log").write_text(output, encoding="utf-8", newline="\n")
    m = re.search(r"TERI_NET loss=([-+0-9.eE]+) gw1=([^ ]+) gb1=([^ ]+) gw2=([^ ]+) gb2=([-+0-9.eE]+)", output)
    u = re.search(r"TERI_NET_UPDATE w1=([^ ]+) b1=([^ ]+) w2=([^ ]+) b2=([-+0-9.eE]+)", output)
    def nums(s): return [float(v) for v in s.split(",")]
    observed = None
    if m and u:
        observed = [float(m.group(1))]+nums(m.group(2))+nums(m.group(3))+nums(m.group(4))+[float(m.group(5))]
        observed_update = nums(u.group(1))+nums(u.group(2))+nums(u.group(3))+[float(u.group(4))]
    else: observed_update = []
    expected_obs = [loss]+grad
    checks = {
      "aiwnios_exit_zero": exit_code == 0,
      "runtime_markers_present": m is not None and u is not None,
      "holyc_forward_loss_and_analytical_gradient_match_python": len(observed)==len(expected_obs) and max(abs(a-b) for a,b in zip(observed,expected_obs))<=TOL,
      "holyc_update_matches_python": len(observed_update)==len(updated) and max(abs(a-b) for a,b in zip(observed_update,updated))<=TOL,
      "central_finite_difference_matches_all_analytical_gradients": max(abs(a-b) for a,b in zip(fd,grad))<=TOL,
    }
    paths = [CFG_PATH:=EXP/"dataset.json", HC, Path(__file__), EXE, EXP/"HCRT2.BIN", EXP/"Registry.HC.Z", EXP/"aiwnios-run.log"]
    report = {
      "experiment_id": CFG["dataset_id"], "status": "pass" if all(checks.values()) else "fail",
      "runtime": "Aiwnios on Windows; not original TempleOS", "command": cmd,
      "working_directory": str(EXP), "exit_code": exit_code,
      "versions": {"python": sys.version, "python_executable": sys.executable,
        "platform": platform.platform(), "aiwnios_source_revision": aiwnios_revision,
        "aiwnios_executable_sha256": digest(EXE)},
      "runner_command": ["python", str(Path(__file__).resolve())],
      "network": "2 inputs -> 2 linear hidden units -> 1 linear output; fully connected; batch mean of 0.5 squared error",
      "forward_predictions_python": preds, "loss_python": loss,
      "analytical_gradient_order": ["w1[0]", "w1[1]", "w1[2]", "w1[3]", "b1[0]", "b1[1]", "w2[0]", "w2[1]", "b2"],
      "gradient_python": grad, "central_finite_difference": fd, "finite_difference_epsilon": eps,
      "learning_rate": lr, "expected_updated_parameters": updated,
      "aiwnios_gradient_observed": observed, "aiwnios_update_observed": observed_update,
      "absolute_tolerance": TOL, "checks": checks,
      "sha256": {p.name: digest(p) for p in paths},
      "limitations": ["Fixed synthetic batch, fixed 2-2-1 architecture, linear activations, and one SGD update only.",
        "No corpus, tokenization, model format, convergence, or general training capability tested.",
        "Aiwnios evidence only; this is not an original TempleOS result."]
    }
    (EXP/"result.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "exit_code": exit_code, "checks": checks,
      "gradient": observed, "updated": observed_update, "report": str(EXP/"result.json")}, indent=2))
    return 0 if report["status"] == "pass" else 1

if __name__ == "__main__": raise SystemExit(main())
