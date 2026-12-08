# Original TempleOS `ExeFile2` control diagnostic

**Date:** 2026-11-29  
**Status:** **Inconclusive. No model-load or inference marker was observed.**

## Question and result

After the clean-room v2 bundle faulted through `RunFile`, this bounded run kept the exact same diagnostic bundle (including its single EOF marker), model, ISO, helper base, and QEMU settings. It changed the guest entry command to `ExeFile2("C:/TLMTEST.HC");ProbeLoad();` so a compiler exception could surface through the original TempleOS prompt and the probe could be called explicitly.

Host staging and an independent raw-FAT readback verified the exact source and model bytes. The command was visibly present at the prompt before Return was sent. Across screen captures at about 10, 18, 28, and 40 seconds after submission, the display did not visibly change: no compiler diagnostic, `PROBE_FILE_PARSE_DONE`, `PROBE_STAGE_START`, or later marker appeared, and no prompt return was visible. HMP reported the VM still running. Register snapshots at about 18 and 40 seconds both reported `RIP=0xcba7`, `HLT=0`.

This does **not** establish that the command was accepted, that the guest read the source, or that `ExeFile2` is hung. The unchanged display and instruction pointer leave input submission versus guest execution unresolved. The VM was stopped at the bounded observation limit. No weights were read or loaded; there was no tokenizer, forward pass, token ID, or logit result.

## Inputs and integrity

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Bundle plus EOF marker, `TLMTEST.HC` | 10,724 | `CEFA460E2B2BBF3A5074E136BFE79717B58C472911C6FFF536F6EBC5160FB297` |
| Clean-room v2 `MODEL.TER` | 690,256 | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` |
| TempleOS v5.03 ISO | 17,346,560 | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` |
| FAT32 helper raw backing | 67,108,864 | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |

The source and model were hash-checked before staging. The independent overlay validator confirmed equal FAT mirrors, exact aliases `TLMTEST HC ` and `MODEL   TER`, expected sizes and SHA-256 values, and byte-exact payload readback. `qemu-img check` passed after the run. The ISO, raw backing, bundle, and model still match their pre-stage SHA-256 values. A pre-VM overlay SHA-256 was not recorded, so no before/after overlay identity claim is made. QEMU exited after HMP `quit`; the process and ports 11000/11001 were absent afterward. The HMP client saw the expected connection reset as QEMU closed, but failed to persist its final transcript; process, port, and image checks are retained in `evidence/shutdown-status.json`.

## Reproduction record

- Runtime: original, unmodified TempleOS v5.03 ISO; QEMU 11.1.3; TCG; one vCPU; 768 MiB; `qemu64`; network disabled; ISO read-only; fresh QCOW2 overlay only.
- Exact argument vector: `run/evidence/qemu-args.json`.
- Launcher and HMP helper: `run/tools/launch_qemu.py`, `run/tools/hmp_control.py`.
- Exact visible guest command: `run/guest-command.txt`; pre-submit capture: `run/evidence/before-submit.png`.
- Screen captures: `run/evidence/after-submit-10s.png`, `after-submit-18s.png`, `after-submit-28s.png`, and `after-submit-40s.png`.
- Register/status evidence: `run/evidence/inspect-vm-transcript.txt` and `run/evidence/status-40s-transcript.txt`.
- Stage/readback: `run/evidence/fat32-overlay-stage-validation.json`, `run/evidence/overlay-readback.raw`, `run/evidence/hashes-before-stage.json`, and `run/evidence/hashes-after-vm.json`.

The next diagnostic should first use a very small `ExeFile2` fixture under the same input path, to determine whether this entry path and keyboard submission return at all before retrying the 10.7 KiB bundle. This experiment does not pass original-TempleOS model loading or inference.
