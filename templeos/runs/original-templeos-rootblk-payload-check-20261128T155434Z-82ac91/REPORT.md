# Bounded Joliet payload byte comparison — 2026-11-28

## Result

A single original TempleOS 5.03 TCG session used the corrected transient raw-block helper. The helper's size/prefix preflight passed (`SIZE=1463 PREFIX=U0 IsoProbe()`), and one `RunFile("C:/ISOPROBE.HC");` produced `ROOT_FNV_MATCH`, `HELLO_RECORD_OK`, and `PAYLOAD_BYTES_MATCH`. The helper read the Joliet root block at 512-byte block 96 (four sectors), required the host-expected root FNV-1a64 `B82532294E6D8BDA`, matched the exact `HELLO.HC;1` record (offset 0x44 / 68, extent 0x19 / 25, size 0x19 / 25), then read one 2048-byte block at block 100 and byte-compared its first 25 bytes with `Print("Hello, World!");` plus CRLF. It did not compile or execute the file and issued no guest disk write, format, or partition command.

This is a bounded custom `BlkRead` proof for this mounted Joliet image. It does not show that stock TempleOS supports Joliet through its ordinary file APIs. The guest helper's printed `ISO_META root=220000` remains the pinned structure-layout mismatch already documented; the probe used validated fixed raw block locations and gated its root scan against the host digest. The FNV digest is non-cryptographic; the guest additionally performed a byte-for-byte payload comparison, while the host independently verified the source and image payload SHA-256 as `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`.

## Run setup and shutdown

QEMU used TCG, `-net none`, the supplied TempleOS ISO and Joliet test ISO explicitly read-only, and a fresh QCOW2 helper overlay as the only writable device. The FAT32 raw backing image was not writable from the guest. U was visibly mapped to ISO9660 ATAPI device 3 (Base0 `0x0170`, Base1 `0x0374`, Unit 1). HMP `quit` closed QEMU; PID 16316 is absent. `qemu-img check` reported no image errors. Before/after SHA-256 values are identical for the original TempleOS ISO, Joliet ISO, FAT32 raw backing, helper source, and QCOW2 overlay; see `evidence/input-hashes-before-qemu.json` and `evidence/input-hashes-after-qemu.json`.

## Reproduction and evidence

- Exact launch command and QEMU version: `evidence/qemu-command.txt`, `evidence/qemu-version.txt`.
- Mount selection, preflight, staged helper invocation, and result screenshots: `evidence/u-mount-selection-result.png`, `evidence/preflight-staged.png`, `evidence/preflight-result.png`, `evidence/runfile-staged.png`, `evidence/runfile-result.png`.
- Guest output transcript: `evidence/guest-transcript.txt`.
- Host root-block and payload/source comparison records: `evidence/host-root-block-digest.json`, `evidence/corrected-host-record-scan.json`, `evidence/host-payload-match.json`.
- Helper source: `ISOPROBE.HC`; overlay staging/readback verification: `evidence/helper-overlay-stage-validation.json`.
- Shutdown and overlay integrity: `evidence/qemu-shutdown-status.txt`, `evidence/qcow2-check-after-qemu.txt`, `evidence/qcow2-info-after-qemu.json`.

All observations are limited to this one session and these specific images. No stock filesystem capability, broad compatibility, or payload execution claim follows.
