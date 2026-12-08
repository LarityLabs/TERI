# Original TempleOS TERRY inference attempt — 2026-11-28

## Outcome

**No original TempleOS model inference was verified.** Two bounded runs booted the preserved TempleOS 5.03 ISO under QEMU 11.1.3, with TCG, 768 MiB RAM, one vCPU, and networking disabled. Both used fresh QCOW2 overlays backed by the same preserved 64 MiB FAT32 raw image. The ISO and raw backing remained read-only during VM execution.

Run 1 mounted the helper volume as `C:` and accepted `RunFile("C:/TLMTEST.HC");`, but the stock TempleOS compiler rejected the bundle's C-style prefix cast `(U64)len` and explicitly requested postfix typecasting. No model load or generation occurred.

The retry changed only a generated copy of the bundle, converting five C-style `U32`/`U64` casts to TempleOS postfix cast syntax. The guest mounted `C:` and accepted the same `RunFile` command. The next captured screen showed TempleOS V5.030 with `Boot time: 12.577s`, rather than the shell or any inference markers. This is evidence of a guest restart/reset during or after the command, but the cause is unknown: QEMU's guest error log and stderr are empty. No model header, generated reply, token IDs, or logits were captured.

The outcome is separate from all Aiwnios runs. Aiwnios was not used as execution evidence in this report.

## Historical input and provenance

- Checkpoint used: preserved local copy of `experiments/m1-format-smoke/TERRY-v003-fp32.teri`, staged as `inputs/MODEL.TER` in each run.
- Checkpoint size: 690,256 bytes. SHA-256: `66380B5E8EBF28134A3D18D602EB029F5E9FFFBA47872C6E8F8EE6FE8AFF4CE6`.
- TERRY archive `TERRY-v003.zip` SHA-256 observed after the attempts: `C90DF4A66380398BB4A48D177054446151BEBD7BC9060463103AD6C327AEA6C5`. The archive and checkpoint source were not edited.
- TempleOS boot ISO: `templeos/iso/TempleOS_v5-03.ISO`, 17,346,560 bytes, SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- FAT32 raw backing: `templeos/runs/original-templeos-blkread-joliet-probe-20261128T074146-e70db2/helper-fat32.raw`, SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`.
- Host staging independently read back the bundle and model into each fresh overlay. Validation records are in `evidence/fat32-overlay-stage-validation.json` and `retry-postfix-casts/evidence/stage-validation.json`.

The guest bundle is a generated concatenation of existing TempleLM model, tokenizer, generation, SHA-256, app, and smoke-harness code. The smoke wrapper requests six output bytes for prompt `Hello`, greedy top-k 1 with seed 77, prints checkpoint metadata and a reply hex string, and checks context rejection. That harness prints reply bytes, not internal token IDs or logits. Even a successful run would not by itself verify logits.

## Commands and runtime

QEMU version output is recorded at `evidence/qemu-version.txt` and `retry-postfix-casts/evidence/qemu-version.txt` (`QEMU emulator version 11.1.3`). QEMU was invoked with `-machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d -net none`; the exact run commands and argument arrays are preserved in each run's `evidence/qemu-command.txt` and `evidence/qemu-args.json`.

Host staging used a new QCOW2 overlay per attempt over the preserved raw backing, then `qemu-nbd` bound to `127.0.0.1` on port 10991 (run 1) or 10992 (retry) and `python tools/stage-model-and-bundle.py <port>`. The staging script writes only through NBD to the new overlay. The original TempleOS ISO was attached read-only. `qemu-img check` passed before and after both VM runs.

Inside each guest, the observed sequence declined disk install and tour, ran `Mount;`, selected drive letter C, partition 1, ATA device 1 (primary IDE, Base0 `0x1F0`, Base1 `0x3F4`, unit 0), then returned to `T:/Home>`. Each run submitted one `RunFile("C:/TLMTEST.HC");` command; exact key mapping is stored in `evidence/guest-keymap.json` and `retry-postfix-casts/evidence/guest-keymap.json`.

## Guest output and failure details

### Run 1: compiler rejection

Visible guest output after `RunFile`:

```text
RunFile("C:/TLMTEST.HC");
LexExcept PrsUnaryTerm PrsExpression2 PrsExpression ERROR:
Use TempleOS postfix typecasting at "U64"
C:/TLMTEST.HC, 067
...
Compiler Parse Error at ... C:/TLMTEST.HC,067
Undefined Extern &LastFun &RunFile
```

The full screen and a zoomed crop are `evidence/runfile-result.png`, `evidence/runfile-error-zoom.png`, and `evidence/runfile-error-bottom-zoom.png`. The bundle hash in this attempt is `00E96ACBF96604E60D446ACC399AEC212144D7C4CA57EA89160F687F71DC63AC`.

### Retry: guest restart/reset, cause unresolved

The generated bundle copy changed five casts: `(U64)len` to `len(U64)` and four `(U32)p[...]` expressions to postfix casts. Transform evidence records before/after hashes and replacements in `retry-postfix-casts/evidence/cast-transform.json`. Retry bundle SHA-256 is `CCAA39158E8751470D75762B92CAF76F75B91D575ED92CDDA7FAA2B1565F5552`.

After submission, the next screenshot displayed `TempleOS V5.030` and `Boot time: 12.577s` in a boot/status window. The screen did not show `MODEL_HEADER`, `APP_SMOKE_*`, `REPLY_HEX`, or a prompt. The guest error log and QEMU stderr are empty. This run therefore does not establish whether the checkpoint reader was reached before the restart. See `retry-postfix-casts/evidence/runfile-staged.png`, `runfile-result.png`, `after-reboot.png`, and `after-reboot-zoom.png`.

## Integrity and limits

The TempleOS ISO, raw FAT32 backing, checkpoint copy, and each run's bundle hash match before and after its QEMU session. Each QCOW2 overlay hash also matches before and after its VM session; host-side staging had already populated the overlay before those pre-run hashes. QEMU shut down through HMP `quit`; both post-run `qemu-img check` results report no image errors. Hash inventories and check outputs are under each run's `evidence/` directory.

This attempt does not verify original TempleOS checkpoint loading, inference, output quality, token IDs, logits, memory bounds, performance, or broader compatibility. It does not change TERI source, the supplied archive, the historical checkpoint, TempleOS ISO, or any LARI workspace artifact. No training, external inference, paid compute, commit, or push occurred.
