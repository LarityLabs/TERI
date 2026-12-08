# TERI workspace migration

**Date:** 2026-11-28  
**Canonical workspace:** the root of this independent TERI repository (local path omitted)  
**Official Git remote:** `https://github.com/LarityLabs/TERI.git`

## Migration result

TERI development work was copied from a preserved legacy checkout into this independent repository. The copy included source code, tests, checkpoint and dataset artifacts, research records, documentation, TempleOS and Aiwnios work, the local toolchain, and project-specific AIWG configuration. The former checkout remains preserved as migration evidence and is not an active workspace.

Before copying, `source-inventory.jsonl` recorded every source file's relative path, byte count, and SHA-256. `copy-verification.json` reports **91,129 of 91,129 files verified**, **4,679,740,469 bytes**, **zero missing files**, and **zero mismatches**. The inventory SHA-256 is `95F3DCBCBCC0F4742B4A15005EC152D1947505077ED70877BAED45DCFA91860E`. The verification report SHA-256 is `BAF6F5CFC6A9098B73F0E0DB69D59052ACF99A455A3015C4240C3517C37B6BEC`.

The copy used Robocopy `/E` without `/MIR` or deletion options and completed with exit code `3`; this means files were copied and the destination also retained its pre-existing files. The original `TERRY-v003.zip` archive remains present. Its SHA-256 matches the migrated `baseline/TERRY-v003.zip`: `C90DF4A66380398BB4A48D177054446151BEBD7BC9060463103AD6C327AEA6C5`. The target's pre-existing `.aiwg/sessions` directory was retained.

## Git and AIWG

Neither workspace had a root Git repository, and no nested `.git` directory or file was present in the migration source. Therefore no prior commit history or remote metadata existed to copy. The independent TERI checkout now has a Git repository on branch `main` with exactly one remote, `origin`, set to the official TERI repository. A read-only `git ls-remote` probe returned no refs, so the remote appeared empty at migration time. No commit or push was made during migration.

The project-specific `.aiwg/aiwg.config` resides in the TERI repository; global AIWG installation remains shared. No AIWG loop was running or launched for this migration. The read-only `aiwg status --probe --json` check reported `engaged: false` and `status: not-configured` because no provider deployment was configured.

## Process and source handling

No training process was running at preflight. The remaining QEMU process was closed with a normal window-close request and exited. All previously launched workstream agents had completed before migration. The legacy source tree was not deleted or modified after the integrity inventory; retain it until the user separately authorizes cleanup.

## Path handling

Project instructions, status records, SDL pkg-config metadata, CMake build configuration, and reusable TempleOS commands were updated to use the independent repository checkout. The Aiwnios architecture probe needed a local target-triple fallback during CMake regeneration; this patch was limited to the mutable worktree copy, and the supplied source archive remained untouched. The original Aiwnios executable and HCRT image were preserved under `aiwnios/historical-build-20261128/` before the successful canonical rebuild produced new hashes. Historical command arrays and their canonical repository-relative rerun commands are preserved as evidence.

## Reverification

Run this from the repository root to verify the migrated tree against the pre-copy inventory:

```powershell
python migration\inventory_workspace.py verify `
  --inventory migration\source-inventory.jsonl `
  --destination . `
  --report migration\copy-verification.json
```

The inventory excludes migration evidence created after capture and the original target-only root archive; it covers every file that existed in the source tree at capture time.

From the canonical repository root, the full Python suite passed **18/18** tests, including bit-exact comparison between uninterrupted training and checkpoint resume. A generated-data CPU smoke trained from random initialization for 8 steps, resumed to step 10, and exported a 2,772-parameter FP32 TERIModel with a verified checkpoint payload match. This confirms training, export, and testing from the migrated checkout, not language quality. The Aiwnios CMake rebuild completed all 63 Ninja actions with exit code 0; known warnings remain documented in `toolchain/BUILD_RECORD.md`.
