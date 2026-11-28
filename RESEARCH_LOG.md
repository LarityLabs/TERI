# Research log

## 2026-11-28 — Workspace intake and preserved baseline

- Located the checkpoint in `D:\TERI` and Downloads. Copies of `TERRY-v003.zip` have matching SHA-256 `C90DF4A66380398BB4A48D177054446151BEBD7BC9060463103AD6C327AEA6C5`.
- Preserved the TERRY archive and extracted source under `baseline/`; all 12 extracted files match `MIGRATION_MANIFEST.json`.
- Located `Aiwnios-main.zip` and `SDL-release-2.32.4.zip` in Downloads and copied them into the workspace without changing the originals.
- The frozen checkpoint is step 1,000 with 172,544 parameters. Its source corpus contains 558 files totaling 5,733,113 raw bytes. It has 508 training files and 50 repeatedly monitored held-out files; no near-duplicate audit or untouched final split exists.
- The historical archive documents 64/64 greedy token agreement with maximum logit error `2.6424943850855698e-6`. Its generated text is mostly whitespace; this remained historical evidence until the fresh run below.

## 2026-11-28 — Aiwnios build and fresh M0 inference

- Installed the signed MSYS2 2026-11-20 base package within the TERI workspace and recorded its hash/signature in `toolchain/environment.json`.
- Built static SDL 2.32.4 from the supplied source archive, then built the supplied Aiwnios source in an isolated worktree using GCC 16.2.0, CMake 4.5.1, and Ninja 1.13.2. The full Aiwnios build exited 0. It emitted compiler warnings and 1,711 HolyC warnings; missing `T:/Headers.HH` was also reported during the HCRT build.
- Ran the frozen TERRY HolyC inference harness with a copy of the archived weights under the fresh Aiwnios binary. The run exited 0 and reported 1,380,352 loaded bytes. The copied file SHA-256 matches the frozen `terry.bin` hash.
- `evaluation/compare_m0.py` passed all checks against the fresh runtime log: 64 of 64 token IDs matched, 128 of 128 first-step logits were finite and within tolerance, and maximum absolute error was `2.6424943850855698e-6`. The runtime log lacks a weight-content digest, so byte-count output does not prove which exact content was read.
- The output began `U0 Test() {` and then collapsed to whitespace, preserving the known quality failure.
- A 3-run process benchmark measured median 1.8566518 s for startup, boot, and 64 tokens (34.47 tokens/s including startup). It did not measure kernel-only latency, memory peak, or CPU utilization. See `experiments/m0-reproduction/aiwnios-benchmark.json`.

## 2026-11-28 — CPU checkpoint resume smoke

- Ran `python train.py 100` in a separate TERRY copy. It advanced from the experiment copy to step 1,100 and wrote checkpoint SHA-256 `284E9BF4152D76E0EBA8F5D0A9141BB2A7667BDE9ECA540DD605ED8C60CF2908`; the archived checkpoint under `baseline/` remains unchanged.
- Recorded held-out loss was 2.3448837 at step 1,050 and 2.3095737 at step 1,100, compared with the historical 2.3460845 at step 1,000. Because the same held-out split was used repeatedly and the pre-run experiment-copy hash was not separately captured, treat this only as a local resume smoke, not fresh training reproduction or capability evidence.

## 2026-11-28 — HolyC SHA-256 kernel prototype

- Implemented a freestanding SHA-256 routine in `templeos/src/TLMSha256.HC` for the planned TERI model-file checksum. The first version failed known vectors because HolyC promoted shift expressions to 64 bits; masking the rotation and round operations explicitly corrected the issue.
- Under the fresh Aiwnios build, `Sha256Vectors.HC` matched the standard SHA-256 digests for `abc` and the empty byte string. `Sha256Smoke.HC` hashed the frozen `terry.bin` from inside HolyC to `F36D3E4103188FF78F34B4605F23AC928E9353265315009EA7B637E0FA076F96`, matching the host-computed SHA-256.
- The initial compile failure and subsequent vector/weight outputs are preserved under `experiments/m0-reproduction/` and `experiments/m1-format-smoke/`. This remains Aiwnios-only and is not yet verified in original TempleOS.

## 2026-11-28 — Original TempleOS boot and source intake

- Downloaded the TempleOS 5.03 ISO. It is 17,346,560 bytes, has an ISO9660 descriptor and RedSea filesystem, and locally hashes to `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`. Its local MD5 `BC0A9310776E536AD52C68DF558CFDC1` matches the published TempleOS.org `TOS_Distro.ISO` checksum and size; no SHA-256 publication or signature was found. The retrieval and checksum domains differ, and their relationship to the creator's estate remains unverified.
- QEMU 11.1.3 booted the ISO to the TempleOS shell under TCG with 768 MiB, one CPU, no network, and snapshot mode. The Hello World entry failed because the first key mapping produced `@` instead of a quote; the follow-up was incomplete. TERRY was not attempted. This does not qualify any TERI runtime.
- The source audit measured a five-file, 30,121-byte kernel source candidate from pinned TempleOS V5.03 commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`. The TempleOS site claims public-domain status while source credits identify third-party inclusions/adaptations. Candidate payload and lineage remain subject to local verification; do not train or redistribute it yet. See `research/templeos_source_intake_2026-11-28.md` and `DATASET_MANIFEST.json`.

## 2026-11-28 — Original TempleOS HelloWorld input retest

- Rebooted the preserved 5.03 ISO in QEMU 11.1.3 using TCG, `-snapshot`, and `-net none`. HMP `shift-apostrophe` corrected the prior double-quote mapping. The guest editor accepted the exact harmless source `Print("Hello, World!");`.
- File save/compile on the live-CD path raised `Drv:RedSeaAllocClus`; therefore the file-based HelloWorld smoke failed. A direct shell evaluation returned to the shell and the screenshot shows `Hello, Wo…`, with the remaining output covered by the menu overlay. Count this only as partial interactive shell evidence; it does not qualify file compilation, model loading, or inference.
- QEMU was closed through HMP `quit`. Full commands, key sequence, screenshot, monitor/guest logs, and shutdown evidence are under `templeos/runs/original-templeos-helloworld-retest-20261128T050150-938a90/`.

## 2026-11-28 — AIWG and delegated work

- AIWG 2026.11.0 local discovery and a dataset-provenance query completed. The TERI AIWG workspace initialized with Claude as its default provider, but `aiwg status --probe --json` reported `engaged: false`; Codex authentication/worker qualification were unknown, and the optional SQLite session feature was missing.
- No AIWG detached worker loop was launched: the detected default loop path skips permission checks and no provider was qualified. Native Codex subagents were used in bounded tasks for baseline verification, corpus/source intake, and VM investigation. Their outputs were reviewed and integrated locally.

## 2026-11-28 — Corpus provenance and rights audit

- Recomputed all 558 historical corpus entry sizes and SHA-256 values from the preserved Aiwnios archive; all matched. The 25 other `.HC`/`.HH` members reconcile to 23 files under the historical 65-byte filter and two byte-identical duplicate copies of the manifested `Demo/Apps/ZoneOut.HC`.
- Recomputed the five TempleOS pilot hashes and sizes against the pinned local manifest; all matched. This does not establish complete lineage or license coverage.
- The Aiwnios ZIP's upstream commit is not recorded, and its repository-level BSD text does not resolve every included TempleOS-derived, community, or third-party file. Both the historical corpus and pilot remain uncleared for redistribution; real-data training remains gated. Full evidence and source links are in `research/corpus_rights_provenance_audit_2026-11-28.md`.

## 2026-11-28 — Isolated Aiwnios inference microbenchmark

- Ran three independent Aiwnios processes against the existing 172,544-parameter FP32 TERIModel fixture. Each run timed 12 model loads, 25 warmed 12-token `TLMForwardLast` calls, and 200 `TLMSampleToken` calls. Output comparisons/checksums and token range checks were performed after their measured intervals; function success checks and loop overhead remain included.
- Across the three runs, per-operation means ranged 32.1–33.7 ms for load, 1.265–1.349 ms for forward, and 43–45 µs for sampling. Forward logits matched the warmup exactly and fixed-seed sampling parity returned token 9. The integer-microsecond timer showed 947–962 equal immediate-read pairs out of 1,000 and a maximum observed delta of 1 µs.
- These measurements cover one small fixture and Aiwnios on Windows, not original TempleOS, production-sized generation, memory use, or model capability. Full runner, logs, measurements and hashes are under `experiments/m2-inference-microbenchmark-20261128/`.

## 2026-11-28 — TERIModel v1 and bounded HolyC generation

- Added `tools/teri_model.py`, `MODEL_FORMAT.md`, and an 80-byte v1 format with dimension, dtype, parameter-count, payload-size, payload-SHA-256, architecture-code, and tokenizer-code fields. The v1 architecture code describes the single-layer, single-head decoder transformer. Tokenizer code 1 is restricted to the historical 128-token byte mapping; code 0 marks external or fixture tokenization.
- Implemented `templeos/src/TLMModelV1.HC`, including FP32/FP64 loading, header and payload validation, finite-weight checks, dynamic dimensions within documented caps, last-position inference, and overflow rejection. Fixed an initial HolyC expression bug in the attention scale after stage-by-stage comparison showed the scale was enormous and softmax had become one-hot.
- Implemented `templeos/src/TLMGeneration.HC` with bounded output capacity, explicit context limits, deterministic Park-Miller sampling, temperature, top-k, top-p, repetition penalty, stop tokens, and rejection of invalid parameters/logits. Added `templeos/src/TLMTokenizer.HC` for the ASCII-128 replacement mapping.
- FP32 and FP64 TERIModel exports of the frozen checkpoint each matched the reference in Aiwnios: 128 of 128 first logits within tolerance and 64 of 64 generated token IDs. The two FP32 process captures were byte-identical. A deterministic synthetic 7-token / 4-wide model also matched all 7 logits (maximum absolute error `5.5659161446453e-9`) and 5 generated IDs.
- The sampler smoke checked repeated-seed determinism, top-k, top-p, repetition penalty, stop conditions, tokenizer mapping, ASCII round-trip, invalid token IDs, context boundaries, capacity overflow, NaN parameters, and extreme logits. Cold reload produced zero logit difference. Runtime rejection tests passed for same-size checksum corruption, truncation, bad version/architecture/tokenizer IDs, bad dimensions, incompatible tokenizer vocabulary, non-finite weights, and overflowing attention.
- Python model-format unit tests passed for exact serialization, FP32/FP64, metadata and dimensions, malformed headers, same-length corruption, truncation, trailing bytes, tokenizer constraints, shape validation, and overwrite protection. These tests and runtime runs are Aiwnios/Python-only; original TempleOS remains unverified. They do not change the whitespace-collapse or model-quality result.

## 2026-11-28 — TempleOS ISO and kernel pilot checksum correction

- A local MD5 calculation confirmed the ISO equals the published `TOS_Distro.ISO` MD5 and size on the TempleOS.org downloads index. Updated `TempleOS_v5-03.ISO.provenance.json` to distinguish published MD5 from the locally calculated SHA-256 and the separate templeos.net retrieval URL. Neither checksum entry proves the domains are controlled by the creator's estate.
- Five extracted kernel files remain hash-matched to pinned source and classified as pending rights review. No training or redistribution used them.

## 2026-11-28 — Historical train/held-out near-duplicate screen

- Independently revalidated all 558 manifest byte lengths and SHA-256 values in `baseline/Aiwnios-main.zip`, then scored all 25,400 train-to-held-out pairs by normalized Indel similarity over raw bytes at a 0.80 reporting threshold. No exact cross-split hash duplicates were found.
- Four pairs exceeded threshold. Each was a 67–72 byte `Load.HC` launcher compared with held-out `Apps/Logic/Load.HC`; independent Levenshtein scores were 0.817–0.853, while distinct 16-byte-shingle Jaccard scores were 0.159–0.167. Direct byte inspection showed short shared launcher boilerplate, not copied implementation. See `research/corpus_near_duplicate_scan_2026-11-28/report.md` and its reproducible scanner/CSV.
- This bounded whole-file screen can miss fragments, within-split pairs, and lower-similarity overlap. The held-out set was reused during historical training and is not an untouched final split. It does not affect unresolved license clearance.

## 2026-11-28 — TempleLM prompt/chat source prototype

- Added `templeos/apps/TempleLM.HC`, composing the v1 loader, byte tokenizer, generator, bounded prompt/reply buffers, startup-configurable sampling options, and an explicit `/exit` command. It warns that the baseline smoke artifact has poor, whitespace-heavy output.
- An isolated Aiwnios harness passed a synthetic `Hello` prompt through the same bounded reply function, checked output length, rejected an over-context prompt, and verified `/exit`. I reran the isolated runner from `D:\TERI`; it exited 0 with `APP_SMOKE_PASS` using the fixture hash `66380B5E8EBF28134A3D18D602EB029F5E9FFFBA47872C6E8F8EE6FE8AFF4CE6`.
- The GetStr and numeric settings dialogs compiled but were not manually exercised. This is not original TempleOS compatibility or language-quality evidence. Artifacts are in `experiments/m1-templelm-chat-smoke-20261128/`.

## 2026-11-28 — Original TempleOS disposable disk probe

- Attached a newly created 128 MiB raw disk as `ide0-hd0`; QEMU `info block` identified the original TempleOS ISO separately as read-only `ide1-cd0`. After reviewing the installation guide and pinned V5.03 `DskPrt`/mount/RedSea sources, ran `DskPrt;` only against that disposable disk.
- The guest reached the Mount Drives screen but returned to its shell after selecting `C` without a clear ATA port/device prompt. Stopped before formatting, transfer, or compile/run. The disk's pre/post SHA-256 remained `254BCC3FC4F27172636DF4BF32DE9F107F620D559B20D760197E452B97453917`; QEMU exited cleanly and the source ISO was not changed. See `templeos/runs/original-templeos-writable-disk-20261128T052216-f6c2a1/REPORT.md`.
- File-based HelloWorld and all model/parser compatibility gates remain open.

## 2026-11-28 — Original TempleOS staged disposable-disk retry

- Repeated the original TempleOS 5.03 test with a new zero-filled 128 MiB raw disk as the only ATA hard disk and the original ISO on a separate read-only CD device. ATA probing identified the new disk at primary IDE Base0 `0x01F0`, Base1 `0x03F6`, Unit 0. The guest displayed a single `C:` primary partition (`0x0003EC10` blocks); the confirmation was accepted for this disposable disk only.
- After confirmation the screen changed to an unclear task/status pane. Neither successful formatting nor mounting could be verified. A read-only `DrvRep;` probe did not yield clear output. `Ed("C:/HelloWorld.HC");` was staged but not submitted; there was no file save or compile/run attempt.
- QEMU shut down cleanly. The base raw image remained 134,217,728 bytes and retained SHA-256 `254BCC3FC4F27172636DF4BF32DE9F107F620D559B20D760197E452B97453917`. Because `-snapshot` redirects guest writes to a temporary overlay, the base hash does not prove the guest made no writes. Full transcript, screenshots, and command are in `templeos/runs/original-templeos-writable-disk-20261128T054137-c81b7e/REPORT.md`. Original TempleOS file-based execution remains unverified.

## 2026-11-28 — Read-only ATAPI ISO source-transfer probe

- Built a minimal 45,056-byte ISO9660 image containing a 25-byte `Print("Hello, World!");` source. The Level 1 directory identifier was `HELLO.HC;1`; host-side checks matched the primary volume descriptor, directory entry, extent, byte count, and source payload.
- Attached it as `ide1-cd1` read-only beside the unchanged TempleOS boot CD at `ide1-cd0`. Original TempleOS `Mount;` recognized the new ATAPI device and listed it as `U ISO9660 ATAPI` while retaining the boot CD as `T`.
- `Dir("u:/");` raised `Except:Drv:ISOInit...`; no file listing or file read was verified, and no source was opened or compiled. This isolates a failure after ATAPI device discovery/mount registration, but does not establish whether the custom ISO image or the guest's ISO reader caused it. The original ISO SHA-256 remained unchanged and QEMU exited cleanly. Evidence: `templeos/runs/original-templeos-readonly-iso-20261128T060641-4e81d2/REPORT.md`.
- Next, compare with a standards-generated Windows ISO and first verify its file contents on the host; do not send a guest source command unless `U:/` lists the file clearly.

## 2026-11-28 — Windows IMAPI2 ISO9660-only comparison

- Used built-in `IMAPI2FS.MsftFileSystemImage` to create a single-session, start-block-zero, ISO9660 Level 1 image containing only `HELLO.HC`. Windows mounted it read-only as CDFS, listed the 25-byte file, and read the payload byte-for-byte equal to the source.
- QEMU `info block` confirmed the original TempleOS ISO as read-only `ide1-cd0` and the generated image as read-only `ide1-cd1`. TempleOS `Mount;` recognized dev 2 as the second ATAPI device and registered it as `U ISO9660 ATAPI`.
- `Dir("U:/");` again raised `Except:Drv:ISOInit+0x027A` with `DskCacheInvalidate`, `BlkDevInit`, and `DskChg` stack frames. No guest file read/listing, source include, compile, or execution passed. QEMU exited cleanly; the supplied ISO hash was unchanged. Full evidence is in `templeos/runs/original-templeos-imapi2fs-20261128T062114-a09d37/REPORT.md`.
- Inspection of pinned V5.03 `Kernel/BlkDev/DskCDDVD.HC` explains the likely failure: `ISOInit` has no primary-descriptor case, accepts a supplementary descriptor to set the root directory, and throws upon the terminator. The input image contained only a primary descriptor followed by a terminator. This is a source-level explanation that motivates, but does not prove success of, an ISO9660+Joliet retry.

## 2026-11-28 — Windows IMAPI2 ISO9660 + Joliet transfer probe

- Built a single-session ISO9660+Joliet image with Windows IMAPI2FS. Its descriptor sequence was type `1,2,255`, with Joliet escape bytes `%/E`; Windows mounted it read-only as CDFS, listed the 25-byte `HELLO.HC`, and read the payload byte-for-byte equal to the source.
- With both CDs attached read-only under QEMU `-snapshot` and `-net none`, original TempleOS mounted the transfer disc as `U ISO9660 ATAPI`. `Dir("U:/");` returned `File System Not Supported` and `No matching entries`, replacing the prior `ISOInit` exception. No guest file listing/read, include, compile, or execution passed; QEMU exited cleanly.
- Pinned V5.03 source inspection distinguishes the layers: `ISOInit` accepts the supplementary descriptor, the generic `FileRead` dispatch in `DskFile.HC` handles only RedSea/FAT32, and `FileSysISO.HC` defines a separate `ISO1FileRead` helper. `ISO1FromName` decodes paired-byte names. A fresh bounded run is testing direct root-file readback via this helper; this does not yet establish guest file readability or source execution. Evidence: `templeos/runs/original-templeos-imapi2fs-joliet-20261128T063024-fc20e1/REPORT.md`.

## 2026-11-28 — Joliet direct-reader attempt stopped at command entry

- Started a fresh original TempleOS 5.03 QEMU run with the validated Joliet image and original boot ISO both read-only, `-snapshot`, and networking disabled. After declining install and tour, the screenshot shows the guest at `T:/Home>` with lowercase `mount;`; submitting it produced `ERROR: Undefined identifier at ";"`.
- The guest never reached mount selection or the planned `ISO1FileRead` call. No file read, include, compile, execution, or guest disk write occurred. QEMU exited via HMP `quit`; PID 10124 was absent afterward. Original ISO, Joliet image, and source file before/after hashes match.
- The prior Joliet run's pre-submit screenshot shows uppercase `Mount;` and a completion match. This lowercase attempt stopped at command entry; the uppercase retry followed in a fresh run and mounted the secondary CD. Full evidence: `templeos/runs/original-templeos-iso1file-readback-20261128T064208-e18b44/REPORT.md`.

## 2026-11-28 — Stock ISO helper availability checks

- A follow-up retry explicitly entered uppercase `Mount;`, verified the autocomplete match, probed secondary IDE ATAPI device 2, and mounted it as `U ISO9660 ATAPI`. The `ISO1FileRead(...)` expression failed at the parser with `Invalid val` / `Compiler Parse Error`; it did not execute and no source bytes were read.
- Pinned `Kernel/Kernel.PRJ` includes `BlkDev/MakeBlkDev`, and `Kernel/BlkDev/MakeBlkDev.HC` lists the RedSea and FAT implementations plus `DskCDDVD` but does not include `FileSysISO.HC`. This source-level build-list observation is consistent with the undefined `ISO1FileRead` symbol in the stock session. A generic `FileRead` check for `T:/Kernel/BlkDev/FileSysISO.HC` on the boot CD returned `File not found`. The helper was not included; no command attempted to read from U after the check.
- The pinned helper was later staged on a read-only FAT32 image and included in a disposable TempleOS session. That helper route failed during compilation at a missing private type; source audit then showed the cluster reader had no ISO dispatch. It did not establish stock ISO directory/file support. Evidence: `templeos/runs/original-templeos-iso1file-readback-retry-20261128T065050-b62c91/REPORT.md` and `templeos/runs/original-templeos-inmemory-isofile-readback-20261128T070322-c71d3a/REPORT.md`.

## 2026-11-28 — FAT32 helper transfer and include diagnostic

- Fetched pinned `Kernel/BlkDev/FileSysISO.HC` (5,420 bytes, SHA-256 `B3BBC53EDAB277F779769A051BCA12439E7E7080D5915FA05551436DE666853E`) and built a 64 MiB MBR/FAT32 helper image. An independent parser verified partition type `0x0C`, cluster/FAT geometry, equal FAT copies, the 8.3 root entry and file chain, and byte-equal host readback.
- QEMU rejected the raw helper disk as read-only with and without global `-snapshot`. A fresh QCOW2 overlay backed by that verified raw image allowed launch; original TempleOS and Joliet CDs remained explicitly read-only, no guest write/format/partition command was issued, and raw base/overlay hashes remained unchanged.
- Original TempleOS mounted the helper partition as `C` and Joliet media as `U`. `#include "C:/FILESYSI.HC"` stopped with `Expecting type at "CISO1Date"`; the helper did not compile, no `ISO1FileRead` call ran, and no U file was read. A bounded wrapper attempt will declare the private ISO date/directory types from pinned `Kernel/KernelA.HH` while leaving the helper source unchanged. Evidence and builder/validator: `templeos/runs/original-templeos-fat32-helper-readback-20261128T071709-9bd174/REPORT.md`.

## 2026-11-28 — Host-validated Joliet custom-block probe attempts

- A separate host parser passed on the actual ISO9660+Joliet image: supplementary descriptor sector 17 (`%/E`), root extent 24 (122 bytes), and the UCS-2BE root record `HELLO.HC;1` at offset 68, extent 25, size 25. The recovered 25-byte payload equals `Print("Hello, World!");\r\n`, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; host FNV-1a64 is `30222AA5770EABEE`.
- Pinned V5.03 `Kernel/BlkDev/DskBlk.HC` defines `Bool BlkRead(CDrv *dv,U8 *buf,I64 blk,I64 cnt)` and dispatches ATAPI reads. A transient RAM-only helper was prepared to read one 2,048-byte root block and at most one 512-byte data sector; it contains no write calls and would not establish stock ISO filesystem support.
- Three fresh original-TempleOS QEMU runs did not invoke `BlkRead`. In the first, the include line had an extra trailing `C`. In the second, a clean include without a semicolon returned to the prompt, but `IsoProbe;` was undefined. In the third, a semicolon-terminated include matching pinned `Compiler/CMain.HC` `ExeFile` expansion also returned cleanly, but the single `IsoProbe;` invocation remained undefined. `ExeFile` constructs `#include "<path>";` and passes it through `ExePutS`; this source finding does not explain why the prompt did not expose `IsoProbe`.
- No guest Joliet bytes or guest FNV were obtained. Each run kept the original and Joliet CDs read-only, networking disabled, and the FAT32 base behind a QCOW2 overlay. All three exited through HMP `quit`; the QEMU processes are absent and original ISO, Joliet ISO, helper source, and FAT32 backing hashes match before/after. Reports: `templeos/runs/original-templeos-blkread-joliet-probe-20261128T074146-e70db2/REPORT.md`, `templeos/runs/original-templeos-blkread-joliet-retry-20261128T075511-a74857/REPORT.md`, and `templeos/runs/original-templeos-blkread-joliet-final-20261128T080420-cfb29d/REPORT.md`.
- Next investigate pinned interactive compilation, file execution, and function symbol visibility from source; validate a different invocation mechanism before considering another guest run. Do not describe these as failed raw reads; no raw read occurred.

## 2026-11-28 — Pinned interactive compiler include audit

- Source-only audit of pinned TempleOS V5.03 commit `c26482bb6ad3f80106d28504ec5db3c6a360732c` found that `Lex` resolves `#include` with `FileRead` and passes the result into the include stream without checking for a null buffer. `ExePutS` catches `Compiler` and `Break` exceptions, so a prompt return alone does not prove the included file was read or compiled. The previous captures do not distinguish an unreadable/missing helper from a caught compiler exception.
- The parser creates named function definitions in the same task hash table and compiles them there; `public` is not shown as a prerequisite for same-task lookup. Pinned `RunFile` calls `ExeFile` and then `LastFun(argc,argv)`, which is the source-supported way to execute the last function defined by a file. The full line-referenced audit and source URLs are in `templeos/research/interactive-compiler-include-audit-20261128T081617-1572df/report.md`.
- This audit led to the one-shot `RunFile` experiment recorded below; it established file readback and function entry, but not a read of the intended Joliet root.

## 2026-11-28 — Original TempleOS RunFile Joliet probe

- A guest `FileRead` check on the FAT32 helper volume returned exactly 1,524 bytes and prefix `U0 IsoProbe()`. The single `RunFile("C:/ISOPROBE.HC");` invocation compiled and entered the probe, distinguishing this run from the prior include attempts.
- The probe printed `ISO_PROBE_START root=0 spc=0` and `ISO_PROBE_FILE_NOT_FOUND`. These values were read from `CDrv.root_clus` and `CDrv.spc`, then multiplied to block offset 0; they were not confirmed as values parsed from the Joliet descriptor. The helper searched the returned block while the host-validated root directory is at extent 24, so the intended root and 25-byte payload were not verified. No guest FNV64 or content match was obtained; this does not establish stock ISO filesystem support.
- QEMU exited through HMP `quit`; PID 34320 was absent. The TempleOS ISO, Joliet ISO, helper source, and shared FAT32 raw base retained their pre-run hashes. No retry was made. Full command, transcript, hashes, and captures: `templeos/runs/original-templeos-runfile-20261128T132618Z-5c29a2/REPORT.md`.
- The follow-up source audit below explained the zero pre-read fields as lazy ATAPI initialization; whether the deferred `ISOInit` completed during that run remains unobserved.

## 2026-11-28 — ATAPI lazy-initialization source audit

- Confirmed the mapped `U:` drive was the Joliet secondary ATAPI CD (QEMU `ide1-cd1`, device 3, unit 1). The host parser independently records SVD sector 17 and root extent 24; with 2,048-byte ISO sectors, the root begins at 512-byte block 96 and occupies four blocks.
- Pinned V5.03 source shows `Mount` registers ATAPI as `FSt_ISO9660` with size zero, `Let2Drv('U')` returns the mapped slot without initializing it, and the slot is zeroed when allocated. `DskCacheInvalidate` runs `ISOInit` for ATAPI unless the read-only override is active. The probe read the zero `root_clus`/`spc` values and computed block 0 before its first `BlkRead` could trigger lazy initialization. This is the likely cause of `ISO_PROBE_FILE_NOT_FOUND`; whether the deferred `ISOInit` completed remains unobserved. Full source/evidence audit: `templeos/research/atapi-lazy-init-audit-20261128T135704Z-a66aee/REPORT.md`.
- A root-block digest attempt was later made with fresh media protections, but it stopped during Mount setup before helper preflight or any guest read. See the final entry below.

## 2026-11-28 — Root-initialization check stopped at guest preflight

- A fresh QEMU run used the original TempleOS ISO and Joliet ISO read-only, networking disabled, and a new QCOW2 overlay over the unchanged FAT32 helper base. The first launch was rejected before boot because the overlay was marked read-only; the corrected launch made only the disposable overlay writable. No guest write/format/partition commands were issued.
- The guest confirmed C as FAT32 on the helper disk and U as the intended secondary ATAPI Joliet CD. Its one submitted `FileRead` preflight failed with `Missing Expression at 'else'`. The helper's size/prefix therefore remain unverified; `RunFile`, `DskCacheInvalidate`, `BlkRead`, root scanning, and payload read were not attempted.
- HMP `quit` completed and QEMU PID 33276 is absent. Pre/post hashes matched for the TempleOS ISO, Joliet ISO, FAT32 raw backing, helper source, and QCOW2 overlay. Full evidence: `templeos/runs/original-templeos-rootinit-probe-20261128T140146Z-f91aba/REPORT.md`.
- The simplified no-`else` preflight succeeded in the follow-up recorded below.

## 2026-11-28 — Root initialization with corrected preflight

- The fresh run used read-only boot/Joliet CDs, `-net none`, and a new writable QCOW2 overlay over the unchanged FAT32 helper base. Guest mount selection confirmed C as the helper FAT32 volume and U as the intended Joliet ATAPI CD.
- The single no-`else` guest preflight returned exactly `SIZE=1273 PREFIX=U0 IsoProbe()`. The one `RunFile("C:/ISOPROBE.HC");` call then invoked `DskCacheInvalidate` and printed `ISO_META fs=3 root=220000 spc=4`. Its guard stopped before `BlkRead`; neither root block nor payload was read.
- HMP `quit` completed and QEMU PID 32332 was absent. The TempleOS ISO, Joliet ISO, FAT32 backing, helper source, and overlay hashes matched their pre-run values. Evidence: `templeos/runs/original-templeos-rootinit-probe-retry-20261128T1430Z-7a93c1/REPORT.md`.

## 2026-11-28 — Joliet root descriptor structure offset audit

- The pinned `CISOPriDesc` layout in `KernelA.HH` totals 152 bytes before `root_dir_record`; its `loc` field is therefore at offset 154. ISO9660 places that record at descriptor offset 156 and its extent field at 158. The host-verified Joliet SVD bytes at offsets 154–161 are `00 00 22 00 18 00 00 00`.
- Reading four bytes from the pinned structure's location offset gives `00 00 22 00`, or `0x220000`, exactly the guest value. Reading from the standard offset gives extent 24. This strongly supports a four-byte pinned structure-layout mismatch (`pad[20]` versus the 24 bytes needed before the root record) as the reason ISOInit sets the wrong root field. The source/image byte analysis and hashes are in `templeos/research/joliet-root-offset-layout-audit-20261128/REPORT.md`.
- The first digest setup attempt stopped at the Mount `I/O Port Base0:` prompt without confirming U. A separately authorized fresh run then reused the successful prior key sequence, confirmed U visibly, and obtained a guest FNV64 match for the host root block; the helper scanner failed because its Joliet identifier offsets were one byte late. Details and limitations are in the next research-log entry.

## Unresolved

- Native HolyC inference on original TempleOS.
- Original TempleOS compilation and testing of the model parser, checksum, tokenizer, and sampler.
- Useful language, HolyC coding, mathematics, and reasoning capability.
- Full source-level license and near-duplicate audit of the historical corpus, including fragment-level and within-split detection.
- Frozen validation and untouched final test sets.
- Dynamic architecture, tokenizer alternatives, quantization, and AMD GPU training. No AMD GPU toolchain or billed compute was used.

## 2026-11-28 — Root-block digest attempt stopped at Mount setup; corrected attempt matched block digest

- Host-side parsing and digesting succeeded for the exact Joliet root block at extent 24: 2,048 bytes, SHA-256 `86893401FEFBD4C043869905EE004112E06C02485C8CB423880E57DCAE7B8699`, FNV-1a64 `B82532294E6D8BDA`. The `HELLO.HC;1` record was parsed at offset 68 with extent 25 and size 25. These values are host expectations only.
- The guest booted with the original and Joliet CDs read-only, `-net none`, and only a fresh QCOW2 helper overlay writable. C was mounted. Mount U showed ATARep device 3 as ATAPI secondary IDE (base0 `0x0170`, base1 `0x0374`, unit 1). After `p` and selecting `3`, the screen remained at `I/O Port Base0:`; U was not confirmed in Defined Drives. The run stopped before helper preflight, RunFile, BlkRead, root scan, or payload read.
- HMP quit completed after a direct monitor command; QEMU PID 29108 is absent. TempleOS ISO, Joliet ISO, raw FAT32 backing, helper source, and overlay hashes match before/after. No guest data arrival is established. Full report and screen/hash evidence: `templeos/runs/original-templeos-rootblk-digest-20261128T1545Z-b77e31/REPORT.md`.
- This setup failure was followed by the one authorized fresh-overlay retry in `templeos/runs/original-templeos-rootblk-digest-retry-20261128T152535Z-6bd91a/REPORT.md`. It reused the previously verified Mount sequence, confirmed U as ISO9660 ATAPI at Base0 0x170/Base1 0x374/Unit 1, and passed the exact helper preflight.


## 2026-11-28 — Corrected Joliet root-block digest attempt

- A fresh overlay run confirmed C as FAT32 and U as ISO9660 ATAPI, Base0 `0x0170`, Base1 `0x0374`, Unit 1. The single preflight returned `SIZE=1273 PREFIX=U0 IsoProbe()` and the single `RunFile` call ran the helper.
- After `DskCacheInvalidate`, the helper required `spc=4` and read exactly four sectors at block 96. Guest FNV-1a64 `B82532294E6D8BDA` matched the host FNV for Joliet root extent 24. Host SHA-256 for that 2,048-byte block is `86893401FEFBD4C043869905EE004112E06C02485C8CB423880E57DCAE7B8699`; no guest SHA was computed. The matching FNV is strong evidence of the root-block buffer contents with the usual collision limitation.
- The helper's name check returned `HELLO_RECORD_NOT_FOUND`. Host audit of its source against saved block bytes found the checker starts the Joliet identifier at `o+34`, but it begins at `o+33`; the `;`/version checks are also one byte late. A corrected host scan confirms the record and its extent/size 25, while the helper check would fail. No guest record assertion passed and no payload was read. No retry was made in this VM. The next separately bounded check should fix the scanner offsets, gate the payload read on the exact record, and compare bytes only; do not execute or write the payload. See `evidence/corrected-host-record-scan.json` in the run folder.
- QEMU PID 8752 exited after HMP quit. The original ISO, Joliet ISO, FAT32 raw backing, helper source, and fresh QCOW2 overlay hashes match before/after; qemu-img reported no overlay errors. Full screenshots, transcript, hashes, and scanner offset audit are in `templeos/runs/original-templeos-rootblk-digest-retry-20261128T152535Z-6bd91a/`.






## 2026-11-28 — Corrected guest root-record and payload byte comparison

- A new one-shot original-TempleOS TCG run mounted the Joliet target at U using the previously captured successful mapping. The helper preflight read 1,463 bytes with prefix `U0 IsoProbe()`. Its single `RunFile` output reported a guest FNV-1a64 match for root block 96, then the corrected Joliet record at offset `0x44` (68), extent `0x19` (25), size `0x19` (25), followed by `PAYLOAD_BYTES_MATCH` after reading only the one 2048-byte block at block 100 and comparing its first 25 bytes. The printed values use `%X`, hence the hex display.
- The host separately verifies that ISO extent 25 contains the 25-byte `Print("Hello, World!");` CRLF source, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`. Guest did not execute or write the file.
- This establishes bounded custom raw-block data access and byte comparison for the tested images; it does not establish stock TempleOS Joliet file support. HMP shutdown completed, PID 16316 is absent, qemu-img check found no errors, and all five listed input/helper/overlay SHA-256 values match pre/post. Full report and captures: `templeos/runs/original-templeos-rootblk-payload-check-20261128T155434Z-82ac91/REPORT.md`.


## 2026-11-28 — Original TempleOS harmless file write/readback/RunFile

- A first fresh-overlay helper staging attempt stopped before QEMU because the staging script tried to modify immutable `bytes`; its report and partial overlay are preserved at `templeos/runs/original-templeos-runfile-payload-20261128T161711Z-a13c5e/REPORT.md`. The raw FAT32 backing hash remained unchanged.
- A corrected host staging script validated exact helper readback into a fresh QCOW2 overlay, allocating one extra FAT32 cluster only in that overlay. Under original TempleOS TCG (`-net none`), C mounted as the FAT32 helper disk and U as the read-only Joliet ATAPI CD. Guest preflight returned `SIZE=2008 PREFIX=U0 IsoInstallRun(`.
- The single `RunFile("C:/ISOPROBE.HC");` call passed root FNV, exact HELLO.HC;1 record, and exact payload-byte checks; observed the unique destination `C:/RUN162048.HC` absent; wrote it; then read back 25 bytes exactly. The nested `RunFile` printed `Hello, World!`. Output then showed the helper ran again and stopped at `STOP_TARGET_EXISTS`; no second manual invocation/write was made. This is observed `RunFile`/last-function re-entry behavior in this session.
- The original TempleOS ISO, Joliet ISO, and raw FAT32 backing hashes match before/after. Only the fresh QCOW2 overlay hash changed, as expected, and `qemu-img check` found no errors. HMP shutdown completed and PID 38164 is absent. This passes one bounded harmless file-based write/read/run; stock Joliet file API support, model loading, and inference remain unverified. Full evidence: `templeos/runs/original-templeos-runfile-payload-20261128T162048Z-c42e81/REPORT.md`.

## 2026-11-28 — Original TempleOS TERIModel v1 smoke stopped at guest UI preflight

- A run-only bundle assembled from the current HolyC SHA-256, model, tokenizer, generation, app, and smoke sources passed exact FAT32 overlay readback alongside the unchanged 690,256-byte TERRY v0.0.3-derived TERIModel v1 FP32 checkpoint copy. The checkpoint hash is `66380B5E8EBF28134A3D18D602EB029F5E9FFFBA47872C6E8F8EE6FE8AFF4CE6`; the generated bundle hash is `00E96ACBF96604E60D446ACC399AEC212144D7C4CA57EA89160F687F71DC63AC`.
- The original TempleOS 5.03 QEMU TCG guest mounted the fresh overlay as C: FAT32. The subsequent read-only `FileRead` size-check command could not be staged reliably through the UI automation tool: input timed out before a screenshot/result and was not submitted with Return. No guest file read, model load, inference, or generated bytes are evidenced; `RunFile` was not issued.
- QEMU exited cleanly through HMP; PID 26188 is absent. `qemu-img check` found no errors. The TempleOS ISO, raw backing, overlay, bundle, and model copy hashes match pre/post. Host Aiwnios preflight returned exit 0 without syntax/compiler errors but did not emit smoke markers, so it only establishes source load/compile behavior. See `templeos/runs/original-templeos-model-v1-smoke-20261128T164649Z-8b37c1/REPORT.md`.

## 2026-11-28 — TERI clean-room synthetic v2 training and release

- Built a separately reviewed 1,000-example AI-assisted synthetic corpus with 600/200/200 train/validation/final-evaluation splits by template family. Its data manifest SHA-256 is `B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B`. The generator reads no external source payload and no historical TERRY, Aiwnios, or TempleOS source.
- Trained architecture 1/tokenizer 1 from random parameters using CPU, seed `20261128`, PyTorch `2.7.1+cpu`, 1,000 updates, and 1,024,000 input-token positions. The checkpoint records step 1,000, 172,544 parameters, training loss `1.876396`, validation loss `1.833109`, and SHA-256 `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`.
- A separate resume run loaded the checkpoint with the same manifest, started at step 1,000, and wrote a new step-1,001 checkpoint. The original checkpoint remained unchanged.
- Packed FP32 TERIModel v1 export SHA-256 is `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`. Format and checkpoint-payload verification passed. A separate Aiwnios Windows run loaded this model through the HolyC TempleLM chat path and passed synthetic prompt, output-bound, context-rejection, and `/exit` checks.
- Post-training final-evaluation opened only five final-split files and scored 56,130 next-token positions. Clean-room mean NLL was `1.913579` nats/token (2.760711 bits/token); comparison-only historical TERRY was `3.256480` (4.698108 bits/token). This measures fit to the shared templated synthetic set only; no broad capability is established.
- A separate original TempleOS v5.03 attempt using the existing historical TERRY checkpoint failed before model load with an undefined-identifier parse error at `::` and `#UD Invalid Opcode`; no original TempleOS token IDs or logits were verified. It did not test clean-room v2. See `experiments/cleanroom-v2-2026-11-28/ORIGINAL_TEMPLEOS_FAILURE.md`.
- The clean-room model, resumable checkpoint, data, source tools, configuration, and checksums are published in the [experimental GitHub release](https://github.com/LarityLabs/TERI/releases/tag/cleanroom-v2-2026-11-28). The package excludes historical TERRY weights and all uncleared external source archives.
