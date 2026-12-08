# ADR-0005: Verify bounded autoregressive generation in original TempleOS

- **Status:** Accepted
- **Date:** 2026-12-03
- **Decision owner:** Larity Labs / TERI project

## Context

ADR-0004 established one native forward pass in original TempleOS v5.03 but left multi-step generation unverified. TERI's generation kernel implements bounded autoregressive sampling over the canonical forward function. A separate guest check was needed to establish that the loop, sampler, token buffer, and successive forward calls execute together in the original OS.

## Decision

Record the five-token original-TempleOS run as a bounded generation pass only when the complete guest token sequence matches an independent host autoregressive rollout. Use the same verified clean-room v2 checkpoint as the preceding forward test, explicit byte-tokenizer prompt IDs, greedy sampling, a fresh QCOW2 overlay, read-only ISO, and disabled guest networking.

The successful guest call used `TLMGenerate`, `TLMSampleToken`, and `TLMForwardLast`. Five generated IDs exactly matched host CPU PyTorch float64 output. The project may therefore claim one verified five-step greedy generation sequence in original TempleOS v5.03.

## Consequences and limits

This is a real kernel-level autoregressive generation result. It does not establish meaningful language output, broad input/context parity, user-facing application behavior, native training, checkpoint persistence, performance, or model distribution rights. Follow-up fixtures have since verified one five-byte tokenizer decode round-trip and one five-token generation-to-decoded-bytes path in original TempleOS v5.03. The earlier decoder probes omitted `Mount;`, so the helper FAT32 drive was not mapped to `C:` and their `Drv::BlkRead` errors occurred before decoder entry. These results correct the setup interpretation, not the outcomes of the individual earlier runs. See the [decoder follow-up](../../experiments/original-templeos-tokenizer-decode-v4-2026-12-03/REPORT.md) and [generation-to-bytes report](../../experiments/original-templeos-generation-decode-v1-2026-12-03/REPORT.md). The generated five-byte output (`w ere`) is not meaningful-language evidence.

The run did not access training, validation, or final-evaluation datasets and did not load the historical TERRY checkpoint. It made no production source changes. See `experiments/original-templeos-model-generation-v1-2026-12-03/REPORT.md` and the finalized guest run at `experiments/native-templeos-dev/runs/original-templeos-model-generation-v3-20261203/`.

## Follow-up evidence — 2026-12-03

A subsequent original-TempleOS run matched host greedy generation for token 0, token 127, and a prompt exactly at the 64-token context boundary while generating across the rolling window. A 65-token prompt was rejected with generation error 2 and zero output. These fixtures strengthen the bounded generation finding but do not constitute broad robustness coverage. See `experiments/original-templeos-generation-cases-v1-2026-12-03/REPORT.md`.

## Follow-up gates

- Extend tokenizer decode and generation/decode parity beyond the single ASCII fixtures, including explicit boundary and invalid-input cases.
- Extend host/native parity beyond the token-edge and context-boundary fixtures already checked.
- Verify the generation path through the native TempleOS application.
- Test native training and checkpoint persistence independently.
