# Original TempleOS direct `FileRead` size sweep

**Campaign:** `TERI-ORIGINAL-TEMPLEOS-FILEREAD-SWEEP-V1-20261203`  
**Status:** Six requested payload sizes passed through direct guest `FileRead`, including 10,112 bytes. The maximum supported size is still unknown.

## Result

Original TempleOS v5.03 read deterministic files staged on a disposable FAT32 helper disk mounted in the guest as `C:`. For every size, guest-reported byte count and full-buffer FNV-1a 64-bit digest matched the payload manifest; the first byte was `T`.

| Bytes | Guest FNV-1a 64-bit | Payload SHA-256 | Run and screenshot |
|---:|---|---|---|
| 1,024 | `74F0EEDF26733877` | `D04F121B5C5012BAAABAF6ED9C110CDC5856D05E0BCA3F5CE4C29A0747834105` | [1024 run](../native-templeos-dev/runs/original-fileread-1024-v5-20261203/), [guest result](../native-templeos-dev/runs/original-fileread-1024-v5-20261203/evidence/fileread-mounted-result.png) |
| 4,096 | `293B2E5AC51E5E7A` | `18650613E21ED6F7C96CF53705019A63889F2F879B2A8A74F591384FB36BFCAF` | [4096 run](../native-templeos-dev/runs/original-fileread-4096-v1-20261203/), [corrected-path result](../native-templeos-dev/runs/original-fileread-4096-v1-20261203/evidence/alias-retry-result.png) |
| 8,192 | `C437B31DE1CACE8F` | `3FE42F09ABDA2DAF8BEDD2D4160D888EF25598E017DAB2FA15D5A3BB126A1405` | [8192 run](../native-templeos-dev/runs/original-fileread-8192-v1-20261203/), [guest result](../native-templeos-dev/runs/original-fileread-8192-v1-20261203/evidence/fileread-result.png) |
| 10,000 | `9BAD2D434ED362EF` | `2A7F155D93220A5E66C5AC27CC6C7716A93AAFBB0CBB312C22A00A3364A3076F` | [10000 run](../native-templeos-dev/runs/original-fileread-10000-v1-20261203/), [guest result](../native-templeos-dev/runs/original-fileread-10000-v1-20261203/evidence/fileread-result.png) |
| 10,108 | `1F6A47C701BF06FE` | `CCE6F2294CB115E4C2C3827AAD26545E39425C44FAE3B429633140953FEC73D8` | [10108 run](../native-templeos-dev/runs/original-fileread-10108-v1-20261203/), [guest result](../native-templeos-dev/runs/original-fileread-10108-v1-20261203/evidence/fileread-result.png) |
| 10,112 | `7AAD21A63EB7F513` | `DB50D9948A74B85D844E46057D46378A2E0BF1651BBC31CF0660E32454AA0677` | [isolation run](../native-templeos-dev/runs/original-fileread-10112-isolate-v1-20261203/), [read result](../native-templeos-dev/runs/original-fileread-10112-isolate-v1-20261203/evidence/fileread-isolated-result.png), [separate scan result](../native-templeos-dev/runs/original-fileread-10112-isolate-v1-20261203/evidence/fnv-scan-result.png) |

The machine-readable [result record](guest-fileread-sweep-results.json) includes screenshot, overlay, run-result, and input hashes for every successful case. Each run's `run-result.json` confirms clean QEMU shutdown, unchanged original ISO and base helper disk, and a successful `qemu-img check`. The stage manifests record exact FAT32 readback from each fresh overlay.

## 10,112-byte exception and follow-up

The first 10,112-byte run used a single expression that called `FileRead`, scanned the returned bytes, printed the digest, and freed the buffer. TempleOS displayed an exception before a read or scan marker. That failure is preserved at [the original screenshot](../native-templeos-dev/runs/original-fileread-10112-v1-20261203/evidence/fileread-result.png); its cause is not established.

A fresh-overlay follow-up separated the operations. TempleOS first reported `READ_OK SIZE=10112 FIRST=T`. A second command scanned the existing buffer and reported `SCAN_OK SIZE=10112 FNV1A64=7AAD21A63EB7F513`, matching the independent host manifest. This proves the tested direct read and scan work at 10,112 bytes; it does not explain the earlier combined-expression exception.

## Method and environment

- Canonical workspace: repository root.
- Guest: original TempleOS v5.03 ISO; QEMU 11.1.3, system binary SHA-256 `D0343EE35FC78D25C1207780ACFC15FE12D893134347DDC36082CD1AAA605F9D`.
- ISO SHA-256 before and after every finalized run: `3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b`.
- Base helper disk SHA-256 before and after every finalized run: `7d9407db8fedf1a4518568663df2c9a49ec01f6133748543d9d1c78b12fa4695`.
- Every successful size used an isolated QCOW2 overlay. The staged 8.3 alias was `PROBE.BIN`; the guest call was `FileRead("C:/PROBE.BIN", &n)`. The first probe showed that using the long host filename inside TempleOS fails, so the short alias was used for the accepted runs.
- Each payload repeats `TERI-ORIGINAL-TEMPLEOS-FILEREAD-PROBE-V1\r\n`; it is a deterministic synthetic byte pattern, not corpus data.
- The usual probe computed FNV-1a 64-bit in the guest and reported size, digest, and first byte. The 10,112-byte follow-up reported size/prefix and computed FNV in separate guest commands.
- The initial bundled-QEMU `--version` preflight stall was resolved sufficiently to complete the runner preflight and launch the isolated guests. The earlier stall is retained as diagnostic history; no explanation for that stall is claimed.
- Early 1,024-byte setup runs, an intermediate exception-producing 1,024-byte command, and the first 4,096-byte long-name attempt remain in their run folders as negative/setup evidence; only the final visually confirmed outputs are counted.

## Conclusion and limits

The old 10,108-byte `RunFile` failures are not explained by this sweep. This campaign established that direct `FileRead` succeeds for the tested payloads through 10,112 bytes in original TempleOS v5.03. No size above 10,112 was tested, so this is a lower bound, not a maximum. `RunFile`, source compilation, model loading, model inference, and native training were not attempted. No original TempleOS TERI model inference is verified.
