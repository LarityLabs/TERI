# Original TempleOS function boundary smoke — harness failure

**Date:** 2026-11-29  
**Result:** No guest function test occurred. The run exposed two defects in the reusable host harness.

## Prepared input

The run used the original TempleOS v5.03 ISO (SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`) and QEMU 11.1.3. Only a fresh QCOW2 overlay was writable; the FAT32 raw backing disk and ISO were recorded and hash-checked by `Invoke-TeriTempleOSDevRun.ps1`.

The staged source was a 68-byte function-only fixture:

```holyc
U0 TLMRunFileFunctionSmoke()
{
  Print("TERI_FUNCTION_BODY_OK");
}
```

Its SHA-256 was `2B5FE70395392BB56A39DE16BA5C38A03B24F9AF4A05BD7065DCF946E1B2A02E`. The staged model was the released clean-room v2 artifact, 690,256 bytes, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`; it was not intended to be read by this fixture. Host-side raw FAT verification confirmed exact readback for both files and equal FAT mirrors. The per-run staging manifest is `evidence/fat32-overlay-stage-validation.json`.

## Harness defects observed

`Invoke-TeriTempleOSDevRun.ps1 -Action Start` launched QEMU PID 16696 on HMP port 27510, then raised an exception while assigning `started_utc` because the saved `PSCustomObject` had no such property. The run state remained `prepared` with no PID, even though QEMU was active.

Code inspection also showed that `Wait-ForMonitor` tests readiness by opening and closing the TCP HMP socket. QEMU's monitor did not accept a later connection on the same port after that probe: a verified subsequent connect received `Connection refused`. The current `SendKeys`, `Screenshot`, and `Stop` actions each open a new HMP connection, so this monitor lifecycle is incompatible with the current runner. No guest keys or commands were sent in this run.

The process had no targetable desktop window, `CloseMainWindow()` returned false, and the monitor was unavailable. After confirming the exact QEMU executable and unique overlay path, the QEMU process was terminated. This was not a clean guest shutdown. The isolated overlay was preserved and passes `qemu-img check` with no errors; the protected ISO and raw backing hashes still match their recorded values. No QEMU or QEMU-NBD process remains.

## Interpretation and next step

This run provides no evidence about TempleOS function compilation or execution. It identifies the harness as the blocker for the planned minimal function test. Repair the harness to retain one HMP connection for the full run (or use a persistent loopback proxy), create all mutable state properties before launch, and verify that shutdown is clean before repeating the guest test on a new overlay. Keep this run and overlay as failed infrastructure evidence.
