"""Versioned architecture-family API v2 for TERI research experiments.

The v1 experimental API and TERIModel v1 remain unchanged.  This module adds
four independently parameterized sequence-model families and a v2 resumable
checkpoint contract.  It is research code, not a public/native loader.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import torch
from torch import nn
from torch.nn import functional as F


API_VERSION = 2
TARGET_PARAMETER_BUDGET = 172_544
PARAMETER_TOLERANCE = 0.15
VOCAB_SIZE = 128
CONTEXT_LEN = 64


V1_DIR = Path(__file__).resolve().parents[1] / "architecture-family-screen-v1-2026-12-03"
if str(V1_DIR) not in sys.path:
    sys.path.insert(0, str(V1_DIR))
from architecture_api import ArchitectureConfig as V1ArchitectureConfig  # noqa: E402
from architecture_api import ArchitectureModel as V1ArchitectureModel  # noqa: E402
from architecture_api import closest_budget_config as v1_closest_budget_config  # noqa: E402
from architecture_api import analytic_parameter_count as v1_analytic_parameter_count  # noqa: E402


FAMILY_CONFIGS: dict[str, dict[str, Any]] = {
    "transformer_causal_control_v1": {
        "api_version": 1,
        "architecture_id": "transformer_causal_v1",
        "vocab_size": VOCAB_SIZE,
        "width": 128,
        "context_len": CONTEXT_LEN,
        "ff_dim": 256,
        "n_heads": 4,
        "kv_heads": 2,
        "window_size": 16,
    },
    "transformer_sliding_window_control_v1": {
        "api_version": 1,
        "architecture_id": "transformer_sliding_window_v1",
        "vocab_size": VOCAB_SIZE,
        "width": 128,
        "context_len": CONTEXT_LEN,
        "ff_dim": 256,
        "n_heads": 4,
        "kv_heads": 2,
        "window_size": 16,
    },
    "lstm_recurrence_v2": {
        "api_version": API_VERSION,
        "architecture_id": "lstm_recurrence_v2",
        "vocab_size": VOCAB_SIZE,
        "width": 128,
        "context_len": CONTEXT_LEN,
        "layers": 1,
    },
    "dilated_causal_depthwise_conv_v2": {
        "api_version": API_VERSION,
        "architecture_id": "dilated_causal_depthwise_conv_v2",
        "vocab_size": VOCAB_SIZE,
        "width": 64,
        "context_len": CONTEXT_LEN,
        "ff_dim": 200,
        "kernel_size": 5,
        "dilations": [1, 2, 4, 8, 16],
    },
    "local_attention_summary_tokens_v2": {
        "api_version": API_VERSION,
        "architecture_id": "local_attention_summary_tokens_v2",
        "vocab_size": VOCAB_SIZE,
        "width": 64,
        "context_len": CONTEXT_LEN,
        "ff_dim": 270,
        "layers": 2,
        "heads": 4,
        "local_window": 16,
        "summary_chunk_size": 16,
    },
    "persistent_key_value_memory_v2": {
        "api_version": API_VERSION,
        "architecture_id": "persistent_key_value_memory_v2",
        "vocab_size": VOCAB_SIZE,
        "width": 64,
        "context_len": CONTEXT_LEN,
        "ff_dim": 160,
        "layers": 3,
        "memory_slots": 8,
    },
}

FAMILY_CONFIGS["gru_recurrent_control_v1"] = v1_closest_budget_config(
    "gated_recurrent_v1", TARGET_PARAMETER_BUDGET
).to_dict()


HYPOTHESES = {
    "lstm_recurrence_v2": "At matched parameters, tokens, and updates, the LSTM reaches validation NLL within 0.05 of the two-layer GRU reference; its separate cell state may retain useful sequence information.",
    "dilated_causal_depthwise_conv_v2": "A strictly causal depthwise-separable convolution stack with a 125-position theoretical receptive field improves validation NLL by at least 0.05 over the window-16 Transformer control at the same training budget.",
    "local_attention_summary_tokens_v2": "Attention to completed, causally pooled summary tokens improves validation NLL by at least 0.05 over local attention alone, without using tokens from the current or future chunk.",
    "persistent_key_value_memory_v2": "Differentiable content-based read/write memory improves validation NLL by at least 0.05 over local attention at the same training budget, with memory reset independently for each sampled sequence.",
}


class CommonLanguageModel(nn.Module):
    def __init__(self, config: dict[str, Any]):
        super().__init__()
        self.config = dict(config)
        width = int(config["width"])
        self.vocab_size = int(config["vocab_size"])
        self.context_len = int(config["context_len"])
        self.embedding = nn.Embedding(self.vocab_size, width)
        self.position = nn.Embedding(self.context_len, width)
        self.final_norm = nn.LayerNorm(width)
        self.output = nn.Linear(width, self.vocab_size)

    def embed(self, token_ids: torch.Tensor) -> torch.Tensor:
        if token_ids.ndim != 2:
            raise ValueError("token IDs must have shape [batch, sequence]")
        _, length = token_ids.shape
        if length == 0 or length > self.context_len:
            raise ValueError("sequence length is outside configured context")
        if token_ids.min() < 0 or token_ids.max() >= self.vocab_size:
            raise ValueError("token ID is outside configured vocabulary")
        positions = torch.arange(length, device=token_ids.device)
        return self.embedding(token_ids) + self.position(positions)[None, :, :]

    def logits(self, hidden: torch.Tensor) -> torch.Tensor:
        return self.output(self.final_norm(hidden))


class LSTMModelV2(CommonLanguageModel):
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        width = int(config["width"])
        self.recurrent = nn.LSTM(width, width, num_layers=int(config["layers"]), batch_first=True)

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        hidden, _ = self.recurrent(self.embed(token_ids))
        return self.logits(hidden)


class DilatedConvBlock(nn.Module):
    def __init__(self, width: int, ff_dim: int, kernel_size: int, dilation: int):
        super().__init__()
        self.norm_temporal = nn.LayerNorm(width)
        self.temporal = nn.Conv1d(width, width, kernel_size=kernel_size, dilation=dilation, groups=width)
        self.pointwise = nn.Linear(width, width)
        self.norm_channel = nn.LayerNorm(width)
        self.feed_forward = nn.Sequential(nn.Linear(width, ff_dim), nn.GELU(), nn.Linear(ff_dim, width))
        self.left_padding = (kernel_size - 1) * dilation

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        z = self.norm_temporal(x)
        z = F.pad(z.transpose(1, 2), (self.left_padding, 0))
        z = self.temporal(z).transpose(1, 2)
        x = x + F.gelu(self.pointwise(z))
        return x + self.feed_forward(self.norm_channel(x))


class DilatedConvModelV2(CommonLanguageModel):
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.blocks = nn.ModuleList(
            DilatedConvBlock(
                int(config["width"]),
                int(config["ff_dim"]),
                int(config["kernel_size"]),
                int(dilation),
            )
            for dilation in config["dilations"]
        )

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        hidden = self.embed(token_ids)
        for block in self.blocks:
            hidden = block(hidden)
        return self.logits(hidden)


def _heads(x: torch.Tensor, heads: int) -> torch.Tensor:
    batch, length, width = x.shape
    if width % heads:
        raise ValueError("width must divide evenly across attention heads")
    return x.view(batch, length, heads, width // heads).transpose(1, 2)


def _merge_heads(x: torch.Tensor) -> torch.Tensor:
    batch, heads, length, head_width = x.shape
    return x.transpose(1, 2).contiguous().view(batch, length, heads * head_width)


class SummaryTokenBlock(nn.Module):
    def __init__(self, width: int, ff_dim: int, heads: int, window: int, chunk_size: int):
        super().__init__()
        self.heads = heads
        self.width = width
        self.window = window
        self.chunk_size = chunk_size
        self.norm_local = nn.LayerNorm(width)
        self.local_q = nn.Linear(width, width)
        self.local_k = nn.Linear(width, width)
        self.local_v = nn.Linear(width, width)
        self.local_o = nn.Linear(width, width)
        self.summary_q = nn.Linear(width, width)
        self.summary_k = nn.Linear(width, width)
        self.summary_v = nn.Linear(width, width)
        self.summary_o = nn.Linear(width, width)
        self.norm_channel = nn.LayerNorm(width)
        self.feed_forward = nn.Sequential(nn.Linear(width, ff_dim), nn.GELU(), nn.Linear(ff_dim, width))

    def _local_attention(self, x: torch.Tensor) -> torch.Tensor:
        q = _heads(self.local_q(x), self.heads)
        k = _heads(self.local_k(x), self.heads)
        v = _heads(self.local_v(x), self.heads)
        length = x.shape[1]
        positions = torch.arange(length, device=x.device)
        allowed = (positions[None, :] <= positions[:, None]) & (
            positions[None, :] >= (positions[:, None] - self.window + 1)
        )
        scores = torch.matmul(q, k.transpose(-2, -1)) * ((self.width // self.heads) ** -0.5)
        weights = torch.softmax(scores.masked_fill(~allowed[None, None, :, :], -1.0e9), dim=-1)
        return self.local_o(_merge_heads(torch.matmul(weights, v)))

    def _summary_attention(self, x: torch.Tensor) -> torch.Tensor:
        batch, length, _ = x.shape
        summaries = []
        for start in range(0, length, self.chunk_size):
            end = min(start + self.chunk_size, length)
            summaries.append(x[:, start:end].mean(dim=1))
        summary_tokens = torch.stack(summaries, dim=1)
        q = _heads(self.summary_q(x), self.heads)
        k = _heads(self.summary_k(summary_tokens), self.heads)
        v = _heads(self.summary_v(summary_tokens), self.heads)
        chunk_ids = torch.arange(summary_tokens.shape[1], device=x.device)
        position_chunk_ids = torch.arange(length, device=x.device) // self.chunk_size
        allowed = chunk_ids[None, :] < position_chunk_ids[:, None]
        scores = torch.matmul(q, k.transpose(-2, -1)) * ((self.width // self.heads) ** -0.5)
        weights = torch.softmax(scores.masked_fill(~allowed[None, None, :, :], -1.0e9), dim=-1)
        weights = weights * allowed[None, None, :, :].to(weights.dtype)
        weights = weights / weights.sum(dim=-1, keepdim=True).clamp_min(1.0e-9)
        return self.summary_o(_merge_heads(torch.matmul(weights, v)))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        normalized = self.norm_local(x)
        x = x + self._local_attention(normalized) + self._summary_attention(normalized)
        return x + self.feed_forward(self.norm_channel(x))


class LocalSummaryModelV2(CommonLanguageModel):
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.blocks = nn.ModuleList(
            SummaryTokenBlock(
                int(config["width"]),
                int(config["ff_dim"]),
                int(config["heads"]),
                int(config["local_window"]),
                int(config["summary_chunk_size"]),
            )
            for _ in range(int(config["layers"]))
        )

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        hidden = self.embed(token_ids)
        for block in self.blocks:
            hidden = block(hidden)
        return self.logits(hidden)


class PersistentMemoryBlock(nn.Module):
    """Per-sequence differentiable content-addressed memory with learned slots."""

    def __init__(self, width: int, ff_dim: int, memory_slots: int):
        super().__init__()
        self.width = width
        self.memory_slots = memory_slots
        self.norm_memory = nn.LayerNorm(width)
        self.query = nn.Linear(width, width)
        self.write_key = nn.Linear(width, width)
        self.write_value = nn.Linear(width, width)
        self.read_projection = nn.Linear(width, width)
        self.slot_keys = nn.Parameter(torch.empty(memory_slots, width))
        self.initial_slots = nn.Parameter(torch.empty(memory_slots, width))
        nn.init.normal_(self.slot_keys, mean=0.0, std=0.02)
        nn.init.normal_(self.initial_slots, mean=0.0, std=0.02)
        self.read_gate = nn.Linear(width * 2, width)
        self.write_gate = nn.Linear(width, 1)
        self.norm_channel = nn.LayerNorm(width)
        self.feed_forward = nn.Sequential(nn.Linear(width, ff_dim), nn.GELU(), nn.Linear(ff_dim, width))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, length, width = x.shape
        normalized = self.norm_memory(x)
        keys = self.slot_keys.unsqueeze(0).expand(batch, -1, -1)
        memory = self.initial_slots.unsqueeze(0).expand(batch, -1, -1)
        outputs = []
        scale = width ** -0.5
        for position in range(length):
            current = normalized[:, position, :]
            query = self.query(current)
            read_scores = torch.bmm(query.unsqueeze(1), keys.transpose(1, 2)).squeeze(1) * scale
            read_weights = torch.softmax(read_scores, dim=-1)
            read = torch.bmm(read_weights.unsqueeze(1), memory).squeeze(1)
            read_gate = torch.sigmoid(self.read_gate(torch.cat((current, read), dim=-1)))
            outputs.append(current + read_gate * self.read_projection(read))

            write_query = self.write_key(current)
            write_scores = torch.bmm(write_query.unsqueeze(1), keys.transpose(1, 2)).squeeze(1) * scale
            write_weights = torch.softmax(write_scores, dim=-1).unsqueeze(-1)
            write_rate = torch.sigmoid(self.write_gate(current)).unsqueeze(1)
            candidate = torch.tanh(self.write_value(current)).unsqueeze(1)
            memory = memory + write_weights * write_rate * (candidate - memory)

        hidden = torch.stack(outputs, dim=1)
        return hidden + self.feed_forward(self.norm_channel(hidden))


class PersistentMemoryModelV2(CommonLanguageModel):
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.blocks = nn.ModuleList(
            PersistentMemoryBlock(
                int(config["width"]), int(config["ff_dim"]), int(config["memory_slots"])
            )
            for _ in range(int(config["layers"]))
        )

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        hidden = self.embed(token_ids)
        for block in self.blocks:
            hidden = block(hidden)
        return self.logits(hidden)


def build_model(experiment_id: str, config: dict[str, Any] | None = None) -> nn.Module:
    cfg = dict(FAMILY_CONFIGS[experiment_id] if config is None else config)
    if experiment_id in {
        "transformer_causal_control_v1",
        "transformer_sliding_window_control_v1",
        "gru_recurrent_control_v1",
    }:
        model_config = V1ArchitectureConfig(**cfg)
        return V1ArchitectureModel(model_config)
    if cfg.get("api_version") != API_VERSION or cfg.get("architecture_id") != experiment_id:
        raise ValueError("architecture API v2 configuration ID/version mismatch")
    constructors = {
        "lstm_recurrence_v2": LSTMModelV2,
        "dilated_causal_depthwise_conv_v2": DilatedConvModelV2,
        "local_attention_summary_tokens_v2": LocalSummaryModelV2,
        "persistent_key_value_memory_v2": PersistentMemoryModelV2,
    }
    try:
        return constructors[experiment_id](cfg)
    except KeyError as exc:
        raise ValueError(f"unknown v2 architecture {experiment_id}") from exc


def analytic_parameter_count(experiment_id: str, config: dict[str, Any] | None = None) -> int:
    cfg = dict(FAMILY_CONFIGS[experiment_id] if config is None else config)
    if experiment_id in {
        "transformer_causal_control_v1",
        "transformer_sliding_window_control_v1",
        "gru_recurrent_control_v1",
    }:
        return v1_analytic_parameter_count(V1ArchitectureConfig(**cfg))
    width = int(cfg["width"])
    vocab = int(cfg["vocab_size"])
    base = 322 * width + vocab
    if experiment_id == "lstm_recurrence_v2":
        return base + (8 * width * width + 8 * width) * int(cfg["layers"])
    if experiment_id == "dilated_causal_depthwise_conv_v2":
        per_block = (
            width * int(cfg["kernel_size"])
            + width
            + width * width
            + width
            + 2 * width * int(cfg["ff_dim"])
            + int(cfg["ff_dim"])
            + width
            + 4 * width
        )
        return base + per_block * len(cfg["dilations"])
    if experiment_id == "local_attention_summary_tokens_v2":
        linear = width * width + width
        per_block = 8 * linear + 2 * width * int(cfg["ff_dim"]) + int(cfg["ff_dim"]) + width + 4 * width
        return base + per_block * int(cfg["layers"])
    if experiment_id == "persistent_key_value_memory_v2":
        slots = int(cfg["memory_slots"])
        linear = width * width + width
        per_block = (
            4 * linear
            + 2 * slots * width
            + width
            + 1
            + 2 * width * width
            + width
            + 2 * width * int(cfg["ff_dim"])
            + int(cfg["ff_dim"])
            + width
            + 4 * width
        )
        return base + per_block * int(cfg["layers"])
    raise ValueError(f"no analytical parameter formula for {experiment_id}")


def parameter_count(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters())
