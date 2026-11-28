# Original TempleOS RunFile Joliet probe

Result: **the file check passed; the one `RunFile` invocation compiled and entered the probe, but did not find `HELLO.HC;1`. No payload bytes or FNV64 were printed.** No retry was made.

## Run configuration

- Fresh isolated folder: `D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2`.
- Guest: supplied TempleOS V5.03 ISO; QEMU 11.1.3, TCG, 768 MiB, one CPU, `-net none`.
- Original TempleOS boot ISO and Joliet test ISO attached explicitly `readonly=on`. Existing validated FAT32 raw helper image was attached only as the backing file of a fresh QCOW2 overlay. No guest partition, format, or file-write commands were issued; HELLO.HC was not compiled or executed.
- Full QEMU command: `evidence/qemu-command.txt`. The helper base path is recorded in `helper-backing-path.txt`; QCOW2 create command/log and after-shutdown metadata are in `evidence/`.

## Input checks

The helper file on host was 1,524 bytes and began `U0 IsoProbe()`. The guest was manually mounted at C as FAT32 from detected ATA device 1 (QEMU primary IDE disk), and U as ISO9660 ATAPI from detected device 3 (the added Joliet CD). Mount table and prompt transitions are captured in the screenshots under `evidence/`.

The single read-only guest check was staged and captured before submission. Its output was:

```text
SIZE=1524 PREFIX=U0 IsoProbe()
```

This matched the host helper length and first 13 bytes, so the one RunFile call proceeded.

## Single RunFile result

The exact submitted command was `RunFile("C:/ISOPROBE.HC");`. The captured probe output was:

```text
ISO_PROBE_START root=0 spc=0
ISO_PROBE_FILE_NOT_FOUND
```

The full-screen capture is `evidence/runfile-result.png`; enlarged output is `evidence/runfile-result-zoom.png`; the recorded transcript is `evidence/runfile-output-transcript.txt`. The marker proves the file was compiled and `LastFun` entered the function. The probe reported `root=0` and `spc=0`, then did not find a matching Joliet root directory record. It printed no file payload bytes or FNV64, so there is no guest/host payload comparison and no evidence that stock TempleOS mounted or read the Joliet file through its filesystem layer. The control flow did not print `ISO_PROBE_ROOT_READ_FAIL`; a raw block request was attempted using the displayed zero root metadata, but this did not reach the intended ISO root or payload verification.

Host-side Joliet parse evidence is copied to `evidence/host-joliet-parse.json` and `.txt`; it records the expected host entry/payload for comparison, not a guest success.

## Shutdown and integrity

QEMU was quit through its HMP monitor. `evidence/shutdown-status.txt` records the QEMU PID absent after shutdown. `evidence/hmp-info-block.txt` records the attached paths and read-only CD flags. Full input hashes before and after are recorded in `evidence/input-hashes-before.json` and `input-hashes-after.json` (text copies also provided). The original ISO, Joliet ISO copy, helper source, and shared raw FAT32 backing all match their pre-run size/SHA-256 values. QCOW2 overlay details after shutdown are in `evidence/qcow2-info-after.json`.

## Evidence index

- `evidence/filecheck-command.txt`, `filecheck-keymap.txt`, staged and result screenshots (including enlarged captures).
- `evidence/runfile-command.txt`, `runfile-keymap.txt`, staged and result screenshots, transcript.
- `evidence/qemu-command.txt`, version, guest log, HMP block list/quit output, PID and shutdown status.
- Input hashes and `screenshot-hashes.json`.

This result distinguishes a readable helper file on C and successful `RunFile` invocation from a guest Joliet payload read. Only the first two are evidenced here.
