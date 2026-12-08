# Original TempleOS generation-to-decoded-bytes fixture — 2026-12-03

## Result

**Pass for one five-token greedy continuation in original TempleOS v5.03.** The native model generated token IDs `[119, 32, 101, 114, 101]` after the five-byte prompt `Hello`; the canonical tokenizer decoder returned the exact corresponding bytes `[119, 32, 101, 114, 101]` (`w ere`). All five token IDs matched the independent CPU PyTorch float64 reference. The guest printed `GENERATION_DECODE_PARITY_OK bytes=5` and `GENDECODE_DONE`.

This establishes a bounded native model-generation-to-byte-decoding path. The short output `w ere` is not meaningful-language evidence and makes no model-quality claim. One model, one prompt, one greedy setting, and five generated tokens were exercised.

## Procedure and evidence

- Runtime: original TempleOS v5.03 in QEMU 11.1.3 TCG, `qemu64`, one virtual CPU, 768 MiB, networking disabled.
- The original TempleOS ISO was read-only. Guest writes went only to a fresh QCOW2 overlay on the preserved FAT32 helper image.
- Mounted the helper disk as `C:` using `Mount;` and the primary IDE disk selection. No formatting or base-image writes were performed.
- Stage readbacks for `TLMTEST.HC`, `DECODE2.HC`, and `MODEL.TER` were exact.
- The generated module `DECODE2.HC` combines the previously verified canonical decoder source with `ProbeGenerateDecode`; the reproducible generator and input manifest are [here](generate_probe.py) and [here](source-manifest.json).
- The expected generated IDs are bound to the independent [CPU PyTorch host-generation oracle](../original-templeos-model-generation-v1-2026-12-03/host-generation-oracle.json), SHA-256 `039C6B9C1DA6DAF9BB7FA964561B1346BBB47BAFD9F5247E88CCE5DFB21B60C1`. The probe generator validates this ID sequence before recreating its source manifest.
- Guest commands, entered separately:

  ```text
  ExeFile2("C:/TLMTEST.HC");
  ExeFile2("C:/DECODE2.HC");
  ProbeGenerateDecode;
  ```

- The guest loaded the 690,256-byte model, validated its embedded SHA-256 payload, decoded 172,544 weights, encoded the explicit `Hello` bytes, generated five greedy tokens, and decoded those IDs to bytes.
- Guest output: [final screenshot](../native-templeos-dev/runs/original-templeos-generation-decode-v1-20261203/evidence/generation-decode-result.png). The full disposable run evidence is retained in that [native run directory](../native-templeos-dev/runs/original-templeos-generation-decode-v1-20261203/).

## Integrity

The source manifest records the exact inputs: base source 22,229 bytes, SHA-256 `388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD`; canonical decoder source 1,699 bytes, SHA-256 `3056E4A5F8D21EAC27573B6454769ECE7537759519804A5230F59C76063B1272`; generated module 3,540 bytes, SHA-256 `F9505A4952864F2985DAB2E0035893F52403E61ECE6373EB29CDB14F80BC690A`; and model 690,256 bytes, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`.

The [guest-run artifact hash ledger](guest-run-artifact-hashes.json) records source files, screenshots, protected inputs, and the disposable overlay.

The original ISO remained SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`; the helper base remained `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`. QEMU shut down cleanly. The disposable overlay SHA-256 was `a83194f964f4bd86d6f26a42dd39f4990c22add46236005d4de91c3e10101fe9`; `qemu-img check` reported no errors.

No training, validation, or final-evaluation data was accessed. No historical TERRY checkpoint was loaded. The experiment does not establish broader tokenizer coverage, UI integration, native training, persistence, useful language generation, or performance.
