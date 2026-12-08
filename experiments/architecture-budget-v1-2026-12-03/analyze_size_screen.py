#!/usr/bin/env python3
"""Summarize recorded architecture-budget runs without loading checkpoint tensors."""

from __future__ import annotations

import csv
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent
SUMMARY_PATH = BASE / "run-summary.json"
EXPECTED_MANIFEST_SHA = "40BAE0A476E7C5624B55138A23F7AD6A71C0C0446D0EC6722FAD1FA0D081401E"


def sample_sd(values: list[float]) -> float | None:
    return statistics.stdev(values) if len(values) > 1 else None


def main() -> int:
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    rows: list[dict[str, object]] = []
    for run in summary["runs"]:
        trainer = run["trainer_result"]
        metrics_path = ROOT / run["metrics_path"]
        metrics = [json.loads(line) for line in metrics_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        first = metrics[0]
        last = metrics[-1]
        trainer_seconds = float(trainer["elapsed_seconds"])
        positions = int(trainer["token_positions"])
        params = int(trainer["parameters"])
        train_drop = float(first["train_loss"] - last["train_loss"])
        checkpoint_path = ROOT / run["checkpoint_path"]
        config = next(x for x in json.loads((BASE / "campaign.json").read_text(encoding="utf-8"))["runs"] if x["id"] == run["id"])
        checkpoint_sha = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest().upper()
        metrics_sha = hashlib.sha256(metrics_path.read_bytes()).hexdigest().upper()
        config_sha = hashlib.sha256((ROOT / config["config_path"]).read_bytes()).hexdigest().upper()
        runtime = trainer["runtime"]
        row = {
            "run_id": run["id"],
            "size_label": config["size_label"],
            "seed": config["seed"],
            "parameters": params,
            "steps": int(trainer["step"]),
            "starting_step": int(runtime["starting_step"]),
            "token_positions": positions,
            "train_loss_step1": float(first["train_loss"]),
            "train_loss_step100": float(last["train_loss"]),
            "train_loss_drop": train_drop,
            "train_loss_drop_per_parameter": train_drop / params,
            "train_loss_drop_per_trainer_second": train_drop / trainer_seconds,
            "validation_loss_first": float(next(x["validation_loss"] for x in metrics if x.get("validation_loss") is not None)),
            "validation_loss_step100": float(trainer["last_validation_loss"]),
            "trainer_elapsed_seconds": trainer_seconds,
            "process_wall_seconds": run.get("wall_seconds"),
            "process_cpu_seconds": None,
            "positions_per_trainer_second": positions / trainer_seconds,
            "positions_per_process_wall_second": positions / run["wall_seconds"] if run.get("wall_seconds") else None,
            "checkpoint_bytes": checkpoint_path.stat().st_size,
            "checkpoint_sha256": run["checkpoint_sha256"],
            "checkpoint_hash_match": checkpoint_sha == run["checkpoint_sha256"],
            "peak_working_set_bytes": run.get("peak_working_set_bytes"),
            "exit_code": run.get("exit_code"),
            "metrics_rows": len(metrics),
            "metrics_sha256": run["metrics_sha256"],
            "metrics_hash_match": metrics_sha == run["metrics_sha256"],
            "config_hash_match": config_sha == run["config_sha256"],
            "development_manifest_sha256": runtime["dataset_manifest_sha256"],
            "final_eval_payload_records": len(runtime["dataset_files"].get("final_eval", [])),
        }
        rows.append(row)

    groups: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[str(row["parameters"])].append(row)

    summaries = []
    for params, group in sorted(groups.items(), key=lambda item: int(item[0])):
        first_train = [float(x["train_loss_step1"]) for x in group]
        final_train = [float(x["train_loss_step100"]) for x in group]
        final_val = [float(x["validation_loss_step100"]) for x in group]
        drops = [float(x["train_loss_drop"]) for x in group]
        trainer_times = [float(x["trainer_elapsed_seconds"]) for x in group]
        wall = [float(x["process_wall_seconds"]) for x in group if x["process_wall_seconds"] is not None]
        peaks = [int(x["peak_working_set_bytes"]) for x in group if x["peak_working_set_bytes"] is not None]
        cp_sizes = [int(x["checkpoint_bytes"]) for x in group]
        summaries.append({
            "parameters": int(params),
            "run_count": len(group),
            "initial_train_loss_step1_mean": statistics.mean(first_train),
            "initial_train_loss_step1_sample_sd": sample_sd(first_train),
            "final_train_loss_mean": statistics.mean(final_train),
            "final_train_loss_sample_sd": sample_sd(final_train),
            "final_train_loss_range": [min(final_train), max(final_train)],
            "train_loss_drop_mean": statistics.mean(drops),
            "train_loss_drop_per_parameter_mean": statistics.mean(float(x["train_loss_drop_per_parameter"]) for x in group),
            "train_loss_drop_per_trainer_second_mean": statistics.mean(float(x["train_loss_drop_per_trainer_second"]) for x in group),
            "final_validation_loss_mean": statistics.mean(final_val),
            "final_validation_loss_sample_sd": sample_sd(final_val),
            "final_validation_loss_range": [min(final_val), max(final_val)],
            "first_validation_loss_mean": statistics.mean(float(x["validation_loss_first"]) for x in group),
            "mean_trainer_elapsed_seconds": statistics.mean(trainer_times),
            "trainer_elapsed_range_seconds": [min(trainer_times), max(trainer_times)],
            "mean_process_wall_seconds": statistics.mean(wall) if wall else None,
            "process_wall_measurement_count": len(wall),
            "mean_positions_per_trainer_second": statistics.mean(float(x["positions_per_trainer_second"]) for x in group),
            "mean_positions_per_process_wall_second": statistics.mean(float(x["positions_per_process_wall_second"]) for x in group if x["positions_per_process_wall_second"] is not None) if wall else None,
            "checkpoint_bytes_mean": statistics.mean(cp_sizes),
            "checkpoint_bytes_range": [min(cp_sizes), max(cp_sizes)],
            "peak_working_set_bytes_min": min(peaks) if peaks else None,
            "peak_working_set_bytes_max": max(peaks) if peaks else None,
            "peak_measurement_count": len(peaks),
            "process_cpu_time_measurement_count": sum(x["process_cpu_seconds"] is not None for x in group),
            "process_exit_code_measurement_count": sum(x["exit_code"] is not None for x in group),
            "matched_seed_results": sorted(group, key=lambda x: int(x["seed"])),
        })

    baseline = next(x for x in summaries if x["parameters"] == 172544)
    baseline_by_seed = {int(x["seed"]): x for x in rows if x["parameters"] == 172544}
    matched = []
    for group in summaries:
        if group["parameters"] == 172544:
            continue
        diffs = []
        for candidate in group["matched_seed_results"]:
            base = baseline_by_seed[int(candidate["seed"])]
            diffs.append({
                "seed": candidate["seed"],
                "validation_loss_candidate_minus_baseline": float(candidate["validation_loss_step100"]) - float(base["validation_loss_step100"]),
                "train_loss_candidate_minus_baseline": float(candidate["train_loss_step100"]) - float(base["train_loss_step100"]),
                "trainer_time_candidate_over_baseline": float(candidate["trainer_elapsed_seconds"]) / float(base["trainer_elapsed_seconds"]),
                "parameter_ratio_candidate_over_baseline": float(candidate["parameters"]) / float(base["parameters"]),
            })
        matched.append({"parameters": group["parameters"], "by_seed": diffs})

    report = {
        "schema_version": 1,
        "campaign_id": summary["campaign_id"],
        "analysis_date": "2026-12-03",
        "runs_analyzed": len(rows),
        "all_metrics_logs_have_100_rows": all(x["metrics_rows"] == 100 for x in rows),
        "all_start_at_step_zero": all(x["starting_step"] == 0 for x in rows),
        "all_final_eval_payload_lists_empty": all(x["final_eval_payload_records"] == 0 for x in rows),
        "all_use_expected_development_manifest": all(x["development_manifest_sha256"] == EXPECTED_MANIFEST_SHA for x in rows),
        "all_recorded_hashes_match_files": all(x["checkpoint_hash_match"] and x["metrics_hash_match"] and x["config_hash_match"] for x in rows),
        "groups": summaries,
        "matched_seed_differences_vs_172544": matched,
        "limitations": [
            "Initial loss is the first recorded training minibatch at step 1, not a separate pre-training evaluation.",
            "Trainer elapsed time is the trainer's wall-clock measurement. Per-process CPU time was not recorded; loss-drop per trainer second is reported as a CPU-only single-thread proxy, not CPU seconds.",
            "Process wall time and peak working set are missing for some 172,544-parameter runs; Windows Start-Process returned only one of 12 exit codes.",
            "Loss values are from a small synthetic development slice and a short 100-update schedule. They do not establish task capability or justify a model promotion.",
            "No checkpoint tensor was loaded; only file metadata and previously verified hashes were used. No final-evaluation payload was opened."
        ],
        "records": rows,
    }
    out_json = BASE / "comparison.json"
    out_csv = BASE / "comparison.csv"
    out_md = BASE / "COMPARISON.md"
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Complete architecture-size screen comparison",
        "",
        "**Campaign:** `TERI-ARCHITECTURE-BUDGET-V1-20261203`  ",
        "**Scope:** 12 recorded fresh-init runs; no checkpoint tensors or final-evaluation payloads opened during this analysis.",
        "",
        "## By parameter size",
        "",
        "| Parameters | Initial train loss (step 1) mean ± SD | Final train loss mean ± SD | Final validation loss mean ± SD (range) | Train drop / parameter | Train drop / trainer second | Mean checkpoint bytes | Trainer seconds (mean) | Positions / trainer second | Peak working set (coverage, range MiB) | Process wall measurements |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|",
    ]
    for g in summaries:
        peak_text = "missing" if not g["peak_measurement_count"] else f"{g['peak_measurement_count']}/3, {g['peak_working_set_bytes_min']/1048576:.1f}–{g['peak_working_set_bytes_max']/1048576:.1f}"
        lines.append(
            f"| {g['parameters']:,} | {g['initial_train_loss_step1_mean']:.4f} ± {g['initial_train_loss_step1_sample_sd']:.4f} | "
            f"{g['final_train_loss_mean']:.4f} ± {g['final_train_loss_sample_sd']:.4f} | "
            f"{g['final_validation_loss_mean']:.4f} ± {g['final_validation_loss_sample_sd']:.4f} ({g['final_validation_loss_range'][0]:.4f}–{g['final_validation_loss_range'][1]:.4f}) | "
            f"{g['train_loss_drop_per_parameter_mean']:.3e} | {g['train_loss_drop_per_trainer_second_mean']:.3f} | "
            f"{g['checkpoint_bytes_mean']:,.0f} | {g['mean_trainer_elapsed_seconds']:.2f} | "
            f"{g['mean_positions_per_trainer_second']:,.0f} | {peak_text} MiB | {g['process_wall_measurement_count']}/3 |"
        )
    lines += ["", "## Matched-seed change versus 172,544 parameters", "", "Negative validation change means the candidate's final validation loss was lower than the same-seed baseline.", ""]
    for g in matched:
        vals = ", ".join(f"seed {x['seed']}: val {x['validation_loss_candidate_minus_baseline']:+.4f}, train {x['train_loss_candidate_minus_baseline']:+.4f}, trainer-time {x['trainer_time_candidate_over_baseline']:.2f}×" for x in g["by_seed"])
        lines.append(f"- **{g['parameters']:,}:** {vals}.")
    lines += [
        "",
        "## Missing fields and interpretation",
        "",
        "- The first logged training loss is step 1, not an initial pre-training evaluation. No separate initial evaluation was recorded.",
        "- `elapsed_seconds` is trainer wall-clock time. Per-process CPU seconds were not captured, so loss-drop per trainer second is a CPU-only, single-thread proxy rather than measured CPU time.",
        "- Process wall time exists for 11/12 runs. The 172,544-parameter recovery run lacks wall time; its second run lacks peak working set. Peak working set exists for 10/12 runs. Only one process exit code is available; the other 11 trainer results report completion and their files match recorded SHA-256 values.",
        "- All larger models had lower step-100 validation loss than their same-seed baseline on this development slice. The mean change is descriptive; its costs scale substantially. The 3.31M model uses about 19.2× the parameters and 10.4× the mean trainer time of the 172K model for a 12.4% lower mean validation loss. This does not establish capability or a model winner.",
        "- The screen trained on the AI-assisted synthetic v2 development slice. User intent is now clarified as TempleOS-specific and non-substitutive, but the applicable account terms and corpus provenance still require independent confirmation before extending or distributing this lineage.",
        "",
        "Per-run fields are in `comparison.csv`; all source values and integrity boundaries are in `comparison.json`.",
        "",
    ]
    out_md.write_text("\n".join(lines), encoding="utf-8")
    digests = {p.name: hashlib.sha256(p.read_bytes()).hexdigest().upper() for p in (out_json, out_csv, out_md)}
    checks = [report[k] for k in ("all_metrics_logs_have_100_rows", "all_start_at_step_zero", "all_final_eval_payload_lists_empty", "all_use_expected_development_manifest", "all_recorded_hashes_match_files")]
    print(json.dumps({"runs": len(rows), "all_integrity_checks_pass": all(checks), "outputs": digests}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
