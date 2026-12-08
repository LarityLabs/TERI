# Historical corpus cross-split byte-similarity scan

**Date:** 2026-11-28  
**Workspace:** repository root only  
**Scope:** Exhaustive raw-byte similarity screening between the 508 manifest-listed training files and 50 manifest-listed held-out files reconstructed in memory from `baseline/Aiwnios-main.zip`. No archive member was extracted to disk, and no archive, manifest, source file, shared status document, or checkpoint was modified. No training was run.

## Result

- Confirmed all **558/558** manifest paths exist in the archive and match their recorded raw SHA-256 and byte length before scoring.
- Scored all **25,400** train-to-held-out pairs using normalized Indel similarity over the raw bytes; the reporting threshold was **0.80 inclusive**.
- Found **4 cross-split high-similarity candidate pairs** at or above threshold, all with the held-out file `Aiwnios-main/Apps/Logic/Load.HC`. The four training files are `Apps/KeepAway/Load.HC` (0.85507246), `Apps/Strut/Load.HC` (0.87407407), `Apps/Titanium/Load.HC` (0.86956522), and `Apps/Vocabulary/Load.HC` (0.87769784).
- No exact cross-split byte duplicates were found (none of the reported SHA-256 values match).
- Independently reread each candidate's original member bytes from the archive. The separate normalized Levenshtein similarity scores were 0.816901, 0.852941, 0.830986, and 0.833333, respectively. A separate 16-byte-shingle Jaccard calculation on those same bytes yielded 0.161290, 0.166667, 0.161290, and 0.159574. Direct byte inspection shows these are short launcher templates with shared structure (`#help_index`, `Cd(__DIR__)`, `#include`, closing `#help_index`) and differing help categories / included program names. They are near-duplicate template candidates; the overlap is not evidence that the held-out program implementation was copied into training.

The candidate list and per-pair hashes, sizes, scores, and independent shingle checks are in [high_similarity_pairs.csv](high_similarity_pairs.csv). The reproducible scanner is [scan.py](scan.py).

## Algorithm and limits

1. Load the historical split records from `baseline/TERRY-v003/manifest.json`; read each named member directly from the ZIP in memory. Abort if a member's byte length or SHA-256 differs from the manifest.
2. Compare every manifest `train` member with every `test` member. `rapidfuzz.fuzz.ratio` scores the original byte sequences using normalized Indel similarity (`2 * LCS / (len(a) + len(b))`, on a 0–100 scale); report scores >= 80. No text decoding, case folding, whitespace removal, tokenization, or source normalization is applied. No pair was skipped.
3. For each reported pair, independently compute normalized Levenshtein similarity and Jaccard similarity over the sets of distinct contiguous 16-byte shingles, using the original ZIP bytes. These secondary metrics are validation context, not additional reporting gates.

This is a bounded, exhaustive cross-split screen for whole-file raw-byte similarity at the stated metric and threshold. The normalized sequence score may be elevated by short boilerplate, as these four examples demonstrate; the shingle score helps show that substantial shared local material is limited. This method can miss copied fragments in larger files, semantically equivalent code with different bytes, similarities below 0.80, and within-training or within-held-out pairs. It does not establish that the held-out set was untouched, that evaluation was independent, or that any material is rights-cleared. The existing audit records the held-out split was reused historically.

The preserved archive is `baseline/Aiwnios-main.zip`, SHA-256 `cd7def3296819e49c5e013a83342de7aa04e664ac1f54837a24d93d6ab3d2181`; its exact upstream commit/version is not recorded. The split source manifest SHA-256 is `d20277852576bacad2892e3f4e4b9e34b1824dc125a25a87afebd1f64a0c60d5`. The scanner SHA-256 is `66036b2ec3c39aae5af85c615e8abb1ab3952a5b23de86506d48d0cdf62654b8`. Findings therefore describe only these preserved bytes and this recorded split, not an identified upstream release or other Aiwnios revisions.

## Reproduction record

From the repository root, run:

```powershell
python research\corpus_near_duplicate_scan_2026-11-28\scan.py
```

Recorded runtime environment: Windows x64, Python 3.13.5 (Anaconda build), RapidFuzz 3.14.6. The scan completed in approximately 80 seconds in this environment. It prints the resolved input paths, archive and manifest hashes, version, dimensions, threshold, and findings, and rewrites only `high_similarity_pairs.csv` under this report directory. The bundled script uses only the standard library plus RapidFuzz; reproduce with the recorded version for matching scores.
