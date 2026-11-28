# Dataset

## Historical v0.0.3 corpus

The training script reads `.HC` and `.HH` files from the supplied Aiwnios source archive. It removes exact byte-identical files by SHA-256, skips files shorter than 65 bytes, maps each byte above ASCII 127 to `?`, and assigns whole files to train or held-out sets using the first eight hexadecimal digits of the file hash. The archived manifest records 508 training files and 50 held-out files.

The held-out set was used repeatedly during training. The archived corpus has no comprehensive near-duplicate audit and no untouched final evaluation set. A bounded whole-file cross-split scan is now recorded below; source-level licenses have not been fully audited, so this corpus is not cleared for redistribution.

The archived manifest contains 558 file records, all under `Aiwnios-main/`, comprising 553 `.HC` and 5 `.HH` files. Their recorded source lengths sum to 5,733,113 bytes, with 5,465,455 bytes assigned to training and 267,658 bytes assigned to the held-out split. The manifest records an Aiwnios source snapshot, not a file inventory from an original TempleOS release. It does not establish whether individual Aiwnios files include or adapt original TempleOS material.

The Aiwnios archive has a BSD 3-Clause license text at its root. The TempleOS website states that TempleOS-related material should be considered public domain, and Terry Davis's credits document describes TempleOS as public domain while identifying specific third-party inclusions and adaptations. The existing file-level corpus audit is incomplete and remains uncleared for redistribution.

The 2026-11-28 provenance audit independently matched all 558 manifest entries to their raw bytes in the preserved Aiwnios source archive. It also reconciled the archive's 25 other `.HC`/`.HH` members: 23 are below the historical 65-byte intake limit and two are duplicate copies of a manifested `ZoneOut.HC`. This confirms snapshot identity, not its upstream commit or file-level license coverage. The full report is [corpus_rights_provenance_audit_2026-11-28.md](research/corpus_rights_provenance_audit_2026-11-28.md). The corpus remains `historical_unreviewed` and is not cleared for redistribution or new training.

A separate whole-file raw-byte screen compared every recorded train/held-out pair (25,400 pairs). It found no exact cross-split duplicates and four candidates met the normalized Indel threshold of 0.80. Each is a 67–72 byte `Load.HC` launcher paired with held-out `Apps/Logic/Load.HC`; their 16-byte shingle Jaccard scores were 0.159–0.167, consistent with shared short launcher boilerplate. This bounded screen can miss copied fragments, within-split similarity, and lower-scoring overlap; the held-out set was historically reused and is not an untouched final test. See [corpus_near_duplicate_scan_2026-11-28](research/corpus_near_duplicate_scan_2026-11-28/report.md).

## Original TempleOS pilot candidate

A bounded candidate is five small kernel source files from the `final` release commit `c26482bb6ad3f80106d28504ec5db3c6a360732c` in the `cia-foundation/TempleOS` archive. Together they cover data types, date and time routines, mathematics, and utilities. Their raw GitHub file sizes total 30,121 bytes. Per-file URLs and SHA-256 hashes are recorded in `DATASET_MANIFEST.json`.

The TempleOS website states public-domain status, and the source credits identify exceptions. The five candidate filenames do not appear among the specific exceptions listed in that credits document. This is a small candidate-screening result, not final redistribution clearance.

The five files are now present under `datasets/candidates/templeos-v5.03-kernel-pilot/`. They were extracted from the local `templeos/iso/TempleOS_v5-03.ISO` image using the pinned release's `Linux/TOSZ.CPP` utility without its optional ASCII conversion. The local ISO is 17,346,560 bytes; its MD5 matches the official TempleOS download index's `TOS_Distro.ISO` checksum. All five extracted lengths and SHA-256 values match the pinned GitHub revision recorded in `DATASET_MANIFEST.json`. See `research/templeos_iso_pilot_extraction_2026-11-28.md` for the exact ISO identity, RedSea entries, tool build, and per-file verification.

Local byte and hash provenance is verified, but this does not establish complete source lineage or redistribution rights. No model was trained on these files, and `redistribution_cleared` remains false. Do not train or release from this candidate until the source contents and credited exceptions receive a file-level review and the intended use is cleared.

The same 2026-11-28 audit independently recomputed all five local pilot file hashes against `DATASET_MANIFEST.json`. They remain pending full lineage and use-specific rights review; the checksum match is not a license determination.

## TERI corpus governance

New data must retain source URL or repository and commit, author, license, raw-file hash, transformations, split, and token counts. Exact and near-duplicate checks must run before final evaluation data is frozen. See `DATASET_MANIFEST.json` for the recorded baseline and current corpus status.
