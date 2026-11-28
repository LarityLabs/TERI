# FileRead preflight parser audit

**Scope:** source-only audit; no QEMU or guest commands.  
**Pinned source:** TempleOS V5.03 commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`, clone at `D:\TERI\templeos\research\interactive-compiler-include-audit-20261128T081617-1572df\source` (verified `git rev-parse HEAD`).  
**Observed artifact:** `D:\TERI\templeos\runs\original-templeos-rootinit-probe-20261128T140146Z-f91aba\evidence\filecheck-command.txt`; captured failure is `evidence\filecheck-result.png` / `filecheck-result-zoom.png` in that run.

## Finding

The screenshot reports a compiler parse error at `else`. The pinned parser explicitly supports this form: `PrsIf` parses the condition, parses the then-statement, checks `PrsKeyWord(cc)` for `KW_ELSE`, and parses the else-statement (`Compiler/PrsStmt.HC:459-484`). `PrsStmt` dispatches `KW_IF` to `PrsIf` (`PrsStmt.HC:973-974`) and recognizes braced statements (`PrsStmt.HC:923-930`). Thus the source does not support a conclusion that HolyC disallows `else` after a braced body. The reported token indicates that parsing had become invalid before/at the else boundary, but the pinned source alone does not isolate why this exact interactive input did so. The cause remains unresolved; likely command-entry/runtime parser context cannot be distinguished from a source syntax issue from this evidence.

`&&` is supported by the expression parser (`Compiler/PrsExp.HC:36-52,182-183`), so it is not an obvious unsupported operator. `FileRead` has the declared signature `U8 *FileRead(U8 *filename,I64 *_size=NULL,I64 *_attr=NULL)` and assigns `_size` from a local initialized to zero (`Kernel/BlkDev/DskFile.HC:1-4,72-73`). It allocates `size+1`, copies file bytes, and adds a NUL (`DskFile.HC:18-22`).

## Short safe preflight for a future fresh run

The following command avoids `else`, compound pointer arithmetic, and modifying the returned buffer. The nested guards restrict indexed reads to a non-null buffer with at least 13 file bytes; `Free(p)` runs for any non-null buffer.

```holyc
I64 n=0;U8*p=FileRead("C:/ISOPROBE.HC",&n);Print("SIZE=%d ",n);if(p){if(n>=13){Print("PREFIX=%c%c%c%c%c%c%c%c%c%c%c%c%c",p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7],p[8],p[9],p[10],p[11],p[12]);}Free(p);}
```

Expected output for the staged helper is exactly `SIZE=1273 PREFIX=U0 IsoProbe()`. The guard tradeoff is that a missing/short file has no explicit error label: it prints its size (expected zero when absent) and omits the prefix. This candidate is source-guided, not guest-tested; the previous syntax failure means no file size or prefix has been established.

## Pinned source links

- [`PrsStmt.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/PrsStmt.HC)
- [`PrsExp.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/PrsExp.HC)
- [`DskFile.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskFile.HC)
