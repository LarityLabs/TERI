# Original TempleOS compatibility follow-up — 2026-11-28

## Outcome

This bounded run verified basic shell evaluation only. On original TempleOS v5.03 under QEMU 11.1.3, the guest evaluated `1+1;` and displayed `ans=0x00000002=2`. A short `Print("x");` command also returned to the prompt and visibly printed `x`.

The parser incompatibility from the earlier model bundle remains **unisolated**. An attempted `::;` keystroke sequence did not appear in the guest as intended; the screenshot instead shows a lone `;` and `Missing expression at "T:108"`. This is a command-entry failure, not evidence that TempleOS rejects `::` in the original bundle. The earlier captured `Undefined identifier at "::"` remains unexplained.

The file-read/include gate was **not run**. The run stopped after the short keyboard-entry recovery test, as directed. No model, checkpoint, TERI source, or generated inference bundle was loaded or executed. No token IDs or logits were generated. Aiwnios was not involved.

## Runtime and commands

- Guest: original TempleOS v5.03, booted from the preserved ISO read-only.
- Emulator: QEMU 11.1.3; TCG; `pc`; 768 MiB; one vCPU; `qemu64`; network disabled; SDL display.
- Each helper-disk attachment used its own fresh QCOW2 overlay over the existing FAT32 test disk. The parser overlay was used; the separate read overlay was left unused. The guest mounted the FAT32 disk as `C:` and showed it in the drive table, then returned to `T:/Home`.
- Sanitized QEMU invocation (file names stand for local disposable artifacts):

```text
qemu-system-x86_64 -machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d -drive file=<fresh-overlay.qcow2>,format=qcow2,if=ide,index=0,media=disk -drive file=<TempleOS_v5-03.ISO>,format=raw,if=ide,index=2,media=cdrom,readonly=on -net none -display sdl -monitor tcp:127.0.0.1:4570,server,nowait -L <QEMU-share-dir> -d guest_errors -D <guest-error-log>
```

The successful guest command was `1+1;`. QEMU HMP key sequence: `1`, `shift-equal`, `1`, `semicolon`, `ret`. The later parser attempt used `shift-semicolon`, `shift-semicolon`, `semicolon`, `ret`; the resulting guest screen did not show `::;`, so that attempt is invalid for language conclusions.

## Input integrity

The following hashes were recorded before and after the VM run and matched:

| Read-only input | SHA-256 |
|---|---|
| TempleOS v5.03 boot ISO | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` |
| FAT32 helper backing image | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |
| Existing `HELLO.HC` test file on helper image | `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796` |

Both QCOW2 overlays passed `qemu-img check` with `No errors were found on the image.` Their shutdown SHA-256 values were `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85` each. QEMU was stopped through HMP `quit`; no QEMU process remained afterward.

## Evidence and next gate

Machine-specific commands, raw PPM/PNG captures, input/hash inventories, overlay checks, QEMU arguments/version, and HMP key logs are kept separately under `original-templeos-followup/evidence-local/`. The key screenshots are `parser/parser-recovery.png` (arithmetic result) and `parser/parser-double-colon.png` (failed colon entry). The raw directory intentionally retains the malformed intermediate input captures too; only the results described above are relied on.

Next, reliable guest entry needs a single small syntax fragment that demonstrably contains `::` before parser output can be compared with the earlier error. Separately, a fresh read-overlay run must test one known tiny file through TempleOS `FileRead` and `#include`, with the entered command visibly confirmed before submission. Do not resume model loading or inference until both parser and file-read gates pass.

The user has confirmed TERI is free/open source and will never compete with any AI model. This compatibility diagnostic did not create or change any clean-room corpus and does not alter the existing original-TempleOS inference failure status. No commit or push was made.
