# Full helper bundle with model-load entrypoint disabled

Date: 2026-11-29 (America/New_York)

## Setup and staged inputs

The run used original TempleOS v5.03 in QEMU 11.1.3, TCG, one `qemu64` vCPU, 768 MiB RAM, and `-net none`. The ISO was read-only. A fresh QCOW2 overlay over the preserved 64 MiB FAT32 helper image was the only writable disk.

The existing TERI clean-room v2 helper bundle was copied and changed only at `ProbeLoad`: its body now prints `PROBE_ENTRYPOINT_DISABLED_OK` instead of calling `TLMModelLoadV1`; the top-level `Print("PROBE_FILE_PARSE_DONE");` remains. The resulting 10,108-byte `TLMTEST.HC` SHA-256 is `BED291CD187C6A903118D98E17D7B1E084C276CA81EF375761D294A5763CF925`. The unchanged 690,256-byte clean-room v2 model SHA-256 is `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`.

Both files were staged as uppercase FAT 8.3 entries `TLMTEST HC ` and `MODEL   TER` in the overlay. The NBD stager confirmed mirror equality and exact in-protocol readback. After clean NBD disconnect, the overlay was converted to raw and an independent FAT parser verified both aliases, chains, sizes, and SHA-256 values. `qemu-img check` found no errors. The stage-validation record is `evidence/fat32-overlay-stage-validation.json` (SHA-256 `90B4B6D6746E2E84A5CB4A3FE3E147090CB2BC079FD5BF1B874CD9FA77866484`).

## Guest result

After visibly reaching `T:/Home>`, the exact uppercase command `RunFile("C:/TLMTEST.HC");` was typed and captured before submission. The 3-second and 15-second captures show TempleOS exception/driver stack text and a return to the prompt. Neither `PROBE_FILE_PARSE_DONE` nor `PROBE_ENTRYPOINT_DISABLED_OK` appeared. No model-load call was made by the entrypoint and no inference output was obtained.

This narrows the failure to the full bundle's file/parse/dispatch path before the no-load entrypoint markers, but does not identify a source line or prove whether all source bytes were read. It does not show a neural-computation failure. Exact input screenshots and command events remain in `evidence/`.

## Integrity and limits

The original TempleOS ISO and FAT32 helper base hashes were unchanged. QEMU stopped cleanly through HMP; the overlay passed `qemu-img check` with SHA-256 `80038D1C9E4446A603F336430EABD3EA34486975EF2294666A10DB91EC3CC90F`. No guest write to the overlay is asserted beyond the earlier host-side file staging. No training, optimizer update, or checkpoint modification occurred.

Next, test a staged file of similar size with a minimal `RunFile` body and separately exercise direct guest `FileRead` size/prefix/hash markers. Keep the full helper and model-load entrypoint disabled until that boundary is understood.
