#!/usr/bin/env python3
"""Three-seed robustness follow-up for one structured architecture and its control."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import random
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SCREEN = ROOT / "experiments" / "architecture-family-screen-v1-2026-12-03"
ARCHITECTURES = ("transformer_causal_v1", "diagonal_lowrank_recurrence_v1")
SEEDS = (20261203, 20261204, 20261205)
STEPS = 100
BATCH = 16
CONTEXT = 64
LEARNING_RATE = 5e-4
SAVE_EVERY = 25
TARGET_PARAMETERS = 172544
PROMOTION_RULE = {
    "mean_validation_nll_improvement_nats_minimum": 0.05,
    "paired_seed_wins_required": 3,
    "median_training_time_ratio_maximum": 1.25,
    "checkpoint_size_ratio_maximum": 1.10,
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def atomic_json(path: Path, obj: dict[str, object]) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    os.replace(temp, path)


def current_working_set() -> int | None:
    if os.name != "nt":
        return None

    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]

    try:
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        get_process = kernel32.GetCurrentProcess
        get_process.restype = ctypes.c_void_p
        query = psapi.GetProcessMemoryInfo
        query.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
        query.restype = ctypes.c_int
        if not query(get_process(), ctypes.byref(counters), counters.cb):
            return None
        return int(counters.WorkingSetSize)
    except (AttributeError, OSError):
        return None


def worker(architecture_id: str, seed: int) -> int:
    sys.path.insert(0, str(SCREEN))
    import torch
    from torch.nn import functional as F

    from architecture_api import ArchitectureModel, closest_budget_config, parameter_count
    from run_family_screen import evaluate, load_development_splits

    torch.set_num_threads(1)
    train_data, val_data, data_hashes = load_development_splits()
    config = closest_budget_config(architecture_id, TARGET_PARAMETERS)
    params = None
    run_dir = HERE / "runs" / architecture_id / f"seed-{seed}"
    run_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = run_dir / "checkpoint.pt"
    result_path = run_dir / "result.json"

    if result_path.exists():
        old = json.loads(result_path.read_text(encoding="utf-8"))
        if old.get("dataset_hashes") != data_hashes or old.get("seed") != seed or old.get("architecture_id") != architecture_id:
            raise RuntimeError(f"completed run identity mismatch; preserving {result_path}")
        if sha256(checkpoint_path.read_bytes()) != old.get("checkpoint_sha256"):
            raise RuntimeError(f"completed checkpoint hash mismatch; preserving {checkpoint_path}")
        print(json.dumps({"status": "preserved_verified_run", "architecture_id": architecture_id, "seed": seed, "result": str(result_path)}), flush=True)
        return 0

    torch.manual_seed(seed)
    random.seed(seed)
    model = ArchitectureModel(config)
    params = parameter_count(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    train_gen = torch.Generator().manual_seed(seed)
    initial_train_loss = evaluate(model, train_data)
    initial_validation_loss = evaluate(model, val_data)
    step = 0
    prior_elapsed = 0.0
    if checkpoint_path.exists():
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
        expected = {
            "format": "TERIArchitectureConfirmationCheckpointV1",
            "architecture_id": architecture_id,
            "seed": seed,
            "dataset_hashes": data_hashes,
            "target_updates": STEPS,
        }
        for key, value in expected.items():
            if checkpoint.get(key) != value:
                raise RuntimeError(f"partial checkpoint {key} mismatch; preserving {checkpoint_path}")
        model.load_state_dict(checkpoint["model_state"], strict=True)
        optimizer.load_state_dict(checkpoint["optimizer_state"])
        step = int(checkpoint["step"])
        prior_elapsed = float(checkpoint["elapsed_training_seconds"])
        initial_train_loss = float(checkpoint["initial_train_loss"])
        initial_validation_loss = float(checkpoint["initial_validation_loss"])
        torch.set_rng_state(checkpoint["torch_rng_state"])
        train_gen.set_state(checkpoint["sample_rng_state"])
        print(f"resuming {architecture_id} seed={seed} at update={step}", flush=True)

    sampled_peak = [current_working_set()]
    stop_sampling = threading.Event()

    def sample_memory() -> None:
        while not stop_sampling.wait(0.025):
            value = current_working_set()
            if value is not None and (sampled_peak[0] is None or value > sampled_peak[0]):
                sampled_peak[0] = value

    sampler = threading.Thread(target=sample_memory, name="teri-working-set-sampler", daemon=True)
    sampler.start()
    elapsed_this_process = 0.0
    try:
        model.train()
        for update in range(step + 1, STEPS + 1):
            step_started = time.perf_counter()
            starts = torch.randint(0, len(train_data) - CONTEXT - 1, (BATCH,), generator=train_gen)
            x = torch.stack([train_data[int(index) : int(index) + CONTEXT] for index in starts])
            y = torch.stack([train_data[int(index) + 1 : int(index) + CONTEXT + 1] for index in starts])
            optimizer.zero_grad(set_to_none=True)
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, 128), y.reshape(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            elapsed_this_process += time.perf_counter() - step_started
            if update % SAVE_EVERY == 0 or update == STEPS:
                checkpoint = {
                    "format": "TERIArchitectureConfirmationCheckpointV1",
                    "architecture_api_version": config.api_version,
                    "architecture_id": architecture_id,
                    "architecture_config": config.to_dict(),
                    "parameter_count": params,
                    "seed": seed,
                    "step": update,
                    "target_updates": STEPS,
                    "optimizer": "AdamW",
                    "learning_rate": LEARNING_RATE,
                    "batch_size": BATCH,
                    "context": CONTEXT,
                    "model_state": model.state_dict(),
                    "optimizer_state": optimizer.state_dict(),
                    "torch_rng_state": torch.get_rng_state(),
                    "sample_rng_state": train_gen.get_state(),
                    "initial_train_loss": initial_train_loss,
                    "initial_validation_loss": initial_validation_loss,
                    "elapsed_training_seconds": prior_elapsed + elapsed_this_process,
                    "dataset_hashes": data_hashes,
                    "trained_from_random_initialization": True,
                    "historical_checkpoint_inheritance": False,
                    "final_eval_payload_opened": False,
                }
                temp_checkpoint = checkpoint_path.with_suffix(".pt.tmp")
                torch.save(checkpoint, temp_checkpoint)
                os.replace(temp_checkpoint, checkpoint_path)
                print(f"{architecture_id} seed={seed} update={update}/{STEPS}", flush=True)
    finally:
        stop_sampling.set()
        sampler.join(timeout=2)

    total_training_seconds = prior_elapsed + elapsed_this_process
    final_train_loss = evaluate(model, train_data)
    final_validation_loss = evaluate(model, val_data)
    checkpoint_bytes = checkpoint_path.read_bytes()
    checkpoint_readback = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    reloaded = ArchitectureModel(config)
    reloaded.load_state_dict(checkpoint_readback["model_state"], strict=True)
    reloaded.eval()
    model.eval()
    probe = val_data.unfold(0, CONTEXT + 1, CONTEXT)[0, :-1].unsqueeze(0)
    with torch.no_grad():
        original_logits = model(probe)
        reloaded_logits = reloaded(probe)
    cold_load_error = float((original_logits - reloaded_logits).abs().max())
    cold_load_exact = torch.equal(original_logits, reloaded_logits)
    if not cold_load_exact:
        raise RuntimeError(f"checkpoint cold-load output differs (max absolute error {cold_load_error})")
    result = {
        "architecture_id": architecture_id,
        "seed": seed,
        "architecture_api_version": config.api_version,
        "architecture_config": config.to_dict(),
        "parameters": params,
        "parameter_budget_target": TARGET_PARAMETERS,
        "parameter_budget_relative_error": params / TARGET_PARAMETERS - 1.0,
        "optimizer": "AdamW",
        "learning_rate": LEARNING_RATE,
        "updates": STEPS,
        "batch_size": BATCH,
        "context": CONTEXT,
        "input_token_positions": STEPS * BATCH * CONTEXT,
        "initial_train_loss": initial_train_loss,
        "final_train_loss": final_train_loss,
        "initial_validation_loss": initial_validation_loss,
        "final_validation_loss": final_validation_loss,
        "train_loss_improvement": initial_train_loss - final_train_loss,
        "validation_loss_improvement": initial_validation_loss - final_validation_loss,
        "validation_improvement_per_parameter": (initial_validation_loss - final_validation_loss) / params,
        "training_seconds": total_training_seconds,
        "positions_per_second": (STEPS * BATCH * CONTEXT) / total_training_seconds if total_training_seconds else None,
        "validation_improvement_per_cpu_second": (initial_validation_loss - final_validation_loss) / total_training_seconds if total_training_seconds else None,
        "peak_working_set_bytes_sampled": sampled_peak[0],
        "working_set_sample_interval_ms": 25,
        "checkpoint_bytes": len(checkpoint_bytes),
        "checkpoint_sha256": sha256(checkpoint_bytes),
        "checkpoint_cold_load_exact_output_parity": cold_load_exact,
        "checkpoint_cold_load_max_absolute_error": cold_load_error,
        "checkpoint_format": "TERIArchitectureConfirmationCheckpointV1",
        "checkpoint_resumable_state": ["model_state", "optimizer_state", "torch_rng_state", "sample_rng_state", "update"],
        "dataset_hashes": data_hashes,
        "data_splits_opened": ["train", "validation"],
        "final_eval_payload_opened": False,
        "trained_from_random_initialization": True,
        "historical_checkpoint_inheritance": False,
        "python": sys.version,
        "python_executable": sys.executable,
        "torch": torch.__version__,
        "device": "cpu",
        "threads": torch.get_num_threads(),
    }
    atomic_json(result_path, result)
    print(json.dumps({"status": "completed", "architecture_id": architecture_id, "seed": seed, "validation_loss": final_validation_loss, "training_seconds": total_training_seconds, "checkpoint_sha256": result["checkpoint_sha256"]}), flush=True)
    return 0


def analyze() -> dict[str, object]:
    runs = []
    for architecture_id in ARCHITECTURES:
        for seed in SEEDS:
            path = HERE / "runs" / architecture_id / f"seed-{seed}" / "result.json"
            if not path.is_file():
                raise RuntimeError(f"missing completed run: {path}")
            result = json.loads(path.read_text(encoding="utf-8"))
            if result.get("final_eval_payload_opened") is not False:
                raise RuntimeError("a run has an invalid final-evaluation boundary")
            if result.get("input_token_positions") != STEPS * BATCH * CONTEXT:
                raise RuntimeError("matched input-token budget mismatch")
            runs.append(result)
    by_arch = {arch: {run["seed"]: run for run in runs if run["architecture_id"] == arch} for arch in ARCHITECTURES}
    structured = by_arch["diagonal_lowrank_recurrence_v1"]
    control = by_arch["transformer_causal_v1"]
    paired = []
    for seed in SEEDS:
        s, c = structured[seed], control[seed]
        if s["dataset_hashes"] != c["dataset_hashes"]:
            raise RuntimeError("paired architectures did not use the same data digests")
        paired.append({
            "seed": seed,
            "transformer_validation_nll": c["final_validation_loss"],
            "structured_validation_nll": s["final_validation_loss"],
            "transformer_training_seconds": c["training_seconds"],
            "structured_training_seconds": s["training_seconds"],
            "structured_minus_transformer_validation_nll": s["final_validation_loss"] - c["final_validation_loss"],
            "structured_minus_transformer_train_seconds": s["training_seconds"] - c["training_seconds"],
            "structured_minus_transformer_parameters": s["parameters"] - c["parameters"],
            "structured_minus_transformer_checkpoint_bytes": s["checkpoint_bytes"] - c["checkpoint_bytes"],
        })
    s_val = [structured[seed]["final_validation_loss"] for seed in SEEDS]
    c_val = [control[seed]["final_validation_loss"] for seed in SEEDS]
    mean_gain = statistics.mean(c_val) - statistics.mean(s_val)
    wins = sum(item["structured_minus_transformer_validation_nll"] < 0 for item in paired)
    time_ratio = statistics.median(structured[seed]["training_seconds"] / control[seed]["training_seconds"] for seed in SEEDS)
    size_ratio = statistics.median(structured[seed]["checkpoint_bytes"] / control[seed]["checkpoint_bytes"] for seed in SEEDS)
    passes_rule = (
        mean_gain >= PROMOTION_RULE["mean_validation_nll_improvement_nats_minimum"]
        and wins >= PROMOTION_RULE["paired_seed_wins_required"]
        and time_ratio <= PROMOTION_RULE["median_training_time_ratio_maximum"]
        and size_ratio <= PROMOTION_RULE["checkpoint_size_ratio_maximum"]
    )
    return {
        "campaign_id": "TERI-ARCHITECTURE-CONFIRMATION-V1-20261203",
        "status": "complete",
        "scope": "TempleOS/HolyC/DolDoc-specialized research; not intended to substitute for OpenAI models or services",
        "architecture_api_version": 1,
        "architectures": list(ARCHITECTURES),
        "seeds": list(SEEDS),
        "training": {"updates": STEPS, "batch_size": BATCH, "context": CONTEXT, "input_positions_per_run": STEPS * BATCH * CONTEXT, "optimizer": "AdamW", "learning_rate": LEARNING_RATE, "device": "CPU", "threads": 1},
        "data_splits_opened": ["train", "validation"],
        "final_eval_payload_opened": False,
        "dataset_hashes": next(iter(runs))["dataset_hashes"],
        "promotion_rule": PROMOTION_RULE,
        "summary": {
            "transformer_mean_final_validation_nll": statistics.mean(c_val),
            "transformer_sample_sd_final_validation_nll": statistics.stdev(c_val),
            "structured_mean_final_validation_nll": statistics.mean(s_val),
            "structured_sample_sd_final_validation_nll": statistics.stdev(s_val),
            "mean_validation_nll_improvement_nats": mean_gain,
            "paired_seed_wins": wins,
            "structured_to_transformer_median_training_time_ratio": time_ratio,
            "structured_to_transformer_median_checkpoint_size_ratio": size_ratio,
            "promotion_rule_passed": passes_rule,
        },
        "paired_differences": paired,
        "execution_order": [
            {"seed": seed, "architecture_order": list(ARCHITECTURES if index % 2 == 0 else tuple(reversed(ARCHITECTURES)))}
            for index, seed in enumerate(SEEDS)
        ],
        "runs": runs,
        "limitations": [
            "Three seeds and 100 updates are a confirmation screen, not a powered statistical study.",
            "The structured candidate was selected using the earlier screen's validation loss; this follow-up reuses that validation split and is not independent confirmation.",
            "The byte-tokenized CPython tutorial-code tranche is not a HolyC/DolDoc task benchmark.",
            "Validation loss does not establish useful language capability or TempleOS compatibility.",
            "Sampled working set is a 25 ms polling estimate, not a hardware counter or precise transient peak.",
            "The diagonal-plus-low-rank recurrence does not remove dense embeddings, input/gate projections, or output layers.",
            "Checkpoint artifacts remain local pending the separate artifact-provenance and redistribution review.",
        ],
    }


def write_report(summary: dict[str, object]) -> None:
    a = summary["summary"]
    lines = [
        "# Three-seed architecture confirmation — 2026-12-03",
        "",
        f"**Status:** {summary['status']}; promotion rule {'passed' if a['promotion_rule_passed'] else 'not met'}.",
        "",
        "## Method",
        "",
        "This is a three-seed robustness follow-up to the 15-family, one-seed, 20-update screen. It compares the existing causal Transformer control with diagonal low-rank recurrence, selected after observing that screen's validation results. Each used three fresh random initializations, the same CPython training/validation manifest cleared for training, 100 AdamW updates, batch 16, context 64, and exactly 102,400 input positions. Both architectures use family-specific configurations nearest 172,544 parameters. The final-evaluation split was not opened. The promotion rule was fixed before this follow-up, but reuse of the validation split means these results are not independent confirmation.",
        "",
        "The paired seeds use the same seed value and data-window sampler. Models were initialized from random parameters; no TERRY or earlier TERI checkpoint was inherited. Checkpoints save model, optimizer, random-generator states, and update number every 25 updates through atomic replacement, so an interrupted run can resume. Execution order alternates by seed to reduce order and warm-cache bias; the exact order is recorded in `results.json`. Timing sums per-update sampling, forward/backward, and optimizer-step intervals, excluding evaluation, Python startup, monitoring, and checkpoint serialization.",
        "",
        "## Results",
        "",
        f"| Architecture | Parameters | Mean final train loss | Mean final validation NLL | Sample SD validation NLL | Mean Δvalidation/parameter | Mean Δvalidation/CPU-second | Mean training seconds | Median positions/s | Median sampled peak WS | Median checkpoint bytes |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arch in summary["architectures"]:
        group = [run for run in summary["runs"] if run["architecture_id"] == arch]
        val = [run["final_validation_loss"] for run in group]
        train = [run["final_train_loss"] for run in group]
        seconds = [run["training_seconds"] for run in group]
        rates = [run["positions_per_second"] for run in group]
        per_parameter = [run["validation_improvement_per_parameter"] for run in group]
        per_second = [run["validation_improvement_per_cpu_second"] for run in group]
        memory = [run["peak_working_set_bytes_sampled"] for run in group if run["peak_working_set_bytes_sampled"] is not None]
        sizes = [run["checkpoint_bytes"] for run in group]
        memory_mb = f"{statistics.median(memory) / (1024 * 1024):.1f} MiB" if memory else "not measured"
        lines.append(f"| `{arch}` | {group[0]['parameters']:,} | {statistics.mean(train):.5f} | {statistics.mean(val):.5f} | {statistics.stdev(val):.5f} | {statistics.mean(per_parameter):.8f} | {statistics.mean(per_second):.5f} | {statistics.mean(seconds):.3f} | {statistics.median(rates):.0f} | {memory_mb} | {statistics.median(sizes):,} |")
    lines.extend([
        "",
        "### Paired seed results",
        "",
        "| Seed | Transformer validation NLL | Structured validation NLL | Structured − Transformer | Transformer seconds | Structured seconds |",
        "|---:|---:|---:|---:|---:|---:|",
        *[f"| {pair['seed']} | {pair['transformer_validation_nll']:.5f} | {pair['structured_validation_nll']:.5f} | {pair['structured_minus_transformer_validation_nll']:+.5f} | {pair['transformer_training_seconds']:.3f} | {pair['structured_training_seconds']:.3f} |" for pair in summary["paired_differences"]],
        "",
        f"The structured candidate's mean validation-NLL improvement over the Transformer control was **{a['mean_validation_nll_improvement_nats']:.5f} nats** across paired seeds, with **{a['paired_seed_wins']}/3** seed wins. Median structured/control training-time ratio was **{a['structured_to_transformer_median_training_time_ratio']:.3f}**; median checkpoint-size ratio was **{a['structured_to_transformer_median_checkpoint_size_ratio']:.3f}**.",
        "",
        "Promotion required at least 0.05 nats mean validation-NLL improvement, wins on all three paired seeds, no more than 1.25× median training time, and no more than 1.10× median checkpoint size. This is a screening rule, not a significance test. Passing only advances the candidate to more seeds and task-based evaluation; it does not qualify a model release.",
        "",
        "## Evidence and limits",
        "",
        "Per-seed losses, wall times, sampled working sets, parameter counts, checkpoint sizes and hashes are in `results.json`; resumable local checkpoints are ignored by Git. The train and validation payload hashes are recorded there. No final-evaluation payload, historical checkpoint, paid compute, original TempleOS guest, or LARI code/runtime was used.",
        "",
        "This is a byte-tokenized CPython tutorial-code fit comparison. It does not measure HolyC/DolDoc competency, native execution, generalization beyond the fixed validation split, original TempleOS inference, or user-facing capability. Checkpoint redistribution remains subject to the separate provenance review.",
        "",
    ])
    (HERE / "REPORT.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def orchestrate() -> int:
    for seed_index, seed in enumerate(SEEDS):
        order = ARCHITECTURES if seed_index % 2 == 0 else tuple(reversed(ARCHITECTURES))
        for architecture_id in order:
            command = [sys.executable, str(Path(__file__).resolve()), "--run-one", architecture_id, str(seed)]
            run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            log_path = HERE / "runs" / architecture_id / f"seed-{seed}" / "worker.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(run.stdout + ("\n--- stderr ---\n" + run.stderr if run.stderr else ""), encoding="utf-8", newline="\n")
            print(run.stdout, end="", flush=True)
            if run.returncode:
                print(run.stderr, file=sys.stderr, flush=True)
                print(f"stopped at {architecture_id} seed={seed}; rerun to resume from its last atomic checkpoint", file=sys.stderr)
                return run.returncode
    summary = analyze()
    summary["source_sha256"] = sha256(Path(__file__).read_bytes())
    summary["architecture_api_sha256"] = sha256((SCREEN / "architecture_api.py").read_bytes())
    summary["training_harness_sha256"] = sha256((SCREEN / "run_family_screen.py").read_bytes())
    atomic_json(HERE / "results.json", summary)
    write_report(summary)
    print(json.dumps({"campaign": summary["campaign_id"], "summary": summary["summary"], "report": str(HERE / "REPORT.md")}, indent=2), flush=True)
    return 0


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == "--run-one":
        return worker(sys.argv[2], int(sys.argv[3]))
    if len(sys.argv) != 1:
        raise SystemExit("usage: run_confirmation.py [--run-one ARCHITECTURE_ID SEED]")
    return orchestrate()


if __name__ == "__main__":
    raise SystemExit(main())
