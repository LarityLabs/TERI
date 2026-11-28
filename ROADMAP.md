# Roadmap

## M0 — Freeze and reproduce TERRY v0.0.3

Preserve source archives, verify extracted hashes, recreate the build environment, run actual HolyC inference under Aiwnios, compare logits and tokens against an independent Python reference, and record timing. These Aiwnios subgates now pass with diagnostics recorded. Original TempleOS compatibility is a separate gate and remains pending.

## M1 — TERI v0.0.4

The TERIModel v1 format, checksum-validating HolyC reader, dynamic-dimension forward path, byte tokenizer, bounded sampling controls, and Aiwnios/Python parity and malformed-input smokes are implemented locally. The CPU-first trainer has completed a clean-room v2 random-init run, verified a resume from step 1,000 to 1,001, exported a checksum-verified FP32 model, and loaded that model through the TempleLM chat path in Aiwnios. Its training corpus is small synthetic data; the comparison is a template-fit result, not a capability qualification. A bounded Aiwnios fixture microbenchmark measures load, forward, and sampling separately; production-scale and original TempleOS profiling remain open. Manually exercising the chat input/settings loop and original TempleOS validation also remain open. Complete these gates before calling v0.0.4 complete.

## M2 — Corpus and tokenizer research

The historical corpus and its repeatedly monitored held-out split are documented. A five-file TempleOS v5.03 kernel pilot is locally extracted and hash-verified, but training and redistribution are not cleared. The clean-room synthetic v2 corpus has family-disjoint train/validation/final-evaluation splits and a documented rights record. Continue source-level licensing review and expand the clean-room corpus only with sources and examples whose provenance is recorded; compare byte, subword, and HolyC-aware tokenization.

## M3 — Scalable model and native runtime

Compare conventional transformer baselines with alternatives at controlled data and compute budgets. Establish original TempleOS execution before making native compatibility claims.

## M4 — Reproducible training and distribution

Provide CPU-first training, checkpoint recovery, evaluation, conversion, quantization, and local customization. The clean-room v2 model, tokenizer specification, training configuration, data manifest, checksums, and resumable checkpoint are published as a versioned experimental release. GPU training requires a documented, approved budget.
