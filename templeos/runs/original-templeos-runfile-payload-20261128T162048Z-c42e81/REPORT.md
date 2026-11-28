# Original TempleOS one-file write and RunFile check — 2026-11-28

## Result

One fresh-overlay QEMU TCG run reached the original TempleOS shell with the supplied boot ISO and Joliet test ISO explicitly read-only, networking disabled, and only a new QCOW2 overlay writable. A verified helper on C read the host-validated Joliet root block at 512-byte block 96 (four sectors), required FNV-1a64 `B82532294E6D8BDA`, found `HELLO.HC;1` at record offset 68 with extent 25 and size 25, and matched the first 25 bytes of one block at block 100 with the known harmless source. These checks passed before any file write.

The helper checked that `C:/RUN162048.HC` did not exist (`TARGET_ABSENT`), wrote the 25 bytes there (`FILEWRITE_OK clus=7`), read the file back, and confirmed size 25 and byte equality. It then called `RunFile("C:/RUN162048.HC")`; the guest printed `Hello, World!`. This is a successful file write/readback/run for this one harmless source on the disposable FAT32 overlay.

The nested `RunFile` call was followed by another helper pass in the same output. That pass repeated the read gates and stopped at `STOP_TARGET_EXISTS` before a second write. This observed re-entry is consistent with TempleOS `RunFile` invoking the last defined function after reading the payload; it is explicitly retained as a limitation of this probe. The target file's `Print` emitted no newline, so its greeting touches the next helper output in the transcript. The helper was submitted once; there was no second manual attempt.

This does not establish stock TempleOS Joliet file support: the Joliet file was read through a custom raw `BlkRead` helper, not generic `FileRead`/`Dir`. It demonstrates only a bounded copy from the verified ISO payload into FAT32 followed by readback and `RunFile` of this exact 25-byte file. Model loading and inference remain untested. The helper printed `root=220000`, reflecting the already documented pinned `CISOPriDesc` structure-offset mismatch; fixed host-validated raw block locations and digest/record gates were used.

## Mapping, helper preflight, and shutdown

`Mount;` mapped C to the disposable FAT32 disk at ATA device 1, primary IDE, Unit 0; U mapped to ISO9660 ATAPI device 3, Base0 `0x0170`, Base1 `0x0374`, Unit 1. A guest `FileRead` preflight on C returned exactly `SIZE=2008 PREFIX=U0 IsoInstallRun(`. The helper source SHA-256 is `7C26DBB5EAE823A9E62701DC9BD275A045001B83C05EABC26B5ADD2AEF8EB70A`; the host overlay-staging record confirms exact helper readback and the new FAT cluster allocation occurred only in the overlay.

HMP `quit` closed QEMU PID 38164; no QEMU process for this run remains. `qemu-img check` reported no errors. SHA-256 of the TempleOS ISO, Joliet ISO, and FAT32 raw backing matched before and after. The overlay hash changed from `B2D1D96A44F87947167B9062DCABA8D650706A8552D3997819FF06D15D753A64` before QEMU to `D3545DC14461D732A3CA1FAB43706270E9B63118D3DD4CB39765877DA78173A1` after QEMU, as expected for the helper file write; its QCOW2 structure passes `qemu-img check`.

## Evidence

- Exact QEMU command/version and run-mode metadata: `evidence/qemu-command.txt`, `evidence/qemu-version.txt`, `evidence/qemu-run-mode.txt`.
- The live Mount screen visibly mapped C to FAT32 ATA device 1 and U to ISO9660 ATAPI device 3; a local mount screenshot was not saved. Command/output captures: `evidence/preflight-staged.png`, `evidence/preflight-result.png`, `evidence/preflight-result-zoom.png`, `evidence/runfile-staged.png`, `evidence/runfile-result.png`, `evidence/runfile-result-zoom.png`.
- Exact staged command text/key mapping and guest transcript: `evidence/preflight-command.txt`, `evidence/runfile-command.txt`, associated `*-keymap.txt`, and `evidence/guest-transcript.txt`.
- Helper overlay stage/readback and QCOW2 validation: `evidence/helper-overlay-stage-validation.json`, `evidence/qcow2-check-before-qemu.txt`, `evidence/qcow2-check-after-qemu.txt`.
- Before/after hashes and comparison: `evidence/input-hashes-before-qemu.json`, `evidence/input-hashes-after-qemu.json`, `evidence/hash-comparison.json`.
- HMP shutdown and PID evidence: `evidence/hmp-quit-output.txt`, `evidence/qemu-shutdown-status.txt`. Host input validation: `evidence/host-root-block-digest.json`, `evidence/corrected-host-record-scan.json`, and `evidence/host-payload-match.json`.

## Separate staging failure preserved

An earlier new-folder staging attempt at `templeos/runs/original-templeos-runfile-payload-20261128T161711Z-a13c5e/` stopped before QEMU launch. Its helper extender passed overlay writes but failed while editing the root directory entry because `struct.pack_into` received immutable `bytes`; the corrected run uses a `bytearray` copy. The failed overlay and exception are preserved, qemu-img check passed, and the raw backing SHA-256 remained `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`.
