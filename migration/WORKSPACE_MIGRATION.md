# TERI workspace migration

**Date:** 2026-11-28  
**Canonical workspace:** `D:\TERI`  
**Official Git remote:** `https://github.com/LarityLabs/TERI.git`

## Migration result

Development work was copied from `D:\Lari-workspace\TERI` into the independent TERI workspace at `D:\TERI`. The copy included source code, tests, checkpoint and dataset artifacts, research records, documentation, TempleOS and Aiwnios work, the local toolchain, and project-specific AIWG configuration.

Before copying, `source-inventory.jsonl` recorded every source file's relative path, byte count, and SHA-256. `copy-verification.json` reports **91,129 of 91,129 files verified**, **4,679,740,469 bytes**, **zero missing files**, and **zero mismatches**. The inventory SHA-256 is `95F3DCBCBCC0F4742B4A15005EC152D1947505077ED70877BAED45DCFA91860E`. The verification report SHA-256 is `BAF6F5CFC6A9098B73F0E0DB69D59052ACF99A455A3015C4240C3517C37B6BEC`.

The copy used Robocopy `/E` without `/MIR` or deletion options and completed with exit code `3`; this means files were copied and the destination also retained its pre-existing files. The initial archive at `D:\TERI\TERRY-v003.zip` remains present. Its SHA-256 matches the migrated `baseline\TERRY-v003.zip`: `C90DF4A66380398BB4A48D177054446151BEBD7BC9060463103AD6C327AEA6C5`. The target's pre-existing `.aiwg\sessions` directory was retained.

## Git and AIWG

Neither workspace had a root Git repository, and no nested `.git` directory or file was present in the migration source. Therefore no prior commit history or remote metadata existed to copy. The canonical workspace now has a new local Git repository on branch `main` with exactly one remote, `origin`, set to `https://github.com/LarityLabs/TERI.git`. A read-only `git ls-remote` probe returned no refs, so the remote appeared empty at migration time. No commit or push was made.

The project-specific `.aiwg\aiwg.config` now resides under `D:\TERI`; the prior target `.aiwg\sessions` directory was preserved alongside it. Global AIWG installation remains shared. No AIWG loop was running or launched for this migration.

AIWG's read-only `aiwg status --probe --json` reports `project_root: D:\TERI`, `engaged: false`, and `status: not-configured` because no provider deployment is configured. No worker loop was started.

## Process and source handling

No training process was running at preflight. The remaining QEMU process (PID 15044) was closed with a normal window-close request and exited; no TERI process should remain on the old path. All previously launched workstream agents had completed before migration. The old source tree has **not** been deleted or modified after the inventory; retain it until the user separately authorizes cleanup.

## Path handling

Current instructions, project status, SDL pkg-config metadata, CMake build configuration, and the reusable TempleOS command now use `D:\TERI`. The Aiwnios architecture probe needed a local target-triple fallback during CMake regeneration; this patch is limited to the mutable worktree copy, and the supplied source archive remains untouched. The original Aiwnios executable and HCRT image were preserved under `aiwnios/historical-build-20261128/` before the successful canonical rebuild produced new hashes. The actual historical benchmark command arrays and original TempleOS command are preserved as historical evidence. The benchmark also contains canonical rerun commands and current artifact paths. The exact pre-migration TempleOS command files are saved as `commands.executed-original.ps1` and `command.executed-original.txt` beside the canonical rerun files.

## Reverification

Run the following from `D:\TERI` to verify the migrated tree against the pre-copy inventory:

```powershell
python migration\inventory_workspace.py verify `
  --inventory migration\source-inventory.jsonl `
  --destination D:\TERI `
  --report migration\copy-verification.json
```

The inventory excludes the migration evidence created after capture and the original target-only root archive; it covers every file that existed in the source tree at capture time.

From the canonical workspace, the full Python suite passed **18/18** tests, including bit-exact comparison between uninterrupted training and checkpoint resume. A generated-data CPU smoke trained from random initialization for 8 steps, resumed to step 10, and exported a 2,772-parameter FP32 TERIModel with a verified checkpoint payload match. This confirms training/export/testing at the new root, not language quality. The Aiwnios CMake rebuild completed all 63 Ninja actions with exit code 0; known warnings remain documented in `toolchain/BUILD_RECORD.md`.
