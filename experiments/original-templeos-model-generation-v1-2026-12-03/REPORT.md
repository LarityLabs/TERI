# Original TempleOS greedy generation parity

**Date:** 2026-12-03  
**Status:** Bounded five-token autoregressive generation passed in original TempleOS v5.03.

## Result

TERI's native generation path produced five greedy tokens from the verified clean-room v2 model in original TempleOS. For the explicit `Hello` prompt, both the guest and an independent CPU PyTorch float64 reference produced token IDs `[119, 32, 101, 114, 101]` over five autoregressive steps. The guest printed `GENERATION_PARITY_OK prompt_count=5 generated_count=5` and `GENERATION_DONE`.

This is genuine multi-step model generation in original TempleOS, using `TLMGenerate`, `TLMSampleToken`, and `TLMForwardLast`. It advances the earlier single-forward-pass result. It is not a claim of useful language quality; the tested sequence and scope are tiny. The user-facing application path, broad prompt parity, native training, and native checkpoint persistence remain unverified.

## Model and host reference

- Model: `experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri`, 690,256 bytes; SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`.
- Source checkpoint: step 1,000, 172,544 parameters; SHA-256 `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`. `tools.teri_model.verify_model` verified model/checkpoint identity before generating the oracle.
- Host reference: `tools.teri_training.TeriLM`, CPU PyTorch float64, deterministic greedy argmax after each token. It read no datasets and did not open final-evaluation data.
- Prompt: explicit ASCII bytes for `Hello`, token IDs `[72, 101, 108, 108, 111]`.
- Generation: five tokens, temperature 0, top-k 0, top-p 1, repetition penalty 1, repeat window 0, seed 77. The comparison is against the complete five-step host autoregressive sequence, not just the first logit argmax.
- Host oracle: `host-generation-oracle.json`; generation settings and source identities: `source-manifest.json`.

## Guest execution

Final run: `experiments/native-templeos-dev/runs/original-templeos-model-generation-v3-20261203/`.

The run used QEMU 11.1.3 TCG, one `qemu64` virtual CPU, 768 MiB RAM, no network, a read-only original TempleOS v5.03 ISO, and a fresh QCOW2 overlay over the preserved FAT32 helper disk. `ExeFile2("C:/TLMTEST.HC");Print("PROBE_EXEFILE2_RETURNED");` returned to the shell. A separate direct `ProbeGenerate;` call then displayed:

- model file read: 690,256 bytes;
- payload digest checked: 690,176 bytes;
- decoded weight count: 172,544;
- prompt token IDs: `[72, 101, 108, 108, 111]`;
- generated token IDs: `[119, 32, 101, 114, 101]`;
- exact host/guest generation parity and completion markers.

The screenshot and structured transcription are `evidence/generation-result.png` and `evidence/guest-observation.json`.

## Diagnostic attempts

Three separate overlays were preserved. The first two runs exposed a probe limitation, not a model-generation mismatch:

| Run | Staged source SHA-256 | Observation |
| --- | --- | --- |
| original-templeos-model-generation-v1-20261203 | E7FEAC909459E98FA9B16930F98E3E75C91A875C8080D01DBE66A2BB38B62B1A | Compiler flagged the call, but this staged source has no decoder definition; it does not test the canonical implementation. |
| original-templeos-model-generation-v2-20261203 | 8D2510DA05784CCE3D7AD5B6F3843F21ECF460B86B79598D2FF305C6A2AA98A2 | The local-array retry also lacked the decoder definition, so its compiler message is not evidence about the canonical implementation. |
| `original-templeos-model-generation-v3-20261203` | `388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD` | Removed only the optional decode assertion; native tokenization and all five greedy generation IDs matched the host. |

The source files and compiler screenshots/readbacks for all three attempts are retained in their run evidence. The successful run does **not** qualify `TLMTokenizerDecode` or a decode round trip.

## Integrity and reproducibility

- The staged HolyC source and model were each independently read back from a raw export of the FAT32 overlay and matched their SHA-256 and byte lengths exactly. Both FAT copies matched.
- The original TempleOS ISO remained SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` before and after.
- The preserved helper base remained SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` before and after.
- QEMU exited through HMP cleanly; the recorded process is inactive. The disposable overlay passed `qemu-img check` and has SHA-256 `23EB714B84DBBE8D63CF8F85ABEB3B7011C88A1D184F4A8DF1B4E87C0F02E209`.
- `artifact-hashes.json` records the model, checkpoint, generator inputs, host oracle, raw readbacks, guest observation, screenshot, run result, ISO, base disk, and overlay hashes.

Regenerate the bounded source and host oracle from the canonical workspace with:

```powershell
.\.venv\Scripts\python.exe experiments\original-templeos-model-generation-v1-2026-12-03\generate_generation_probe.py
```

The resulting guest source is 22,229 bytes with SHA-256 `388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD`. The run command, key maps, QEMU arguments, stage manifest, raw readbacks, state, screenshot, and final result are retained under the run directory.

## Limits and next gates

This result covers one checkpoint, one five-byte prompt, five greedy tokens, and one original TempleOS v5.03/QEMU setup. It does not show that the continuation is meaningful text, test other context lengths or token patterns, measure performance, exercise a native UI, train weights, save a native checkpoint, or clear model distribution rights. The final-evaluation split was not accessed. Next, extend parity across prompt patterns and context boundaries, verify decoder loading and round-trip after resolving the Drv::BlkRead blocker documented in the decoder load report, and then exercise the native application path without overstating this kernel probe.
