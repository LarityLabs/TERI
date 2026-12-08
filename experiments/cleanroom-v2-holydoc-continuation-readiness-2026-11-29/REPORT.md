# Clean-room v2 continuation readiness audit

**Date:** 2026-11-29  
**Status:** training stopped before updates; checkpoint preserved  
**Scope:** assess whether the released step-1,000 clean-room v2 checkpoint can be continued using only the v2 HolyC/DolDoc tranche's train and validation splits.

## Data novelty audit

The released checkpoint's training manifest declares 600 train records in five domain files. All five files were SHA-256 checked against `research/cleanroom-synthetic-slice-v2-2026-11-28/training_manifest.json`. For the new tranche, only its 80 train and 20 validation records were parsed; `final_eval` record contents were skipped before JSON decoding. All 100 selected record hashes matched the corresponding entries in the tranche manifest. No final-evaluation content was loaded or evaluated.

The new generator is separately authored at `research/cleanroom-synthetic-holyc-dolldoc-2026-11-29/v2/generate_tranche.py`; its manifest declares original literals and deterministic rules only, no external source payload, and CC0 for rights Larity Labs holds. This is a separate source artifact from the generator used by the released model. Both are TERI synthetic material, however, so source-generator separation alone does not prove semantic novelty.

Against the released checkpoint's 600 training examples:

- Zero normalized full-record text duplicates were found among the new 80 train and 20 validation records.
- A bounded 16-character-shingle Jaccard screen found no pair at or above 0.40; the maximum was 0.092. Record wrappers and different prose reduce this score, so it should not be read as a proof of semantic independence.
- Direct HolyC code comparison found 20 of the 50 new non-final HolyC records (all 10 `add_pair` and all 10 `multiply_pair` training examples) have code bodies identical to released training examples after normalizing function names and positional parameter names. They restate the already-trained addition and multiplication templates with changed names/arguments.
- Exact family-name overlap also exists in training (`absolute_value`, `underlined_label`); the new validation split additionally repeats `clamp_value` and `inverted_status`. Other functions have close task-level analogues in the released corpus (for example `maximum_pair` / `choose_maximum`).

The tranche is newly generated and has no exact full-text duplication, but it is **not wholly novel relative to the released model's training concepts**. A continuation could still test adaptation to its different wording and examples, but the add/multiply code is repeated-template exposure, not held-out new competence.

## Resume binding blocker

The original checkpoint is `experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt` (SHA-256 `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`). Its recorded training dataset manifest hash is `B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B`.

A preflight input manifest was prepared from only the new tranche's train and validation records. Its SHA-256 is `482D40B66DB1C2FC89A56BBEE53C25EB312209CFD67517660F6841D241F874CF`; the new tranche's complete manifest is `7143C3CA2C10CE206C4E4AF15574BA64D2D42023670676FCFA4CD25730A1D6DF`. The released checkpoint is therefore bound to a different manifest.

`tools/teri_training.py` explicitly rejects this transition: `run_training` compares `checkpoint["dataset_manifest_sha256"]` with the current manifest hash and raises `TrainingError("resume checkpoint dataset manifest SHA-256 does not match this run")` on mismatch (lines 386–390). The trainer has no explicit dataset-transition policy that would preserve the old lineage and record a parent checkpoint plus new continuation data. Rewriting the saved hash would bypass the trainer's provenance guard, so no such edit was made.

A one-step preflight was attempted with `.venv\Scripts\python.exe tools\teri_training.py --config experiments\cleanroom-v2-holydoc-continuation-readiness-2026-11-29\preflight-config.json` using the new train/validation-only manifest and released checkpoint. The process produced no output within the 30-second command window and was stopped. The PowerShell pipeline then recorded `trainer_preflight_exit=-1` after termination; no Python exception text was captured, so this is not a trainer result. Neither the configured checkpoint output nor metrics log was created. Source inspection confirms the manifest mismatch guard occurs before the update loop. No training result is claimed.

## Recorded inputs

| Artifact | SHA-256 |
| --- | --- |
| Released step-1,000 checkpoint | `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93` |
| Released training manifest | `B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B` |
| Released source generator | `D313419D4DFA67A6FA38E2E889FF159A8623515F4A3B78F14AB0048C3E81310D` |
| New tranche manifest | `7143C3CA2C10CE206C4E4AF15574BA64D2D42023670676FCFA4CD25730A1D6DF` |
| New tranche generator | `FEDCF8D8BE9E7F89411A24732FB12624736EB68F4ACB58F6F752879B36EA586D` |
| Preflight train+validation manifest | `482D40B66DB1C2FC89A56BBEE53C25EB312209CFD67517660F6841D241F874CF` |
| Preflight train bytes (80 records) | `20FA50591E4EE84CB60A85A3534AE98E901D0C8FC3498351EFD248E711EA53C4` |
| Preflight validation bytes (20 records) | `3A5D1B7BA5CF6226197523CCFEC16E77804AD241795758760842ED6AC6C9A480` |
| Trainer source | `2F090868EBE0D6750B23141E4A77AF8744A4872CB3F33E071081EDB0BF9E5874` |

## Outcome and next safe step

No optimizer updates ran, no checkpoint was written, and the original released checkpoint was not modified. The prior independent fresh-init probe remains a separate experiment and was not used here.

To continue safely on a different dataset, TERI needs an explicit, reviewable dataset-transition resume mode that verifies the parent checkpoint's original manifest, records the child dataset manifest and split hashes, preserves the original checkpoint, and makes the transition visible in the resulting checkpoint history. Until that binding behavior exists and is independently checked, this trainer cannot safely resume the released checkpoint on the new tranche under its current guard.

## Post-review provenance enrichment (2026-11-29)

After this readiness snapshot, the v2 synthetic HolyC/DolDoc manifest workflow was strengthened to bind the preserved v1 Aiwnios parse-failure report, three failed family suites and logs, and the initial combined failed suite and log. The current complete v2 manifest SHA-256 is `7A4C9667E14423494901AC98A89CBABB179474E63BAA1B984B8A85F07F3425FC`; the manifest SHA-256 recorded at this preflight was `7143C3CA2C10CE206C4E4AF15574BA64D2D42023670676FCFA4CD25730A1D6DF`. The 120 v2 records and their JSONL SHA-256 (`9B98DAE8106F99836F1EB8341728B9CBBB9AB89252435A014157AD58304CF8B4`) are unchanged. The preflight train+validation manifest remains bound to its own recorded SHA-256 above. The focused verifier passed after the metadata enrichment; no training or final-evaluation payload access occurred.
