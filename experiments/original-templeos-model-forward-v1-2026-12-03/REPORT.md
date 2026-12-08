# Original TempleOS clean-room model forward pass

**Date:** 2026-12-03  
**Status:** One original TempleOS v5.03 model load, tokenizer call, and 128-logit forward pass verified against a host reference.

## Result

The guest loaded the clean-room v2 TERIModel file, validated its embedded SHA-256 payload digest, decoded 172,544 FP32 parameters into TempleOS F64 weights, encoded the five explicit input bytes for `Hello` as `[72, 101, 108, 108, 111]`, and ran the canonical `TLMForwardLast` function. All 128 logits were finite. The guest and host both selected token 119. The maximum absolute difference over the complete logit vector was `0.000000000000017` as printed by TempleOS (about `1.7e-14`), at index 61. The guest printed `PROBE_FORWARD_PARITY_OK tolerance=0.000001` and `PROBE_FORWARD_DONE`.

This is direct neural forward-pass evidence from **original TempleOS v5.03**, not Aiwnios. It does not establish useful language capability, autoregressive generation, application interaction, native training, checkpoint persistence, or broad numerical parity across other inputs.

## Reference and source lineage

- Model: `experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri`, 690,256 bytes, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`.
- Checkpoint: `experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt`, SHA-256 `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`, step 1,000, 172,544 parameters.
- `tools.teri_model.verify_model(model, checkpoint)` reported all header, dimensions, parameter-count, and serialized-payload checks true.
- Host reference: `tools.teri_training.TeriLM`, loaded from that checkpoint, converted to float64, evaluated on CPU with PyTorch 2.7.1+cpu. It read no training, validation, or final-evaluation dataset.
- The HolyC bundle starts from the previously verified loader/tokenizer bundle (10,719 bytes; SHA-256 `AE814A006B7FC253133EC014367A3C9C692B9B2E0B9A984B7DAD441E01A92E0E`). The generator inserts the exact `TLMForwardLast` definition from `templeos/src/TLMModelV1.HC`; the verified `TLMFiniteValue` and `TLMForwardFreeBuffers` definitions match that canonical source byte-for-byte.
- The probe assigns the five ASCII input bytes explicitly. A first disposable probe using a local HolyC string-array initializer produced unexpected bytes and stopped at its token-ID guard before the model forward. That harness result is preserved in run v1 and is not counted as inference.

Recreate the host oracle and generated guest source with:

```powershell
.\.venv\Scripts\python.exe experiments\original-templeos-model-forward-v1-2026-12-03\generate_forward_probe.py
```

The script verifies source and model identities, regenerates `host-oracle.json`, `TLMTEST.HC`, `MODEL.TER`, and `source-manifest.json`, and records their SHA-256 values. The final generated HolyC source is 21,540 bytes, SHA-256 `7411B65580799CD883F73F67BC5B7C48172378C4C82B9BBA2F154EAD05D4B1E9`.

## Original TempleOS run

Final run: `experiments/native-templeos-dev/runs/original-templeos-model-forward-v3-20261203/`.

- QEMU 11.1.3, TCG, one `qemu64` CPU, 768 MiB RAM, networking disabled.
- The TempleOS v5.03 ISO was read-only. A new QCOW2 overlay on the preserved FAT32 helper image was the only writable guest disk.
- The stage manifest and a separate raw FAT32 export both verified exact bytes for `TLMTEST.HC` and `MODEL.TER`. In the guest, `Dir("C:/")` showed both files.
- `ExeFile2("C:/TLMTEST.HC");Print("PROBE_EXEFILE2_RETURNED");` displayed the return marker. The final `ProbeForward;` function was then called separately and its guest output was captured in `evidence/forward-result.png`.
- The guest displayed model read size 690,256 bytes; payload digest length 690,176 bytes; weight decode count 172,544; the five expected token IDs; 128 output logits; both argmax values 119; maximum absolute delta `0.000000000000017`; and the parity/done markers.
- The original ISO hash remained `3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b`. The preserved FAT32 backing hash remained `7d9407db8fedf1a4518568663df2c9a49ec01f6133748543d9d1c78b12fa4695`. The overlay passed `qemu-img check`, QEMU exited through HMP, and the runner recorded unchanged protected inputs.

Run v2 also completed the forward/parity calculation after explicit prompt bytes were added, but its selected-logit display arguments were misaligned. The guest's complete-vector max-delta and argmax calculation was unaffected. Run v3 corrected the display formatting and independently reproduced the parity result with accurately labeled samples. The v1, v2, and v3 overlays and evidence are all preserved.

## Hashes and evidence

`artifact-hashes.json` records SHA-256 for the final model, source, host oracle, and result screenshot. The final screenshot SHA-256 is `B910BC949DD712FDE36B8CC681936F2713819D614C3DBB8959AC4B0BE7D5B4B2`. The finalized overlay SHA-256 is `4db66830dcb53da5220f6669fde01138d5b7b887fc10feee41d78db5a629a3c6`.

The guest computes maximum absolute error in F64 and prints it to 15 fractional places; the displayed value is rounded. The comparison covers one checkpoint and one five-byte input, with the output at the final input position. It does not establish sampling or multi-step text generation, training, native checkpoint persistence, or compatibility of all runtime paths.

## Next verification gates

1. Compare full logits over multiple prompt lengths and token patterns, including context boundaries.
2. Verify the complete tokenizer-to-forward-to-sampler autoregressive generation path in original TempleOS.
3. Exercise generation through the native application without conflating a one-call kernel test with end-user behavior.
4. Continue native training and checkpoint persistence as separately gated work.

