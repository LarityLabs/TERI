# Original TempleOS clean-room v2 load retry — correct case

**Date:** 2026-11-29  
**Result:** Failed before guest-side model loading was demonstrated.  
**Target:** Original TempleOS v5.03, clean-room v2 model artifact.

## Run setup

- QEMU 11.1.3, TCG, one `qemu64` vCPU, 768 MiB, networking disabled (`-net none`).
- Original TempleOS ISO mounted read-only; ISO SHA-256 before and after: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- A new 64 MiB QCOW2 overlay was backed by the separately preserved FAT32 helper disk. Writes were confined to the overlay.
- TempleOS was booted from the original ISO. The install and tour prompts were declined. The guest mounted the overlay as `C:` FAT32; see `run/evidence/after-mount.png`.

## Staging and command

The FAT32 stager and an independent raw FAT readback verifier confirmed both staged files byte-for-byte:

| Guest file | Bytes | SHA-256 |
| --- | ---: | --- |
| `C:/TLMTEST.HC` | 10,724 | `CEFA460E2B2BBF3A5074E136BFE79717B58C472911C6FFF536F6EBC5160FB297` |
| `C:/MODEL.TER` | 690,256 | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` |

The model digest matches the released clean-room v2 artifact. The bundle digest is recorded above. The guest-visible pre-submit screenshot shows the exact command `RunFile("C:/TLMTEST.HC");` with the path in uppercase; keyboard input used the corrected per-letter Shift sequence in `run/guest-key-sequence.txt`.

## Guest result

The command was submitted once. By the first capture, approximately three seconds later, original TempleOS displayed `Fault: 0x06 Invalid Opcode`, error code `0`, with `RIP: 0000000000000003`. The same debugger state remained at the 15- and 30-second captures. See `run/evidence/after-submit-3s.png` and `run/evidence/after-submit-30s.png`.

No `MODEL_STAGE_FILE_READ_OK`, header, payload-SHA, weight-decode, tokenizer, forward-pass, logits, or generation result is visible in the captured guest output. Therefore this run does **not** establish that TempleOS read or parsed the bundle, and it does not reach the model-loading acceptance gate. It is not an inference result.

## Integrity and shutdown

- The original ISO, preserved 64 MiB raw backing disk, staged source bundle and model all match their recorded pre-run SHA-256 values.
- The overlay passes `qemu-img check` with no errors. Its post-run hash is retained in the local evidence; no pre-VM overlay hash was recorded, so no unchanged-overlay claim is made.
- QEMU was shut down through the HMP `quit` command. No QEMU or QEMU-NBD process remained, and the run's HMP/NBD ports were closed.
- `run/evidence/submit-transcript.txt`, `run/evidence/shutdown-transcript.txt`, command files, launch arguments, stage manifest, raw readback, screenshots, and QEMU logs are retained locally.

## Interpretation and next diagnostic

This run rules out a mixed-case guest path in the submitted command and confirms correct host-side staging. A prior minimal `RunFile` fixture executed successfully, but this larger source still faults before guest readback is demonstrated. The evidence does not distinguish a parse/JIT problem, last-function dispatch, or another pre-load runtime condition; it does not prove a TempleOS compiler incompatibility. The next experiment should change one boundary at a time: run a small staged HolyC function through `RunFile`, then compile the full helper bundle with its model-loading entrypoint disabled, and only then reintroduce model loading. Do not infer neural-computation failure from this pre-load fault.
