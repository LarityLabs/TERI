#!/usr/bin/env python3
"""Check v2 parameter accounting, finite forward/backward, and causal prefixes."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import torch
from torch.nn import functional as F

from architecture_api_v2 import (
    FAMILY_CONFIGS,
    TARGET_PARAMETER_BUDGET,
    PARAMETER_TOLERANCE,
    analytic_parameter_count,
    build_model,
    parameter_count,
)


HERE = Path(__file__).resolve().parent


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    torch.set_num_threads(1)
    torch.manual_seed(20261204)
    results = []
    for experiment_id, config in FAMILY_CONFIGS.items():
        model = build_model(experiment_id, config)
        actual = parameter_count(model)
        analytic = analytic_parameter_count(experiment_id, config)
        if actual != analytic:
            raise RuntimeError(f"{experiment_id}: analytic count {analytic} != instantiated count {actual}")
        relative_error = (actual / TARGET_PARAMETER_BUDGET) - 1.0
        if abs(relative_error) > PARAMETER_TOLERANCE:
            raise RuntimeError(f"{experiment_id}: parameter count outside declared band: {actual}")

        tokens = torch.randint(0, 128, (2, 32), dtype=torch.long)
        logits = model(tokens)
        if tuple(logits.shape) != (2, 32, 128) or not torch.isfinite(logits).all():
            raise RuntimeError(f"{experiment_id}: invalid or non-finite forward output")

        changed = tokens.clone()
        changed[:, 20:] = (changed[:, 20:] + 1) % 128
        model.eval()
        with torch.no_grad():
            original_prefix = model(tokens)[:, :20]
            changed_prefix = model(changed)[:, :20]
        prefix_delta = float((original_prefix - changed_prefix).abs().max())
        if prefix_delta > 1e-6:
            raise RuntimeError(f"{experiment_id}: future token affected causal prefix by {prefix_delta}")

        model.train()
        model.zero_grad(set_to_none=True)
        loss = F.cross_entropy(logits[:, :-1].reshape(-1, 128), tokens[:, 1:].reshape(-1))
        loss.backward()
        missing = [name for name, parameter in model.named_parameters() if parameter.grad is None]
        non_finite = [name for name, parameter in model.named_parameters() if parameter.grad is not None and not torch.isfinite(parameter.grad).all()]
        if missing or non_finite:
            raise RuntimeError(f"{experiment_id}: missing gradients={missing[:8]} nonfinite gradients={non_finite[:8]}")

        results.append({
            "experiment_id": experiment_id,
            "parameters": actual,
            "analytic_parameter_count_matches": True,
            "within_15_percent_parameter_band": True,
            "forward_shape": [2, 32, 128],
            "forward_finite": True,
            "causal_prefix_max_absolute_delta_after_future_perturbation": prefix_delta,
            "all_trainable_parameters_have_finite_gradients": True,
        })

    report = {
        "status": "passed",
        "api_version": 2,
        "tested_experiment_ids": list(FAMILY_CONFIGS),
        "checks": results,
        "synthetic_integer_inputs_only": True,
        "training_corpus_opened": False,
        "final_eval_payload_opened": False,
        "api_source_sha256": sha256((HERE / "architecture_api_v2.py").read_bytes()),
        "script_sha256": sha256(Path(__file__).read_bytes()),
    }
    out = HERE / "api-verification.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
