# Roadmap

## M0 — Freeze and reproduce TERRY v0.0.3

Preserve source archives, verify extracted hashes, recreate the build environment, run actual HolyC inference under Aiwnios, compare logits and tokens against an independent Python reference, and record timing. These Aiwnios subgates now pass with diagnostics recorded. Original TempleOS compatibility is a separate gate and remains pending.

## M1 — TERI v0.0.4

The TERIModel v1 format, checksum-validating HolyC reader, dynamic-dimension forward path, byte tokenizer, bounded sampling controls, and Aiwnios/Python parity and malformed-input smokes are implemented locally. A CPU-first, manifest-checked trainer with schedules, atomic checkpoints, resume binding, and FP32 export also passes a synthetic mechanics smoke. The format/runtime primitive and training-mechanics subgates pass under Aiwnios/local Python respectively. A bounded Aiwnios fixture microbenchmark now measures load, forward, and sampling separately; production-scale and original TempleOS profiling remain open. A prompt/chat source prototype composes the existing runtime and passes an isolated synthetic Aiwnios smoke; manually exercising its input/settings loop and original TempleOS validation remain open. Governed real-data training remains gated on rights review. Complete these gates before calling v0.0.4 complete.

## M2 — Corpus and tokenizer research

The historical corpus and its repeatedly monitored held-out split are documented. A five-file TempleOS v5.03 kernel pilot is locally extracted and hash-verified, but training and redistribution are not cleared. Continue the rights and lineage audit, build independent training/validation/untouched evaluation splits, and compare byte, subword, and HolyC-aware tokenization.

## M3 — Scalable model and native runtime

Compare conventional transformer baselines with alternatives at controlled data and compute budgets. Establish original TempleOS execution before making native compatibility claims.

## M4 — Reproducible training and distribution

Provide CPU-first training, checkpoint recovery, evaluation, conversion, quantization, and local customization. GPU training requires a documented, approved budget.
