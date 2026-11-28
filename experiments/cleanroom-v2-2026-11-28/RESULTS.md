# TERI clean-room v2 results

**Date:** 2026-11-28

**Status:** Experimental artifact released for open research use

**Project scope:** Free and open TempleOS/HolyC research; not intended to compete with or substitute for other AI models or services.

## Lineage and training

- Dataset: `cleanroom-teri-synthetic-v2`, 1,000 AI-assisted synthetic ASCII examples across general language, mathematics, Python, HolyC, and DolDoc.
- Split: 600 train / 200 validation / 200 final evaluation, assigned by disjoint template family.
- Dataset manifest SHA-256: `B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B`.
- Model: architecture 1, ASCII-128 tokenizer code 1, vocabulary 128, embedding 128, context 64, feed-forward 256; 172,544 parameters.
- Initialization: random parameters; no historical TERRY weights or optimizer state loaded.
- Training: 1,000 AdamW updates on CPU, seed `20261128`, PyTorch `2.7.1+cpu`, 1,024,000 input token positions; 54.97 seconds recorded.
- Final recorded losses: training `1.876396`, validation `1.833109`.
- Resumability: a separate one-update continuation loaded the step-1,000 checkpoint, started at step 1,000, completed step 1,001, and wrote a new checkpoint. The original step-1,000 checkpoint was not overwritten.

The declared random-init lineage is recorded in the checkpoint configuration and run record; it is not a cryptographic attestation of the training process.

## Artifacts and verification

- Pretrained TERIModel export: `TERI-cleanroom-v2.teri`, 690,256 bytes, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`.
- Resumable step-1,000 training checkpoint: 2,148,581 bytes, SHA-256 `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`.
- The model packer verified format, dimensions, parameter count, payload hash, and exact checkpoint payload match.
- The export loaded through the production HolyC model reader and `TempleLM` chat reply function under Aiwnios; a synthetic prompt generated the expected bounded number of bytes, and context/exit-command guards passed. This is Aiwnios-on-Windows evidence.
- Continued the original TempleOS v5.03 inference attempt using the preserved historical TERRY checkpoint; it failed before model loading. The guest reported `Undefined identifier at "::"` and `#UD Invalid Opcode`. This did not test the new clean-room weights; no original TempleOS token IDs, logits, or inference were verified. See the [bounded outcome](ORIGINAL_TEMPLEOS_FAILURE.md).

## Final evaluation

The evaluator opened only the five `final_eval` files and scored 56,130 next-token positions using context length 64 and the ASCII-128 tokenizer:

| Model | Mean NLL (nats/token) | Mean bits/token |
| --- | ---: | ---: |
| Clean-room TERI v2, step 1,000 | 1.913579 | 2.760711 |
| Historical TERRY, comparison only | 3.256480 | 4.698108 |

This is a bounded character-level fit result on a small, templated synthetic split. It is not an external benchmark and does not establish useful general language, reasoning, mathematics, programming, or TempleOS competence. The historical TERRY weights were used only by this post-training comparison and are not included in the release.

## Licensing and download

The released model export and resumable checkpoint are offered under Apache License 2.0 to the extent Larity Labs holds applicable rights; no exclusive copyright in AI-generated output is asserted. The synthetic training data are dedicated under CC0 1.0 to the extent of rights Larity Labs holds. Historical checkpoints, source corpora, TempleOS images, Aiwnios code, and unrelated third-party assets are not included in this model release.

Download the model and checkpoint from the [versioned GitHub release](https://github.com/LarityLabs/TERI/releases/tag/cleanroom-v2-2026-11-28). The downloadable ZIP is 2,771,733 bytes with SHA-256 `33924508B7958BCDB25E3636881872D5D7D1E74E4C0323A40FB4853695EEFE2B`; verify it against the attached sidecar, then verify every package file against `SHA256SUMS.txt`. The release includes the tokenizer and configuration, training data and manifests, Python trainer/export tools, HolyC inference/app sources, runtime tests, and a resume example.
