#!/usr/bin/env python3
"""Run a matrix-free structured HolyC operator in Aiwnios and compare references."""

from __future__ import annotations

import hashlib
import json
import math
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
CFG_PATH = HERE / "dataset.json"
HC_PATH = HERE / "MatrixFree.HC"
CFG = json.loads(CFG_PATH.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def flatten(state: dict[str, list[float]]) -> list[float]:
    return state["diagonal"] + state["left"] + state["right"] + state["bias"]


def objective(state: dict[str, list[float]], inputs: list[list[float]]) -> tuple[float, list[float], dict[str, list[float]], list[float]]:
    batch = CFG["batch"]
    targets = CFG["targets"]
    n_batch, width = len(batch), len(batch[0])
    predictions: list[float] = []
    deltas: list[list[float]] = []
    loss = 0.0
    for b in range(n_batch):
        latent = sum(inputs[b][i] * state["left"][i] for i in range(width))
        row = []
        delta_row = []
        for j in range(width):
            prediction = inputs[b][j] * state["diagonal"][j] + latent * state["right"][j] + state["bias"][j]
            error = prediction - targets[b][j]
            loss += 0.5 * error * error / (n_batch * width)
            row.append(prediction)
            delta_row.append(error / (n_batch * width))
        predictions.extend(row)
        deltas.append(delta_row)

    gd = [0.0] * width
    gu = [0.0] * width
    gv = [0.0] * width
    gb = [0.0] * width
    gx = [[0.0] * width for _ in range(n_batch)]
    for b in range(n_batch):
        latent = sum(inputs[b][i] * state["left"][i] for i in range(width))
        for j in range(width):
            delta = deltas[b][j]
            gd[j] += delta * inputs[b][j]
            gv[j] += delta * latent
            gb[j] += delta
        projected = sum(deltas[b][j] * state["right"][j] for j in range(width))
        for i in range(width):
            gu[i] += inputs[b][i] * projected
            gx[b][i] = deltas[b][i] * state["diagonal"][i] + state["left"][i] * projected
    gradients = {"diagonal": gd, "left": gu, "right": gv, "bias": gb}
    return loss, predictions, gradients, [value for row in gx for value in row]


def close_vectors(actual: list[float], expected: list[float], tolerance: float) -> tuple[bool, float]:
    if len(actual) != len(expected):
        return False, math.inf
    error = max((abs(a - b) for a, b in zip(actual, expected)), default=0.0)
    return error <= tolerance, error


def parse_values(output: str, marker: str) -> list[float]:
    match = re.search(rf"^{re.escape(marker)} values=([^\r\n]+)$", output, re.MULTILINE)
    if not match:
        return []
    try:
        return [float(item) for item in match.group(1).split(",")]
    except ValueError:
        return []


def main() -> int:
    if not EXE.is_file():
        raise SystemExit(f"Aiwnios executable not found: {EXE}")
    for name in ("HCRT2.BIN", "Registry.HC.Z"):
        source = RUNTIME_FIXTURE / name
        target = HERE / name
        if not source.is_file():
            raise SystemExit(f"Aiwnios runtime fixture missing: {source}")
        if not target.exists():
            shutil.copy2(source, target)

    state = {key: list(CFG[key]) for key in ("diagonal", "left", "right", "bias")}
    inputs = [list(row) for row in CFG["batch"]]
    loss, predictions, gradients, grad_x = objective(state, inputs)
    tolerance = float(CFG["absolute_tolerance"])
    epsilon = float(CFG["finite_difference_epsilon"])
    learning_rate = float(CFG["learning_rate"])

    # Independent dense reference: only the Python oracle constructs the equivalent matrix.
    width = len(state["diagonal"])
    dense = [
        [state["diagonal"][i] * (1.0 if i == j else 0.0) + state["left"][i] * state["right"][j]
         for j in range(width)]
        for i in range(width)
    ]
    dense_predictions = [
        [sum(row[i] * dense[i][j] for i in range(width)) + state["bias"][j] for j in range(width)]
        for row in inputs
    ]
    dense_flat = [value for row in dense_predictions for value in row]

    finite_parameter_gradients = []
    initial_parameters = flatten(state)
    for index in range(len(initial_parameters)):
        plus = initial_parameters[:]
        minus = initial_parameters[:]
        plus[index] += epsilon
        minus[index] -= epsilon
        def state_from(flat: list[float]) -> dict[str, list[float]]:
            return {"diagonal": flat[0:4], "left": flat[4:8], "right": flat[8:12], "bias": flat[12:16]}
        loss_plus = objective(state_from(plus), inputs)[0]
        loss_minus = objective(state_from(minus), inputs)[0]
        finite_parameter_gradients.append((loss_plus - loss_minus) / (2.0 * epsilon))

    finite_input_gradients = []
    for b in range(len(inputs)):
        for i in range(width):
            plus = [row[:] for row in inputs]
            minus = [row[:] for row in inputs]
            plus[b][i] += epsilon
            minus[b][i] -= epsilon
            finite_input_gradients.append((objective(state, plus)[0] - objective(state, minus)[0]) / (2.0 * epsilon))

    expected_update = {
        key: [value - learning_rate * grad for value, grad in zip(state[key], gradients[key])]
        for key in state
    }
    env = os.environ.copy()
    mingw = ROOT / "toolchain" / "msys64" / "mingw64" / "bin"
    env["PATH"] = str(mingw) + os.pathsep + env.get("PATH", "")
    command = [str(EXE), "-t", HERE.as_posix(), "-c", HC_PATH.name]
    run = subprocess.run(command, cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    output = run.stdout + run.stderr
    (HERE / "aiwnios-run.log").write_text(output, encoding="utf-8", newline="\n")

    loss_match = re.search(r"^TERI_LOSS value=([-+0-9.eE]+)$", output, re.MULTILINE)
    observed = {
        "predictions": parse_values(output, "TERI_Y"),
        "grad_diagonal": parse_values(output, "TERI_GD"),
        "grad_left": parse_values(output, "TERI_GLEFT"),
        "grad_right": parse_values(output, "TERI_GRIGHT"),
        "grad_bias": parse_values(output, "TERI_GBIAS"),
        "grad_inputs": parse_values(output, "TERI_GX"),
        "updated_diagonal": parse_values(output, "TERI_UPDATED_D"),
        "updated_left": parse_values(output, "TERI_UPDATED_LEFT"),
        "updated_right": parse_values(output, "TERI_UPDATED_RIGHT"),
        "updated_bias": parse_values(output, "TERI_UPDATED_BIAS"),
    }
    expected_parameters = flatten(gradients)
    observed_parameters = observed["grad_diagonal"] + observed["grad_left"] + observed["grad_right"] + observed["grad_bias"]
    expected_updated = flatten(expected_update)
    observed_updated = observed["updated_diagonal"] + observed["updated_left"] + observed["updated_right"] + observed["updated_bias"]
    ok_pred, err_pred = close_vectors(observed["predictions"], predictions, tolerance)
    ok_dense, err_dense = close_vectors(predictions, dense_flat, tolerance)
    ok_grad, err_grad = close_vectors(observed_parameters, expected_parameters, tolerance)
    ok_input, err_input = close_vectors(observed["grad_inputs"], grad_x, tolerance)
    ok_fd_params, err_fd_params = close_vectors(finite_parameter_gradients, expected_parameters, tolerance)
    ok_fd_inputs, err_fd_inputs = close_vectors(finite_input_gradients, grad_x, tolerance)
    observed_loss = float(loss_match.group(1)) if loss_match else math.nan
    loss_error = abs(observed_loss - loss)
    checks = {
        "aiwnios_exit_zero": run.returncode == 0,
        "forward_matches_python_reference": ok_pred,
        "matrix_free_reference_matches_dense_reference": ok_dense,
        "all_parameter_gradients_match_python": ok_grad,
        "input_gradients_match_python": ok_input,
        "finite_difference_checks_all_parameter_gradients": ok_fd_params,
        "finite_difference_checks_all_input_gradients": ok_fd_inputs,
        "loss_matches_python": loss_error <= tolerance,
        "one_sgd_update_matches_python": close_vectors(observed_updated, expected_updated, tolerance)[0],
    }
    runtime_files = [HERE / "HCRT2.BIN", HERE / "Registry.HC.Z"]
    report = {
        "experiment_id": CFG["experiment_id"],
        "status": "pass" if all(checks.values()) else "fail",
        "runtime": "Aiwnios on Windows; not original TempleOS",
        "command": command,
        "working_directory": str(HERE),
        "exit_code": run.returncode,
        "versions": {"python": sys.version, "python_executable": sys.executable, "platform": platform.platform(), "aiwnios_source_revision": subprocess.run(["git", "-C", str(SOURCE_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip(), "aiwnios_executable_sha256": digest(EXE)},
        "operator": CFG["operator"],
        "shape": {"batch": len(inputs), "width": width, "rank": 1},
        "parameter_count": {"diagonal_plus_rank_one": 16, "dense_affine_control": 20, "relative_parameter_saving": 0.2},
        "training": {"updates": 1, "optimizer": "SGD", "learning_rate": learning_rate, "corpus_used": False},
        "loss_python": loss,
        "loss_aiwnios": observed_loss,
        "loss_absolute_error": loss_error,
        "maximum_absolute_errors": {"forward": err_pred, "dense_reference": err_dense, "parameter_gradient": err_grad, "input_gradient": err_input, "finite_difference_parameter_gradient": err_fd_params, "finite_difference_input_gradient": err_fd_inputs},
        "finite_difference_epsilon": epsilon,
        "absolute_tolerance": tolerance,
        "checks": checks,
        "hashes": {str(path.relative_to(ROOT)).replace("\\", "/"): digest(path) for path in [CFG_PATH, HC_PATH, Path(__file__), EXE, *runtime_files, HERE / "aiwnios-run.log"]},
        "limitations": ["Aiwnios execution only; original TempleOS remains unverified.", "One hand-authored synthetic batch and one linear operator SGD update do not establish language-model behavior or convergence.", "Parameter-count savings are algebraic for this width/rank only; no serialized-size or runtime-speed benefit is claimed.", "The dense matrix is constructed only in the independent Python reference, not in the HolyC forward or backward computation."],
    }
    (HERE / "result.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "exit_code": run.returncode, "checks": checks, "max_errors": report["maximum_absolute_errors"], "report": str(HERE / "result.json")}, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
