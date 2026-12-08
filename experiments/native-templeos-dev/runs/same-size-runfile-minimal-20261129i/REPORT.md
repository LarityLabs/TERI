# Same-size minimal RunFile control

Date: 2026-11-29 (America/New_York)

## Purpose and staged inputs

This control held guest path and byte length constant while removing the full TERI helper bundle. `TLMTEST.HC` is exactly 10,108 bytes: blank lines followed by one TERI-authored `U0 ProbeFile()` that prints `RUNFILE_10KB_ENTRY_OK`, then a top-level `RUNFILE_10KB_PARSE_DONE` marker. Its SHA-256 is `E8A2DECFA7337A28BDD97F926BFF82EE047A371791F5A4013D12CBC234A26054`. The clean-room v2 model file was staged with the same bytes as the prior run (`AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`) to keep the FAT layout comparable; the test source does not call or load it.

The files were written only into a fresh QCOW2 overlay. NBD-side readback, FAT mirror equality, independent raw FAT readback, aliases, cluster chains, file sizes, SHA-256 values, and `qemu-img check` passed. The stage record SHA-256 is `408299BA7147EA669B7FD0A830DB17FC1E54C28B4D5508F2C04C4A1F0E6FACFE`.

## Guest result

After visually reaching `T:/Home>`, the exact uppercase `RunFile("C:/TLMTEST.HC");` command was captured before submission (`typed-command.png`, SHA-256 `24C62AF02DAFF4C5B6247F9712C40BA230B86B635E450FA7312D43D1DC750CF3`). The 3-second result capture (`result-3s.png`, SHA-256 `05823500A8D9B80933C89C0214DBC1D99D5F3CE8602E64F13670FAECC97EDDB9`) shows TempleOS driver/`FileRead` stack text and a return to `T:/Home>`. Neither the parse marker nor the function-entry marker appears.

The same failure boundary occurs with the full TERI bundle's model-load entrypoint disabled and with this whitespace-padded minimal file of identical length. This is evidence for a guest file-read or buffer boundary associated with this path/size, but does not isolate the exact failing operation. It is not evidence of a model inference failure: no model-load call, tokenization, logits, or generated output occurred.

## Integrity

QEMU stopped cleanly through HMP. Finalization confirmed the original ISO and helper base are unchanged (`3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` and `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`). The staged overlay passed `qemu-img check`; final overlay SHA-256 is `0ADC9A60BADAD1614D2D4ACF72EB5230E4718C63308D15C5F48B690BF6A951E6`.

Next, measure original TempleOS `FileRead` behavior directly at several controlled file sizes using guest-visible size, prefix, and digest markers. Keep model loading disabled until the guest file-read boundary is understood.
