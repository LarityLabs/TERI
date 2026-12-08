# Original TempleOS generation edge and context-boundary checks

**Date:** 2026-12-03  
**Status:** Three bounded prompt-parity cases and one over-context rejection passed in original TempleOS v5.03.

## Result

A follow-up to the five-token greedy-generation pass exercised byte-token boundaries and the model's 64-token context limit in original TempleOS. For each valid case, the two guest-generated greedy token IDs exactly matched the independent host autoregressive reference:

| Case | Prompt token IDs | Guest and host generated IDs | Result |
| --- | --- | --- | --- |
| NUL byte/token | `[0]` | `[115, 32]` | Exact match |
| DEL byte/token | `[127]` | `[109, 101]` | Exact match |
| Full model context | `[0, 1, ..., 63]` | `[32, 114]` | Exact match through rolling context |

A 65-token prompt was rejected with `TLMGenerationError=2` and `generated_count=0`. The guest printed `GENERATION_CASES_PARITY_OK` and `GENERATION_CASES_DONE`.

This is bounded kernel-level evidence for token IDs 0 and 127, a prompt exactly at the 64-token model context, the context roll after the first generated token, and rejection of a 65-token prompt. It does not imply broad fuzz coverage or model quality.

## Reference and source

- Model: `experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri`, 690,256 bytes, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`.
- Checkpoint: `checkpoint-1000.pt`, step 1,000, 172,544 parameters, SHA-256 `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`.
- The host oracle is `tools.teri_training.TeriLM`, CPU PyTorch float64, deterministic greedy argmax. No datasets or final-evaluation material were read.
- The generated HolyC file extends the previously verified generation bundle (base SHA-256 `388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD`) with `ProbeGenerationCases`. The canonical `templeos/src/TLMGeneration.HC` source is incorporated unchanged.
- The run source is 24,749 bytes, SHA-256 `703FC526D2C5FFB1BBA742532EED93A02E53D8649362E62A1D61E9A1C6A6B2E8`.

## Guest execution

Final run: `experiments/native-templeos-dev/runs/original-templeos-generation-cases-v1-20261203/`.

QEMU 11.1.3 TCG used one `qemu64` virtual CPU, 768 MiB RAM, disabled networking, the read-only original TempleOS v5.03 ISO, and a fresh QCOW2 overlay on the preserved FAT32 helper image. `ExeFile2` returned, and a separate `ProbeGenerationCases;` invocation loaded the model once and ran the cases. The guest visibly confirmed the file size, payload digest, 172,544 decoded parameters, all token IDs, boundary rejection, and completion markers. The screenshot and structured observation are `evidence/generation-cases-result.png` and `evidence/guest-observation.json`.

## Integrity

- The staged HolyC source and model matched independent raw FAT32 readbacks byte for byte; FAT mirrors were equal.
- The original TempleOS ISO remained SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` before and after.
- The preserved helper base remained SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` before and after.
- QEMU exited cleanly through HMP and the recorded process is inactive. The disposable overlay passed `qemu-img check`; its SHA-256 is `70403DAF2A58CDBC18B28AFBA2270E41053FCA0472ACB405A61BCA345FE625D8`.
- Source, model, host oracle, guest screenshot, run result, overlay, ISO, and base hashes are collected in `artifact-hashes.json`.

## Limits

This experiment covers one checkpoint, three valid prompts, and two greedy tokens per valid prompt. It does not establish language quality, broader numerical parity, performance, user-facing application behavior, native training, checkpoint persistence, or distribution rights. `TLMTokenizerDecode` remains unverified because its optional call produced a TempleOS compiler diagnostic in the prior probe campaign and was omitted here.
