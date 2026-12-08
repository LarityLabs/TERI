# ADR-0003: Do not promote candidates from the v2 family screen

- **Status:** Accepted
- **Date:** 2026-12-03
- **Decision owner:** Larity Labs / TERI project

## Context

The v2 screen trained four new graphs from random initialization on the reviewed CPython code train/validation payloads: standard LSTM recurrence, dilated causal depthwise convolution, local attention with completed-chunk summary tokens, and differentiable learned-slot key/value memory. Each ran for 20 AdamW updates and 20,480 positions at a parameter count within the predeclared ±15% target band. Full causal Transformer, window-16 Transformer, and two-layer GRU controls used the same seed, training trace, update count, and data hashes.

The shared validation split was used to compare candidates. These are one-seed, short-run code-fit observations and are not independent confirmation, task-based capability results, HolyC/DolDoc qualification, or original TempleOS evidence.

## Evidence

| Candidate | Predeclared gate | Observed comparison | Result |
|---|---|---:|---|
| LSTM | Within 0.05 NLL of two-layer GRU | `+0.0876` NLL | Missed |
| Dilated causal convolution | Improve by at least 0.05 NLL over window-16 Transformer | `-0.0132` NLL improvement | Missed |
| Local attention plus summary tokens | Improve by at least 0.05 NLL over window-16 Transformer | `-0.1329` NLL improvement | Missed |
| Differentiable key/value memory | Improve by at least 0.05 NLL over window-16 Transformer | `-0.1037` NLL improvement | Missed |

All seven checkpoints cold-loaded with exact logit parity, their source and split digests matched, and a read-only Luna audit found no artifact/result inconsistencies. See `experiments/architecture-family-screen-v2-2026-12-03/REPORT.md` and `INDEPENDENT_AUDIT.md`.

## Decision

Promote none of the four candidates. Keep architecture-1 as the established compatibility/runtime control. Preserve all v2 source, run sidecars, and local resumable checkpoints as research evidence. Keep the new checkpoint format experimental; it is not consumable by the existing native loader.

## Follow-up gates

Continue the remaining distinct graphs under matched resource budgets. Any future promotion requires at least three seeds, a predeclared gate, and task-based validation that is not reused as an untouched final evaluation. Checkpoint redistribution requires a separate artifact-specific rights review. Native TempleOS model loading and inference remain unverified by these host experiments.
