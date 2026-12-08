#!/usr/bin/env python3
"""Cold-load every family checkpoint and verify schema, tensors, and reference forward."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import torch

from architecture_api import reference_forward
from checkpoint_io import load_architecture_checkpoint


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    campaign = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    torch.set_num_threads(1)
    verified = []
    for row in campaign["results"]:
        path = ROOT / row["checkpoint_path"]
        raw = path.read_bytes()
        if sha256(raw) != row["checkpoint_sha256"]:
            raise SystemExit(f"raw checkpoint hash mismatch: {row['architecture_id']}")
        model, payload = load_architecture_checkpoint(path)
        if payload["dataset_hashes"] != row["dataset_hashes"] or payload["step"] != row["steps"]:
            raise SystemExit(f"checkpoint lineage mismatch: {row['architecture_id']}")
        state = model.state_dict()
        saved_state = payload["model_state"]
        if set(state) != set(saved_state) or any(not torch.equal(state[key], saved_state[key]) for key in state):
            raise SystemExit(f"restored tensor mismatch: {row['architecture_id']}")
        context = min(model.config.context_len, 8)
        tokens = torch.arange(context * 2, dtype=torch.long).remainder(model.config.vocab_size).view(2, context)
        with torch.no_grad():
            first = reference_forward(model, tokens)
            second = reference_forward(model, tokens)
        if not torch.isfinite(first).all() or not torch.equal(first, second):
            raise SystemExit(f"reference forward invalid or nondeterministic: {row['architecture_id']}")
        verified.append(
            {
                "architecture_id": row["architecture_id"],
                "checkpoint_sha256": sha256(raw),
                "tensor_count": len(state),
                "parameter_count": sum(t.numel() for t in state.values()),
                "reference_forward_shape": list(first.shape),
                "reference_forward_sha256": sha256(first.contiguous().numpy().tobytes()),
                "restored_tensors_exact": True,
                "reference_forward_repeat_exact": True,
            }
        )
    report = {
        "campaign_id": campaign["campaign_id"],
        "format": "TERIArchitectureCheckpointV1",
        "verified_checkpoint_count": len(verified),
        "final_eval_payload_opened": False,
        "results": verified,
    }
    output = HERE / "checkpoint-verification.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"verified_checkpoint_count": len(verified), "all_tensor_restore_exact": True, "all_reference_forwards_repeat_exact": True, "output": output.as_posix()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
