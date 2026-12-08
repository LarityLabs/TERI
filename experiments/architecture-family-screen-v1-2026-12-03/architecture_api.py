"""Versioned experimental architecture API; TERIModel v1 remains untouched."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import torch
from torch import nn
from torch.nn import functional as F


API_VERSION = 1
TARGET_PARAMETER_BUDGET = 172_544


@dataclass(frozen=True)
class ArchitectureConfig:
    architecture_id: str
    api_version: int = API_VERSION
    vocab_size: int = 128
    width: int = 64
    context_len: int = 64
    ff_dim: int = 256
    n_heads: int = 4
    kv_heads: int = 2
    window_size: int = 16
    retrieval_k: int = 8
    recurrent_steps: int = 2
    low_rank: int = 8
    block_size: int = 16
    dictionary_size: int = 8
    expert_count: int = 4
    active_experts: int = 2

    def __post_init__(self) -> None:
        positive = (
            self.vocab_size,
            self.width,
            self.context_len,
            self.ff_dim,
            self.n_heads,
            self.kv_heads,
            self.window_size,
            self.retrieval_k,
            self.recurrent_steps,
            self.low_rank,
            self.block_size,
            self.dictionary_size,
            self.expert_count,
            self.active_experts,
        )
        if any(value <= 0 for value in positive):
            raise ValueError("architecture dimensions and family controls must be positive")
        if self.width % self.n_heads or self.n_heads % self.kv_heads:
            raise ValueError("width/head and query-head/KV-head divisibility is required")
        if self.window_size > self.context_len or self.retrieval_k > self.context_len:
            raise ValueError("window_size and retrieval_k cannot exceed context_len")
        if self.active_experts > self.expert_count:
            raise ValueError("active_experts cannot exceed expert_count")
        if self.architecture_id == "block_structured_attention_v1" and self.width % self.block_size:
            raise ValueError("block_structured_attention width must divide into whole blocks")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


FAMILIES = (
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
)


class DenseLinear(nn.Module):
    def __init__(self, width: int, out_width: int):
        super().__init__()
        self.layer = nn.Linear(width, out_width)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.layer(x)


class LowRankLinear(nn.Module):
    def __init__(self, width: int, out_width: int, rank: int):
        super().__init__()
        rank = max(1, min(rank, width, out_width))
        self.left = nn.Linear(width, rank, bias=False)
        self.right = nn.Linear(rank, out_width, bias=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.right(self.left(x))


class DiagonalLowRankLinear(nn.Module):
    def __init__(self, width: int, rank: int):
        super().__init__()
        rank = max(1, min(rank, width))
        self.diagonal = nn.Parameter(torch.ones(width))
        self.left = nn.Parameter(torch.empty(width, rank))
        self.right = nn.Parameter(torch.empty(rank, width))
        self.bias = nn.Parameter(torch.zeros(width))
        nn.init.normal_(self.left, std=0.02)
        nn.init.normal_(self.right, std=0.02)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x * self.diagonal + (x @ self.left @ self.right) + self.bias


class BlockLinear(nn.Module):
    def __init__(self, width: int, block_size: int):
        super().__init__()
        if width % block_size:
            raise ValueError("width must be divisible by block_size")
        self.block_size = block_size
        self.weight = nn.Parameter(torch.empty(width // block_size, block_size, block_size))
        self.bias = nn.Parameter(torch.zeros(width))
        nn.init.xavier_uniform_(self.weight)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        shape = (*x.shape[:-1], self.weight.shape[0], self.block_size)
        blocks = x.reshape(shape)
        return torch.einsum("...bi,bij->...bj", blocks, self.weight).reshape_as(x) + self.bias


class DictionaryLinear(nn.Module):
    def __init__(self, width: int, dictionary_size: int):
        super().__init__()
        self.basis = nn.Parameter(torch.empty(dictionary_size, width, width))
        self.coefficients = nn.Parameter(torch.empty(dictionary_size))
        self.bias = nn.Parameter(torch.zeros(width))
        nn.init.xavier_uniform_(self.basis)
        nn.init.normal_(self.coefficients, std=0.02)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        mixed_weight = torch.einsum("k,kij->ij", self.coefficients, self.basis)
        return F.linear(x, mixed_weight, self.bias)


class CausalAttention(nn.Module):
    def __init__(self, config: ArchitectureConfig, *, window: int | None = None, kv_heads: int | None = None, retrieval_k: int | None = None, block: bool = False):
        super().__init__()
        width = config.width
        heads = config.n_heads
        if width % heads:
            raise ValueError("width must be divisible by n_heads")
        self.heads = heads
        self.head_width = width // heads
        self.kv_heads = heads if kv_heads is None else kv_heads
        if heads % self.kv_heads:
            raise ValueError("n_heads must be divisible by kv_heads")
        self.window = window
        self.retrieval_k = retrieval_k
        self.block = block
        linear = (lambda: BlockLinear(width, config.block_size)) if block else (lambda: nn.Linear(width, width))
        self.q = linear()
        self.k = nn.Linear(width, self.kv_heads * self.head_width)
        self.v = nn.Linear(width, self.kv_heads * self.head_width)
        self.o = linear()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, length, width = x.shape
        q = self.q(x).view(batch, length, self.heads, self.head_width).transpose(1, 2)
        k = self.k(x).view(batch, length, self.kv_heads, self.head_width).transpose(1, 2)
        v = self.v(x).view(batch, length, self.kv_heads, self.head_width).transpose(1, 2)
        if self.kv_heads != self.heads:
            repeats = self.heads // self.kv_heads
            k = k.repeat_interleave(repeats, dim=1)
            v = v.repeat_interleave(repeats, dim=1)
        scores = (q @ k.transpose(-2, -1)) * (self.head_width ** -0.5)
        positions = torch.arange(length, device=x.device)
        causal = positions[None, :] <= positions[:, None]
        if self.window is not None:
            causal = causal & ((positions[:, None] - positions[None, :]) < self.window)
        causal = causal.view(1, 1, length, length)
        if self.retrieval_k is not None:
            candidate_scores = scores.masked_fill(~causal, float("-inf"))
            k_sel = min(self.retrieval_k, length)
            indices = candidate_scores.topk(k_sel, dim=-1).indices
            selected = torch.zeros_like(scores, dtype=torch.bool).scatter_(-1, indices, True)
            causal = causal & selected
        scores = scores.masked_fill(~causal, float("-inf"))
        weights = torch.softmax(scores, dim=-1)
        attended = weights @ v
        attended = attended.transpose(1, 2).contiguous().view(batch, length, width)
        return self.o(attended)


class LinearCausalAttention(nn.Module):
    """Positive-feature causal attention evaluated as a recurrent prefix scan."""

    def __init__(self, config: ArchitectureConfig):
        super().__init__()
        self.heads = config.n_heads
        self.head_width = config.width // config.n_heads
        self.q = nn.Linear(config.width, config.width)
        self.k = nn.Linear(config.width, config.width)
        self.v = nn.Linear(config.width, config.width)
        self.o = nn.Linear(config.width, config.width)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, length, width = x.shape
        q = F.elu(self.q(x).view(batch, length, self.heads, self.head_width).transpose(1, 2)) + 1
        k = F.elu(self.k(x).view(batch, length, self.heads, self.head_width).transpose(1, 2)) + 1
        v = self.v(x).view(batch, length, self.heads, self.head_width).transpose(1, 2)
        kv = torch.zeros(batch, self.heads, self.head_width, self.head_width, device=x.device, dtype=x.dtype)
        ks = torch.zeros(batch, self.heads, self.head_width, device=x.device, dtype=x.dtype)
        outs = []
        for t in range(length):
            kt = k[:, :, t]
            vt = v[:, :, t]
            qt = q[:, :, t]
            kv = kv + kt.unsqueeze(-1) * vt.unsqueeze(-2)
            ks = ks + kt
            numerator = (qt.unsqueeze(-2) @ kv).squeeze(-2)
            denominator = (qt * ks).sum(-1, keepdim=True).clamp_min(1e-6)
            outs.append(numerator / denominator)
        y = torch.stack(outs, dim=2).transpose(1, 2).contiguous().view(batch, length, width)
        return self.o(y)


class GRUSequence(nn.Module):
    def __init__(self, width: int, layers: int = 1):
        super().__init__()
        self.cells = nn.ModuleList(nn.GRUCell(width, width) for _ in range(layers))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, length, width = x.shape
        states = [torch.zeros(batch, width, device=x.device, dtype=x.dtype) for _ in self.cells]
        outputs = []
        for t in range(length):
            value = x[:, t]
            for i, cell in enumerate(self.cells):
                states[i] = cell(value, states[i])
                value = states[i]
            outputs.append(value)
        return torch.stack(outputs, dim=1)


class DiagonalLowRankRecurrence(nn.Module):
    def __init__(self, width: int, rank: int):
        super().__init__()
        self.transition = DiagonalLowRankLinear(width, rank)
        self.input = nn.Linear(width, width)
        self.gate = nn.Linear(width * 2, width)
        self.norm = nn.LayerNorm(width)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, length, width = x.shape
        state = torch.zeros(batch, width, device=x.device, dtype=x.dtype)
        outputs = []
        for t in range(length):
            candidate = torch.tanh(self.input(x[:, t]) + self.transition(state))
            gate = torch.sigmoid(self.gate(torch.cat((x[:, t], state), dim=-1)))
            state = gate * candidate + (1 - gate) * state
            outputs.append(state)
        return self.norm(torch.stack(outputs, dim=1))


class TransformerBlock(nn.Module):
    def __init__(self, config: ArchitectureConfig, attn: nn.Module | None = None, low_rank_correction: bool = False):
        super().__init__()
        self.n1 = nn.LayerNorm(config.width)
        self.attn = attn or CausalAttention(config)
        self.n2 = nn.LayerNorm(config.width)
        self.ff1 = nn.Linear(config.width, config.ff_dim)
        self.ff2 = nn.Linear(config.ff_dim, config.width)
        self.adapter = nn.Sequential(LowRankLinear(config.width, config.width, config.low_rank), nn.Tanh()) if low_rank_correction else nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.n1(x))
        x = x + self.ff2(F.gelu(self.ff1(self.n2(x))))
        return x + self.adapter(x)


class ChannelBlock(nn.Module):
    def __init__(self, config: ArchitectureConfig, *, structured: str, temporal: str = "conv"):
        super().__init__()
        width = config.width
        if structured == "lowrank":
            self.up = LowRankLinear(width, config.ff_dim, config.low_rank)
            self.down = LowRankLinear(config.ff_dim, width, config.low_rank)
            self.mix = LowRankLinear(width, width, config.low_rank)
        elif structured == "diagonal_lowrank":
            self.up = DiagonalLowRankLinear(width, config.low_rank)
            self.down = DiagonalLowRankLinear(width, config.low_rank)
            self.mix = DiagonalLowRankLinear(width, config.low_rank)
        elif structured == "block":
            self.up = nn.Linear(width, config.ff_dim)
            self.down = nn.Linear(config.ff_dim, width)
            self.mix = BlockLinear(width, config.block_size)
        elif structured == "dictionary":
            self.up = DictionaryLinear(width, config.dictionary_size)
            self.down = nn.Linear(width, width)
            self.mix = DictionaryLinear(width, config.dictionary_size)
        else:
            raise ValueError(structured)
        self.norm = nn.LayerNorm(width)
        self.temporal = nn.Conv1d(width, width, kernel_size=5, padding=0, groups=1)
        self.temporal_kind = temporal

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        pad = F.pad(x.transpose(1, 2), (4, 0))
        temporal = self.temporal(pad).transpose(1, 2)
        x = x + temporal
        z = self.norm(x)
        z = self.down(F.gelu(self.up(z)))
        return x + self.mix(z)


class SparseExperts(nn.Module):
    def __init__(self, config: ArchitectureConfig):
        super().__init__()
        self.router = nn.Linear(config.width, config.expert_count)
        self.experts = nn.ModuleList(nn.Sequential(nn.Linear(config.width, config.ff_dim), nn.GELU(), nn.Linear(config.ff_dim, config.width)) for _ in range(config.expert_count))
        self.active = min(config.active_experts, config.expert_count)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        gates = torch.softmax(self.router(x), dim=-1)
        vals, ids = gates.topk(self.active, dim=-1)
        vals = vals / vals.sum(dim=-1, keepdim=True).clamp_min(1e-8)
        flat_x = x.reshape(-1, x.shape[-1])
        flat_ids = ids.reshape(-1, self.active)
        flat_vals = vals.reshape(-1, self.active)
        output = torch.zeros_like(flat_x)
        # Dispatch each token only to the selected experts. This is true top-k
        # expert computation, although this small unbatched host kernel may not
        # be faster than evaluating every expert.
        for expert_id, expert in enumerate(self.experts):
            token_index, rank_index = (flat_ids == expert_id).nonzero(as_tuple=True)
            if token_index.numel() == 0:
                continue
            expert_output = expert(flat_x.index_select(0, token_index))
            weighted = expert_output * flat_vals[token_index, rank_index].unsqueeze(-1)
            output = output.index_add(0, token_index, weighted)
        return output.view_as(x)


class ArchitectureModel(nn.Module):
    def __init__(self, config: ArchitectureConfig):
        super().__init__()
        if config.api_version != API_VERSION or config.architecture_id not in FAMILIES:
            raise ValueError("unknown experimental architecture API or family")
        self.config = config
        self.embedding = nn.Embedding(config.vocab_size, config.width)
        self.position = nn.Embedding(config.context_len, config.width)
        self.norm = nn.LayerNorm(config.width)
        self.output = nn.Linear(config.width, config.vocab_size)
        self.body = self._make_body(config)

    @staticmethod
    def _make_body(c: ArchitectureConfig) -> nn.Module:
        aid = c.architecture_id
        if aid == "transformer_causal_v1":
            return TransformerBlock(c)
        if aid == "transformer_sliding_window_v1":
            return TransformerBlock(c, CausalAttention(c, window=c.window_size))
        if aid == "transformer_grouped_query_v1":
            return TransformerBlock(c, CausalAttention(c, kv_heads=c.kv_heads))
        if aid == "linear_attention_causal_v1":
            return TransformerBlock(c, LinearCausalAttention(c))
        if aid == "indexed_retrieval_attention_v1":
            return TransformerBlock(c, CausalAttention(c, retrieval_k=c.retrieval_k))
        if aid == "gated_recurrent_v1":
            return nn.Sequential(GRUSequence(c.width, layers=2), nn.LayerNorm(c.width), nn.Linear(c.width, c.width), nn.GELU())
        if aid == "recurrent_attention_hybrid_v1":
            return RecurrentAttentionHybrid(c)
        if aid == "shared_recursive_block_v1":
            return SharedBlock(c, low_rank=False)
        if aid == "shared_block_lowrank_correction_v1":
            return SharedBlock(c, low_rank=True)
        if aid == "structured_lowrank_layers_v1":
            return ChannelBlock(c, structured="lowrank")
        if aid == "diagonal_lowrank_recurrence_v1":
            return DiagonalLowRankRecurrence(c.width, c.low_rank)
        if aid == "block_structured_attention_v1":
            return TransformerBlock(c, CausalAttention(c, block=True))
        if aid == "dictionary_basis_layers_v1":
            return ChannelBlock(c, structured="dictionary")
        if aid == "sparse_modular_mlp_v1":
            return SparseModularBlock(c)
        if aid == "structured_recurrent_hybrid_v1":
            return StructuredRecurrentHybrid(c)
        raise ValueError(aid)

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        if token_ids.ndim != 2:
            raise ValueError("token_ids must have batch and sequence dimensions")
        _, length = token_ids.shape
        if length == 0:
            raise ValueError("input sequence must not be empty")
        if length > self.config.context_len:
            raise ValueError("input sequence exceeds configured context")
        if token_ids.min() < 0 or token_ids.max() >= self.config.vocab_size:
            raise ValueError("token ID is outside the configured vocabulary")
        positions = torch.arange(length, device=token_ids.device)
        x = self.embedding(token_ids) + self.position(positions)[None, :, :]
        return self.output(self.norm(self.body(x)))


class RecurrentAttentionHybrid(nn.Module):
    def __init__(self, c: ArchitectureConfig):
        super().__init__()
        self.rnn = GRUSequence(c.width)
        self.attn = CausalAttention(c, window=c.window_size)
        self.norm = nn.LayerNorm(c.width)
        self.ff = nn.Sequential(nn.Linear(c.width, c.ff_dim), nn.GELU(), nn.Linear(c.ff_dim, c.width))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        r = self.rnn(x)
        return r + self.attn(self.norm(r)) + self.ff(self.norm(r))


class SharedBlock(nn.Module):
    def __init__(self, c: ArchitectureConfig, low_rank: bool):
        super().__init__()
        self.block = TransformerBlock(c, low_rank_correction=low_rank)
        self.repeats = c.recurrent_steps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        for _ in range(self.repeats):
            x = self.block(x)
        return x


class SparseModularBlock(nn.Module):
    def __init__(self, c: ArchitectureConfig):
        super().__init__()
        self.temporal = nn.Conv1d(c.width, c.width, kernel_size=5, groups=c.width)
        self.experts = SparseExperts(c)
        self.norm = nn.LayerNorm(c.width)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        temporal = self.temporal(F.pad(x.transpose(1, 2), (4, 0))).transpose(1, 2)
        h = self.norm(x + temporal)
        return x + temporal + self.experts(h)


class StructuredRecurrentHybrid(nn.Module):
    def __init__(self, c: ArchitectureConfig):
        super().__init__()
        self.recurrence = DiagonalLowRankRecurrence(c.width, c.low_rank)
        self.local = CausalAttention(c, window=c.window_size)
        self.gate = nn.Linear(c.width * 2, c.width)
        self.norm = nn.LayerNorm(c.width)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        recurrent = self.recurrence(x)
        local = self.local(x)
        gate = torch.sigmoid(self.gate(torch.cat((recurrent, local), dim=-1)))
        return x + self.norm(gate * recurrent + (1 - gate) * local)


def parameter_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def analytic_parameter_count(c: ArchitectureConfig) -> int:
    """Exact trainable tensor count for the declared v1 family implementations."""
    d, v, ff, r = c.width, c.vocab_size, c.ff_dim, min(c.low_rank, c.width, c.ff_dim)
    base = v * d + c.context_len * d + (d * v + v) + 2 * d
    aid = c.architecture_id
    if aid in {
        "transformer_causal_v1",
        "transformer_sliding_window_v1",
        "transformer_grouped_query_v1",
        "linear_attention_causal_v1",
        "indexed_retrieval_attention_v1",
        "block_structured_attention_v1",
    }:
        body = 4 * d  # Two layer norms.
        if aid == "transformer_grouped_query_v1":
            kvd = (d // c.n_heads) * c.kv_heads
            body += 2 * (d * d + d) + 2 * (d * kvd + kvd)
        elif aid == "block_structured_attention_v1":
            body += 2 * (d * c.block_size + d) + 2 * (d * d + d)
        else:
            body += 4 * (d * d + d)
        body += d * ff + ff + ff * d + d
        return base + body
    if aid == "gated_recurrent_v1":
        # Two GRUCell layers, LayerNorm, dense channel projection.
        return base + 2 * (6 * d * d + 6 * d) + 2 * d + d * d + d
    if aid == "recurrent_attention_hybrid_v1":
        return base + (6 * d * d + 6 * d) + 4 * (d * d + d) + 2 * d + (d * ff + ff + ff * d + d)
    if aid in {"shared_recursive_block_v1", "shared_block_lowrank_correction_v1"}:
        count = analytic_parameter_count(ArchitectureConfig(**{**c.to_dict(), "architecture_id": "transformer_causal_v1"}))
        return count + (2 * d * min(c.low_rank, d) + d if aid == "shared_block_lowrank_correction_v1" else 0)
    if aid == "structured_lowrank_layers_v1":
        rr = min(c.low_rank, d, ff)
        lowrank_up = d * rr + rr * ff + ff
        lowrank_down = ff * rr + rr * d + d
        lowrank_mix = 2 * d * min(c.low_rank, d) + d
        temporal_conv = 5 * d * d + d
        return base + 2 * d + lowrank_up + lowrank_down + lowrank_mix + temporal_conv
    if aid == "diagonal_lowrank_recurrence_v1":
        diagonal_lowrank = 2 * d + 2 * d * min(c.low_rank, d)
        recurrence = diagonal_lowrank + (d * d + d) + (2 * d * d + d) + 2 * d
        return base + recurrence
    if aid == "dictionary_basis_layers_v1":
        dictionary = c.dictionary_size * d * d + c.dictionary_size + d
        dense_down = d * d + d
        return base + 2 * d + dictionary + dense_down + dictionary + (5 * d * d + d)
    if aid == "sparse_modular_mlp_v1":
        temporal = 5 * d + d
        router = d * c.expert_count + c.expert_count
        expert = c.expert_count * (d * ff + ff + ff * d + d)
        return base + temporal + router + expert + 2 * d
    if aid == "structured_recurrent_hybrid_v1":
        diagonal_lowrank = 2 * d + 2 * d * min(c.low_rank, d)
        recurrence = diagonal_lowrank + (d * d + d) + (2 * d * d + d) + 2 * d
        attention = 4 * (d * d + d)
        gate = 2 * d * d + d
        return base + recurrence + attention + gate + 2 * d
    raise ValueError(f"no analytic parameter formula for {aid}")


def reference_forward(model: ArchitectureModel, token_ids: torch.Tensor) -> torch.Tensor:
    """Reference path used by experiment harnesses and checkpoint parity probes."""
    return model(token_ids)


def closest_budget_config(architecture_id: str, target: int = TARGET_PARAMETER_BUDGET) -> ArchitectureConfig:
    """Select an explicit family-specific shape nearest the target parameter count."""
    candidates: list[tuple[int, ArchitectureConfig]] = []
    for width in range(32, 193, 8):
        if architecture_id == "block_structured_attention_v1" and width % 16:
            continue
        for ff_mult in (2, 3, 4, 6, 8):
            cfg = ArchitectureConfig(
                architecture_id=architecture_id,
                width=width,
                ff_dim=width * ff_mult,
                n_heads=4 if width % 4 == 0 else 2,
                kv_heads=2,
                block_size=16,
                low_rank=max(4, width // 8),
                dictionary_size=8,
                expert_count=4,
                active_experts=2,
            )
            count = analytic_parameter_count(cfg)
            candidates.append((count, cfg))
    if not candidates:
        raise ValueError(f"no valid shape for {architecture_id}")
    return min(candidates, key=lambda pair: abs(pair[0] - target))[1]
