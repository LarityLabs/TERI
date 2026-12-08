# Original TempleOS tokenizer decode round-trip — 2026-12-03

## Result

**Pass for one five-byte ASCII fixture in original TempleOS v5.03.** After mounting the disposable FAT32 helper disk as `C:`, the guest loaded the verified TERI source and model, called the canonical `TLMTokenizerDecode` implementation, and reproduced the input bytes `[65, 66, 67, 68, 69]` exactly. The guest printed `DECODE_CALL_RESULT result=1 count=5 error=0`, `DECODE_ROUNDTRIP_OK bytes=5`, and `DECODE_DONE`.

This is a bounded native decoder fixture. It does not establish general tokenizer correctness, Unicode behavior, broad boundary/error handling, useful model output, application integration, native training, or checkpoint persistence.

## Setup correction

The earlier decoder diagnostic runs did not execute TempleOS `Mount;` and therefore never mapped the helper volume to `C:`. Their `Drv::BlkRead` errors occurred before the decoder ran and are setup failures, not evidence of a source-size limit or decoder defect. A corrected direct-read run mounted the helper disk and read all 22,229 bytes of `TLMTEST.HC`; the guest FNV64 `67B0C7F43A24BB6D` matched the host calculation. The earlier run reports remain intact as records of those runs; this report supersedes their current interpretation.

## Procedure and evidence

- Runtime: original TempleOS v5.03 in QEMU 11.1.3 TCG, `qemu64`, one virtual CPU, 768 MiB, networking disabled.
- The original TempleOS ISO was read-only. The helper FAT32 base image was preserved; guest writes went only to a fresh QCOW2 overlay.
- Mounted the helper disk as `C:` using `Mount;`, chose the primary IDE hard disk, and exited the Mount menu. No formatting or base-image writes were performed.
- Host stage readbacks for `TLMTEST.HC`, `DECODE.HC`, and `MODEL.TER` were exact.
- Guest commands, each entered separately:

  ```text
  ExeFile2("C:/TLMTEST.HC");
  ExeFile2("C:/DECODE.HC");
  ProbeDecodeCall;
  ```

- The loaded model payload passed its SHA-256 check and decoded 172,544 weights before the byte round-trip.
- Direct-read evidence: [small file read](../native-templeos-dev/runs/original-templeos-source-fileread-v2-20261203/evidence/small-fileread-result.png), [22,229-byte source read and FNV64](../native-templeos-dev/runs/original-templeos-source-fileread-v2-20261203/evidence/probe-read-result.png).
- Decoder guest output: [final screenshot](../native-templeos-dev/runs/original-templeos-tokenizer-decode-v4-20261203/evidence/decode-run-result.png). Exact staged source and run state are retained in that run directory.

## Integrity and limits

The staged source hashes were `TLMTEST.HC` 22,229 bytes, `388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD`; `DECODE.HC` 1,699 bytes, `3056E4A5F8D21EAC27573B6454769ECE7537759519804A5230F59C76063B1272`; and `MODEL.TER` 690,256 bytes, `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`.

The [artifact hash ledger](artifact-hashes.json) records the source files, screenshots, run metadata, ISO, helper base, and overlay references.

The original ISO remained SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`; the helper base remained `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`. QEMU shut down cleanly. The disposable overlay SHA-256 was `ee2f836dbfddccc8b6895014b2164fb3e4a41de7207b8e18aa50f5b71635ee1e`, and `qemu-img check` reported no errors.

No training, validation, or final-evaluation data was accessed. No historical TERRY checkpoint was loaded. This was a decode fixture only; it is not an endorsement or evaluation of generated content.
