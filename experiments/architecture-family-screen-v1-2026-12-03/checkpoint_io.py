"""Safe loader for the experimental architecture-family checkpoint schema."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import torch

from architecture_api import ArchitectureConfig, ArchitectureModel, analytic_parameter_count, parameter_count


FORMAT = "TERIArchitectureCheckpointV1"


def load_architecture_checkpoint(path: str | Path) -> tuple[ArchitectureModel, dict[str, Any]]:
    checkpoint = torch.load(Path(path), map_location="cpu", weights_only=True)
    if not isinstance(checkpoint, dict) or checkpoint.get("format") != FORMAT:
        raise ValueError("unsupported architecture checkpoint format")
    if checkpoint.get("trained_from_random_initialization") is not True or checkpoint.get("historical_checkpoint_inheritance") is not False:
        raise ValueError("checkpoint lineage flags do not match clean experimental initialization")
    config = ArchitectureConfig(**checkpoint["architecture_config"])
    if checkpoint.get("architecture_api_version") != config.api_version:
        raise ValueError("checkpoint API version mismatch")
    if checkpoint.get("architecture_id") != config.architecture_id:
        raise ValueError("checkpoint architecture ID mismatch")
    model = ArchitectureModel(config)
    model.load_state_dict(checkpoint["model_state"], strict=True)
    actual_count = parameter_count(model)
    if actual_count != checkpoint.get("parameter_count") or actual_count != analytic_parameter_count(config):
        raise ValueError("checkpoint parameter count mismatch")
    model.eval()
    return model, checkpoint
