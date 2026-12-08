# ADR-0004: Qualify the original TempleOS model forward pass

- **Status:** Accepted
- **Date:** 2026-12-03
- **Decision owner:** Larity Labs / TERI project

## Context

Earlier original-TempleOS work separately established guest file reads and successful small HolyC helper execution. The 10,074-byte source-only loader boundary attempt failed before any model was staged, so it did not establish model loading or inference. A later full loader/tokenizer bundle and the existing clean-room v2 model were available for a direct guest test.

## Decision

Qualify native model behavior as separate observable gates. The 2026-12-03 run passed these gates for one checkpoint and one input:

1. Exact FAT32 overlay staging and raw readback for source and model.
2. Original TempleOS `ExeFile2` return marker for the generated HolyC bundle.
3. Guest `FileRead`, model-header validation, embedded payload SHA-256 validation, and FP32-to-F64 weight decoding.
4. Tokenizer result for explicit `Hello` bytes: `[72, 101, 108, 108, 111]`.
5. One canonical `TLMForwardLast` call with 128 finite logits, exact argmax match, and maximum absolute difference about `1.7e-14` from the CPU float64 reference.

The direct named call `ProbeForward;` is the observed entrypoint in the final run. A separate `LastFun(0,0);` attempt in an earlier diagnostic raised a guest error; this result does not qualify `LastFun` dispatch and must remain separately reported. No production architecture or model source was changed by this experiment.

## Consequences and limits

TERI may state that a real single-position neural forward pass has executed in original TempleOS v5.03. TERI must not infer general capability, quality, generation, training, or application compatibility from this one prompt. The one-time parity result does not replace testing across prompt lengths, edge tokens, context boundaries, or the end-to-end sampler.

The 50-configuration architecture study, candidate-promotion rules, clean-room training lineage, and checkpoint-rights review remain unchanged. The TERRY historical checkpoint was not loaded. Final-evaluation data was not opened. See `experiments/original-templeos-model-forward-v1-2026-12-03/REPORT.md` for hashes, guest markers, and run evidence.

## Follow-up gates

- Test full-vector numerical parity across multiple contexts and prompt lengths.
- Verify native tokenizer-to-forward-to-sampler autoregressive generation.
- Exercise generation through the native application.
- Test native training and checkpoint persistence independently.

