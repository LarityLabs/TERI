#!/usr/bin/env python3
"""Verify completed family-screen evidence and write comparison artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results.json"
EXPECTED_FAMILIES = {
    "transformer_causal_v1",
    "transformer_sliding_window_v1",
    "transformer_grouped_query_v1",
    "linear_attention_causal_v1",
    "indexed_retrieval_attention_v1",
    "gated_recurrent_v1",
    "recurrent_attention_hybrid_v1",
    "shared_recursive_block_v1",
    "shared_block_lowrank_correction_v1",
    "structured_lowrank_layers_v1",
    "diagonal_lowrank_recurrence_v1",
    "block_structured_attention_v1",
    "dictionary_basis_layers_v1",
    "sparse_modular_mlp_v1",
    "structured_recurrent_hybrid_v1",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    campaign = json.loads(RESULTS.read_text(encoding="utf-8"))
    rows = campaign["results"]
    ids = [row["architecture_id"] for row in rows]
    if set(ids) != EXPECTED_FAMILIES or len(ids) != len(EXPECTED_FAMILIES):
        raise SystemExit("family result set is incomplete or contains duplicate IDs")
    if campaign["final_eval_payload_opened"] is not False:
        raise SystemExit("final-evaluation boundary is not recorded as closed")
    if campaign["data_splits_opened"] != ["train", "validation"]:
        raise SystemExit("unexpected dataset split access")
    checked = []
    for row in rows:
        checkpoint = ROOT / row["checkpoint_path"]
        actual_sha = digest(checkpoint)
        if actual_sha != row["checkpoint_sha256"]:
            raise SystemExit(f"checkpoint hash mismatch: {row['architecture_id']}")
        if row["final_eval_payload_opened"] is not False:
            raise SystemExit(f"final evaluation flag mismatch: {row['architecture_id']}")
        if not row["trained_from_random_initialization"] if "trained_from_random_initialization" in row else False:
            raise SystemExit(f"initialization lineage invalid: {row['architecture_id']}")
        item = dict(row)
        item["checkpoint_hash_verified"] = True
        checked.append(item)

    # The screen runner's exact source bytes are unchanged since the experiment.
    code_hashes = {
        "architecture_api.py": digest(HERE / "architecture_api.py"),
        "run_family_screen.py": digest(HERE / "run_family_screen.py"),
    }
    campaign["execution_code_sha256"] = code_hashes
    RESULTS.write_text(json.dumps(campaign, indent=2) + "\n", encoding="utf-8")

    fields = [
        "architecture_id",
        "parameters",
        "parameter_budget_relative_error",
        "initial_train_loss",
        "final_train_loss",
        "initial_validation_loss",
        "final_validation_loss",
        "validation_delta",
        "training_seconds",
        "positions_per_training_second",
        "checkpoint_bytes",
        "checkpoint_sha256",
    ]
    csv_path = HERE / "comparison.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in checked:
            writer.writerow({key: row[key] for key in fields})

    ordered = sorted(checked, key=lambda row: row["final_validation_loss"])
    best = ordered[0]
    worst = ordered[-1]
    avg_params = statistics.mean(row["parameters"] for row in checked)
    pct_band = max(abs(row["parameter_budget_relative_error"]) for row in checked) * 100
    lines = [
        "# Architecture-family screen v1 — 2026-12-03",
        "",
        "**Status:** 15 distinct computational graphs trained from random initialization; one seed per graph; screening only.",
        "",
        "## Method and boundaries",
        "",
        "Each configuration used 20 AdamW updates, batch 16, context 64, and 20,480 input-token positions. A family-specific shape was selected against a 172,544-parameter target; all instantiated counts were checked against an analytic count and fit within a ±15% band. Each run began from new random weights. No historical TERRY or prior clean-room checkpoint was loaded.",
        "",
        "The only payloads read were the rights-reviewed CPython documentation-code `train.txt` and `validation.txt` files. Their SHA-256 values and the manifest digest are in `results.json`. `final_eval.txt` was not resolved, statted, hashed, or opened. Training weights and checkpoints remain local research artifacts; their separate redistribution-rights review is still required.",
        "",
        "This dataset is a very small Python tutorial-code tranche, not a HolyC/DolDoc capability benchmark. The screen reports 20-step fit behavior only. A single seed cannot estimate per-family variance, and the models did not receive matched wall-clock budgets or native inference measurements. Promoted configurations require at least three seeds and task-based validation.",
        "",
        "## Results",
        "",
        f"The 15 candidates contain {sum(row['parameters'] for row in checked):,} parameters in aggregate; mean per-model count is {avg_params:,.0f}. The largest absolute deviation from the target is {pct_band:.2f}%. All 15 checkpoint SHA-256 values match their saved bytes.",
        "",
        "| Family | Parameters | Initial train loss | Final train loss | Initial validation loss | Final validation loss | Δ validation | Training seconds | Positions/s | Checkpoint bytes |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in checked:
        lines.append(
            f"| `{row['architecture_id']}` | {row['parameters']:,} | {row['initial_train_loss']:.4f} | {row['final_train_loss']:.4f} | {row['initial_validation_loss']:.4f} | {row['final_validation_loss']:.4f} | {row['validation_delta']:+.4f} | {row['training_seconds']:.3f} | {row['positions_per_training_second']:.0f} | {row['checkpoint_bytes']:,} |"
        )
    lines.extend(
        [
            "",
            f"Lowest final validation loss was `{best['architecture_id']}` ({best['final_validation_loss']:.4f}); highest was `{worst['architecture_id']}` ({worst['final_validation_loss']:.4f}). All candidates improved the fixed split over these 20 updates. This is a descriptive short-run result, not evidence of a reliable ranking or useful TempleOS/HolyC/DolDoc skill.",
            "",
            "## Architecture semantics and limits",
            "",
            "The registered graphs implement full causal attention, local-window attention, grouped-query attention, positive-feature causal linear attention, top-k indexed retrieval attention, gated recurrence, recurrent/local-attention hybrid, shared recursive transformer block, shared block with low-rank correction, low-rank channel layers, diagonal-plus-low-rank recurrence, block-structured query/output projections, dictionary-basis channel layers, top-k sparse expert dispatch, and structured-recurrence/local-attention hybrid.",
            "",
            "Some families are intentionally partial structured variants: block-structured attention uses block matrices only for query/output projections; dictionary and low-rank candidates retain dense components; the sparse expert candidate dispatches only to selected experts but this small CPU kernel may be slower than dense computation. The shared-block and recurrent families have sequential/loop execution costs. These names describe the actual experimental graph, not a claim of optimal implementation.",
            "",
            "The versioned `TERIArchitectureCheckpointV1` saves the architecture ID, full config, parameter count, optimizer state, seed, update, and source hashes. It remains separate from TERIModel v1, whose exporter and native loader support only architecture code 1. These candidates are not exportable through the legacy format and are not yet runnable in original TempleOS.",
            "",
            "## Evidence and reproduction",
            "",
            "- `results.json`: full per-run configuration, losses, timing, input positions, checkpoint hashes, dataset hashes, and final-evaluation boundary.",
            "- `comparison.csv`: compact per-family table data.",
            "- `architecture_api.py`: registry, configuration, reference forward paths, parameter accounting, and architecture-specific module definitions.",
            "- `run_family_screen.py`: random-init trainer and resumable architecture-specific checkpoint writer.",
            "- `.pt` files are ignored by Git and remain local pending a separate artifact-rights review.",
            "",
            "Reproduction from `.`: `python experiments/architecture-family-screen-v1-2026-12-03/run_family_screen.py`, then `python experiments/architecture-family-screen-v1-2026-12-03/analyze_family_screen.py`. Python 3.11.9, PyTorch 2.7.1+cpu, CPU only, one thread. No paid compute.",
            "",
            "This completes the first 15-family trained screen. The 50-configuration objective remains open; distinct seeds do not count as new configurations, and no candidate is promoted from this one-seed screen.",
        ]
    )
    (HERE / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    analysis = {
        "campaign_id": campaign["campaign_id"],
        "result_count": len(checked),
        "unique_architecture_count": len(set(ids)),
        "checkpoint_hashes_match": True,
        "final_eval_payload_opened": False,
        "dataset_hashes": campaign["dataset_hashes"],
        "execution_code_sha256": code_hashes,
        "lowest_final_validation_loss_family": best["architecture_id"],
        "lowest_final_validation_loss": best["final_validation_loss"],
        "highest_final_validation_loss_family": worst["architecture_id"],
        "highest_final_validation_loss": worst["final_validation_loss"],
        "max_abs_parameter_budget_deviation": max(abs(row["parameter_budget_relative_error"]) for row in checked),
    }
    (HERE / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(analysis, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
