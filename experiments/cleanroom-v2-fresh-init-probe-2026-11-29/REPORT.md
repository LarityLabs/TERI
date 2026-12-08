# Clean-room fresh-init training probe

**Date:** 2026-11-29  
**Status:** completed, local experimental checkpoint; not promoted or published  
**Project scope:** TERI is a free, open TempleOS/HolyC/DolDoc research project and is not intended to compete with any other AI model or service.

## Question and result

Can the existing TERI trainer make a short, genuinely fresh-initialized training run on the rights-reviewed clean-room synthetic corpus while preserving the final evaluation split? Yes. This was a 100-update mechanics probe, not a capability qualification.

The trainer completed 100 updates and saved a resumable checkpoint. The final recorded mini-batch training loss was **2.798311**. Validation loss, evaluated on eight batches, fell across the recorded checkpoints: **3.354910** at step 25, **3.025444** at step 50, **2.896461** at step 75, and **2.857959** at step 100. These are results on a small, templated synthetic corpus and do not establish language quality or HolyC/DolDoc competence.

## Data provenance and split handling

- Dataset: `cleanroom-teri-synthetic-v2`; the corpus is AI-assisted deterministic synthetic data with no external training payload, dedicated under CC0 1.0 only to the extent of rights held by Larity Labs. The notice makes no exclusive copyright claim and does not license model artifacts or TERI software. See `research/cleanroom-synthetic-slice-v2-2026-11-28/LICENSE-DATA.md`.
- Corpus manifest SHA-256: `0DA228C512AB63AC798ABC8721998EE16D844E9E74959D9175DDE13FAA91C5F6`.
- Training manifest SHA-256: `B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B`.
- Generator SHA-256: `D313419D4DFA67A6FA38E2E889FF159A8623515F4A3B78F14AB0048C3E81310D`.
- Split: 600 training records, 200 validation records, 200 final-evaluation records; five domains and family-disjoint splits, as declared by the manifest.
- The trainer loaded and hash-checked the five training and five validation files. Its `load_dataset` implementation records each final-evaluation path and expected hash from manifest metadata but skips reading those file bytes. Final-evaluation files were not used for updates or validation.

Training and validation file SHA-256 values are recorded in `run-result.json` under `runtime.dataset_files`. Final-evaluation file digest values (metadata only) were:

- `training_data/final_eval_general_language.txt` — `6E586E9885BA5EAD7070CBC75E5FBBE69B2108A0E63FC4F3D24090F1CA166DDB`
- `training_data/final_eval_mathematics.txt` — `37C68822AAB12A74F7BABBB87042C156C4022A94E7217AD97DDA09418EE4FF24`
- `training_data/final_eval_programming.txt` — `399522B29610D7DB0A91B165B8287D537A4784072BF57A1D14967012F207FAC7`
- `training_data/final_eval_holyc.txt` — `CC74676AC22DB2E3BB9AB17C3DBA8E610C78F9DBA8D7CE6DA7E9C9C3B38B4A7F`
- `training_data/final_eval_doldoc.txt` — `3D0D51523DF62275A88B2B2B6BA76A0B16F718F5B7A87C093D5631DEF1F80BA3`

Training file hashes (independently checked by the trainer):
- `training_data/train_general_language.txt` — `1591baf5d0239f4b8017b1c5ae48efe6d6138a8bfdf73d1066b7dfb63cc584dc`
- `training_data/train_mathematics.txt` — `1219cface7b114db72bba54e10b5a63c912083351a459f33d6df567b54716569`
- `training_data/train_programming.txt` — `b0a384b3efd958718c6882368bf60ff69c88e2c61b3e694432855a15294fbce7`
- `training_data/train_holyc.txt` — `3b07ced6794624eb90e36b82d93691af1a0911db9c74c6faaadd627498f81868`
- `training_data/train_doldoc.txt` — `ea7443125941e996354bb5ca5d0633428fee28ded9b5b61c95dd3b41fb6fd08c`

Validation file hashes (independently checked by the trainer):
- `training_data/validation_general_language.txt` — `a5333ae9b1e765017e00e7d76f51ebfb65b989a09fff73ba889ec2624c158af5`
- `training_data/validation_mathematics.txt` — `e3b35b2dcf3fa4dce2a023056c4a510c9e06bd133478156199ba1ac89cff8b25`
- `training_data/validation_programming.txt` — `9d6d01b6df96a1eb3bb315e9adf924b93a8175bc1c886109b03fb921695f824b`
- `training_data/validation_holyc.txt` — `c3dc392ff3dacaec4a0e28622c3f01ee7151e9bce55029cd2e2939cbcb804896`
- `training_data/validation_doldoc.txt` — `53c8300496eb4b131f780ce38e1a618884b4e23bfed68b8d830ae82c2a9f55b2`

## Training configuration and lineage

- Architecture 1, vocabulary 128, embedding 128, context 64, feed-forward width 256; **172,544 parameters**.
- Initialization: fresh random initialization with seed `20261129`; `starting_step` is 0 and `resume_checkpoint` is unset. No historical TERRY checkpoint, optimizer state, or prior TERI checkpoint was loaded.
- 100 AdamW updates, batch size 16, 102,400 training token positions; trainer loop elapsed 2.662 seconds. Cosine learning-rate schedule (`0.0015` maximum, `0.0002` minimum), 4 warmup steps, one CPU thread.
- Runtime: Python 3.13 environment `.venv`; PyTorch `2.7.1+cpu`; `cuda_available=false`. No paid compute or external services were used.
- Exact command from `._training.py --config experiments\cleanroom-v2-fresh-init-probe-2026-11-29\config.json`.

## Artifacts and rights status

- Checkpoint: `checkpoint-step-100.pt`, SHA-256 `0EE526656EB946E1A3C54CD1996B70972ED005797B94CC3F320C1D56A80A4F0A`.
- Checkpoint payload inspection confirmed step 100, 172,544 parameters, seed 20261129, and matching training-manifest hash.
- Config, raw metrics, complete trainer result, and their SHA-256 values are listed in `SHA256SUMS.txt`. The trainer and model-format source hashes are included there too.
- This checkpoint is an unpromoted local experiment. No TERIModel export or public package was prepared. The dataset terms do not themselves assign a license to this checkpoint; no separate artifact-level rights review was performed for this specific output.

## Limits

- Only 100 updates and one seed were run; validation samples were eight batches at each logged step.
- No final-evaluation file contents were read, no generation or task evaluation was performed, and no independent TempleOS or Aiwnios inference was attempted.
- Falling training and validation losses on this synthetic corpus demonstrate a bounded trainer run only. They are not a general intelligence, usefulness, programming, or model-quality claim.
- The original TempleOS inference acceptance sequence remains a separate, unpassed gate.

