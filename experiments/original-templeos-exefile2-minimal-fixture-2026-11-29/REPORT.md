# Original TempleOS `ExeFile2` minimal file-execution check

**Date:** 2026-11-29  
**Status:** **The uppercase FAT path successfully executed a 32-byte HolyC file under original TempleOS.**

## Result

This test isolated the `ExeFile2` include path from the larger TERI bundle. A fresh overlay contained `TLMTEST.HC` with only `Print("MINIMAL_FILE_EXEC_OK");` and the unchanged clean-room v2 `MODEL.TER`. Host-side FAT readback verified both files against their expected sizes and SHA-256 values.

The first guest requests used the mixed-case path `C:/Tlmtest.HC`; original TempleOS returned `File not found`. The path was then typed with **every** letter matching the uppercase 8.3 FAT alias, as `C:/TLMTEST.HC`. Running `ExeFile2("C:/TLMTEST.HC");` printed `MINIMAL_FILE_EXEC_OK` and returned to the prompt. This confirms a narrowly scoped guest-side file include and execution for this source. It also confirms that the earlier HMP sequences that shifted only the first filename letter did not produce the uppercase alias they were meant to type.

The test does not prove the guest read or loaded `MODEL.TER`, run the TERI bundle, or perform inference. It does not establish a guest-side digest of the source bytes. The staged bytes were independently verified on the host before boot.

## Inputs and runtime

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Minimal `TLMTEST.HC` | 32 | `6C9B8ACB08A5327D121455C835DD4B507ADD8AB81A8752B5D4AC30D9FAA7BED0` |
| Clean-room v2 `MODEL.TER` (staged but not opened by this test) | 690,256 | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` |
| TempleOS v5.03 ISO | 17,346,560 | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` |
| FAT32 helper raw backing | 67,108,864 | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |

Runtime was the unmodified TempleOS v5.03 ISO under QEMU 11.1.3, TCG, one vCPU, 768 MiB, `qemu64`, and `-net none`; the ISO was read-only and only a fresh QCOW2 overlay was writable. The guest mounted the staged FAT32 disk as `C:`. Exact arguments, commands, key sequences, captures, transcripts, staging validation, and hashes are under `run/evidence/`.

QEMU was sent HMP `quit`; its process and the staging helper were absent afterward, ports 11001/11002 were closed, and `qemu-img check` passed. A post-run overlay SHA-256 is recorded, but a pre-VM overlay hash was not captured, so no overlay before/after identity claim is made. No guest write or format command was issued.

## Next use

Repeat the clean-room v2 load test with the same staged bundle and model, but encode every uppercase letter in `TLMTEST.HC` using its own shifted HMP key. Keep the guest command and model source unchanged. This result qualifies only the minimal `ExeFile2` file path; model loading and original TempleOS inference remain unverified.
