# Original TempleOS 10,108-byte `RunFile` follow-up

**Campaign:** `TERI-ORIGINAL-TEMPLEOS-RUNFILE-PROBE-V1-20261203`  
**Status:** The historical failure did not reproduce in five fresh-overlay probes. Its original cause is still unknown.

## Finding

The exact historical 10,108-byte source that previously showed a driver/`FileRead` stack now parses and enters through `RunFile` in multiple fresh original TempleOS v5.03 sessions. The strongest discriminator is a cold session that first read the exact source, checked its complete FNV-1a 64-bit digest against the host value, and then made the first `RunFile` call. Both the parse and function-entry markers appeared, and the shell prompt returned.

This makes a deterministic 10,108-byte `RunFile` ceiling an unsupported explanation for the earlier failure. The earlier faulting operation and cause remain unidentified; a transient path, mount, or guest-state difference is possible but not established. These results do not set a general size limit or establish that every 10,108-byte HolyC program will parse.

## Controlled probes

| Fresh run | Source and condition | Guest-visible result |
|---|---|---|
| [Structure probe](../native-templeos-dev/runs/original-runfile-structure-10108-v1-20261203/) | New 10,108-byte source with top-level head and tail markers, one function, and short comments; SHA-256 `0EF319767288FC735300C63D5E6D80B9D544CC65038A07DE697586F0B77DEF85`. | Head, tail, and function-entry markers appeared; returned to the prompt. |
| [ExeFile2 control](../native-templeos-dev/runs/original-exefile2-blankline-control-10108-v1-20261203/) | Exact historical whitespace-heavy source; SHA-256 `E8A2DECFA7337A28BDD97F926BFF82EE047A371791F5A4013D12CBC234A26054`. | `ExeFile2` prelude completed; `RunFile` then showed parse and entry markers. |
| [Cold RunFile control](../native-templeos-dev/runs/original-runfile-blankline-cold-10108-v1-20261203/) | Exact historical source, fresh boot, first file operation was `RunFile`. | Parse and entry markers appeared on the first call; returned to the prompt. |
| [Model-present control](../native-templeos-dev/runs/original-runfile-model-present-10108-v1-20261203/) | Exact historical source plus an inert 690,256-byte `MODEL.TER`, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`. The source did not load it. | First-call cold `RunFile` showed parse and entry markers; returned to the prompt. |
| [Read-hash-then-RunFile](../native-templeos-dev/runs/original-fileread-then-runfile-cold-10108-v1-20261203/) | Exact historical source alone; fresh boot. Direct guest read and complete digest immediately preceded the first `RunFile` call. | Guest read 10,108 bytes with first byte `T`; guest FNV-1a64 `884A9FF84DFF902A` matched host; parse and entry markers appeared and the prompt returned. |

The last run's machine-readable observation records commands, screenshots, SHA-256 hashes, exact staged FAT32 readback, the protected input hashes, and limitations: [guest-observation.json](../native-templeos-dev/runs/original-fileread-then-runfile-cold-10108-v1-20261203/guest-observation.json). The successful result image is [runfile-result-3s.png](../native-templeos-dev/runs/original-fileread-then-runfile-cold-10108-v1-20261203/evidence/runfile-result-3s.png); read and hash outputs are [fileread-result-3s.png](../native-templeos-dev/runs/original-fileread-then-runfile-cold-10108-v1-20261203/evidence/fileread-result-3s.png) and [fnv-scan-result.png](../native-templeos-dev/runs/original-fileread-then-runfile-cold-10108-v1-20261203/evidence/fnv-scan-result.png).

A read-only Luna review of the earlier runs recommended this same-session identity check. The review was advisory; the guest-visible results and recorded hashes above are the run evidence.

## Environment and integrity

- Guest: original TempleOS v5.03, not Aiwnios.
- Emulator: bundled QEMU 11.1.3 TCG, networking disabled; binary SHA-256 `D0343EE35FC78D25C1207780ACFC15FE12D893134347DDC36082CD1AAA605F9D`.
- The exact historical source was staged as FAT 8.3 alias `TLMTEST.HC` on a disposable helper-disk QCOW2 overlay and appeared in the guest as `C:/TLMTEST.HC`. Independent raw readback matched all 10,108 source bytes before guest execution.
- In the final run, the original ISO hash remained `3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b`; the helper base-disk hash remained `7d9407db8fedf1a4518568663df2c9a49ec01f6133748543d9d1c78b12fa4695`. The isolated overlay passed `qemu-img check` with no errors. QEMU shut down cleanly, and the recorded QEMU PID was absent after finalization.
- No training, corpus access, final evaluation, model loading, or inference occurred in the final run. The model-present control only staged an inert file; its test source did not load that file.

## Limits and next gate

The direct `FileRead` sweep independently passed tested payloads through 10,112 bytes, but no maximum was tested. A separate combined read/scan/free expression at 10,112 bytes still raises an unexplained exception when operations are combined; separate read and scan commands passed. Neither result identifies the historical `RunFile` failure.

Native original-TempleOS TERI model loading, deterministic forward execution, inference, training, and checkpoint persistence remain unverified. This report is limited to file identity, direct `FileRead`, and execution of the small historical HolyC helper through `RunFile`.
