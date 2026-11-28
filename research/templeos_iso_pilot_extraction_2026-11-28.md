# TempleOS kernel pilot: local ISO extraction record

**Date:** 2026-11-28  
**Scope:** Read-only inspection of the supplied TempleOS ISO and extraction of the five already-pinned kernel files. No training, publication, or new rights clearance was performed during this extraction task.

## ISO identity and filesystem

Input: `templeos/iso/TempleOS_v5-03.ISO`  
Length: 17,346,560 bytes  
SHA-256: `3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b`  
MD5: `bc0a9310776e536ad52c68df558cfdc1`

The TempleOS download index lists a 17,346,560-byte `TOS_Distro.ISO`, and the official `md5sums.txt` lists the same MD5. This establishes a byte-level match to that official download entry. [TempleOS downloads index](https://www.templeos.org/Downloads/), [official MD5 list](https://www.templeos.org/Downloads/md5sums.txt)

This image uses TempleOS RedSea rather than a populated ISO9660 filesystem. A read-only scan found the RedSea boot marker at 512-byte sector 88, root cluster 98, and the `Kernel` directory at cluster 29268. A focused parser read the 64-byte RedSea directory records and copied only the five requested compressed members by their sector offset and recorded length. No other ISO payloads were copied.

## Extraction and verification

Each `.HC.Z` member was decompressed with the `TOSZ.CPP` source at the pinned TempleOS `final` commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`. The source SHA-256 was `719054ff8e28bbbcfd82c339b0c92da3f10a45fab7bfb3052cf73dabe9fd79608`. It was compiled with the local MSYS2 MinGW-w64 G++ 16.2.0 using `g++ -include string.h -w -O2 TOSZ.CPP -o TOSZ.exe -lm`. The utility's optional `-ascii` conversion was not used. The source is available at [pinned Linux/TOSZ.CPP](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Linux/TOSZ.CPP).

Only these five uncompressed source files were copied to `datasets/candidates/templeos-v5.03-kernel-pilot/`. Each file was checked after copying against the expected byte length and SHA-256 already pinned from the GitHub revision:

| ISO member | 512-byte sector | Compressed bytes | Extracted bytes | SHA-256 | Result |
| --- | ---: | ---: | ---: | --- | --- |
| `Kernel/KDataTypes.HC.Z` | 29533 | 2,515 | 5,693 | `a88b8218e220a3f2c19cab276a75d22db209c861a51c3645c6ef5359ffe27c80` | Match |
| `Kernel/KDate.HC.Z` | 29538 | 2,080 | 3,943 | `6271be9167b30d2fc96ed011ed20c2bb16a3c2918c0a27ac4035d9b9ac0edbf8` | Match |
| `Kernel/KMathA.HC.Z` | 29609 | 2,995 | 10,729 | `0d123c8ab3ad60be4d6c8b7a56a14ee7bd86f9f449c42dde01710f145d0560ab` | Match |
| `Kernel/KMathB.HC.Z` | 29615 | 1,541 | 3,078 | `c7614bd3b5d0d479f38de1ef2a7bef9551c8e716a3fa58b6e8a94b86633da094` | Match |
| `Kernel/KUtils.HC.Z` | 29655 | 2,260 | 6,678 | `0372304b077110f40b13883af21aa5365b57ddfcb8572e0f75cb40af5a65131a` | Match |
| **Total** |  | **11,391** | **30,121** |  | **5/5 exact matches** |

The copied directory contains five `.HC` files totaling 30,121 bytes. The ISO SHA-256 and MD5 were recomputed after extraction and remained unchanged. `bsdtar` 3.8.11 returned no members, and a read-only Windows disk-image mount exposed no volume; these tools did not support RedSea. An exploratory in-memory decoder also failed its dictionary-eviction check and was discarded. None of its output was used. The pinned `TOSZ` utility completed all five decompressions. Its cleanup shell command reported that `rm` was unavailable in PowerShell, leaving the input copies and outputs in the isolated temporary work directory; that directory was removed after verification.

## Coverage and limits

The pilot covers five files and four named areas: data types, date and time, mathematics, and utilities. It has exact local-to-pinned content verification and official-ISO checksum provenance. It does not establish full provenance for every line, an exhaustive review of credited third-party material, or redistribution permission. The five files were **not used for training**. `redistribution_cleared` remains **false**; treat this as a locally verified research candidate only.
