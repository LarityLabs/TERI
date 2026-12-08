# Training

## Reproducible local CPU environment

The tested Python tooling environment uses Python 3.11, PyTorch 2.7.1 CPU, and NumPy 2.2.6. From the canonical repository root, create an isolated environment and install the pinned packages with:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

NumPy is required by the TERIModel packer for explicit little-endian tensor serialization. The packages run locally; training and inference do not require a hosted service or account. For source and notices, see `LICENSES.md`.

## Historical run

The v0.0.3 script uses PyTorch, CPU execution, `torch.manual_seed(77)`, AdamW, batch size 16, and 1,000 optimizer updates. Its model starts with random parameters when no checkpoint exists. The included checkpoint contains model weights, optimizer state, step count, history, and CPU RNG state.

The script processes 1,024,000 input token positions by the recorded step count. It samples source-file windows and repeatedly evaluates the same held-out split. The held-out split therefore serves as validation evidence, not an untouched final test set.

## Reproduction status

The frozen checkpoint loads with Python 3.13.5 / PyTorch 2.7.1+cpu and reports 172,544 parameters at step 1,000. A 100-step continuation ran from the separate `experiments/m0-reproduction/TERRY-v003/` copy using `python train.py 100`; it reached step 1,100 with train loss 2.054971 and recorded held-out loss 2.309574. The experiment checkpoint is SHA-256 `284E9BF4152D76E0EBA8F5D0A9141BB2A7667BDE9ECA540DD605ED8C60CF2908`; the frozen baseline checkpoint remains unchanged.

This continuation is a resume smoke, not a fresh random-initialization reproduction or an independent capability result. The historical held-out split was repeatedly monitored, so it is not an untouched final test set. Keep all training runs outside `baseline/`.

## TERI training

`tools/teri_training.py` is a configuration-driven CPU-first trainer for TERIModel architecture 1 and tokenizer code 1. It initializes new models from random parameters, uses AdamW, supports constant or cosine learning-rate schedules with warmup and a minimum rate, clips gradients, evaluates validation batches at configured intervals, and writes atomic checkpoints.

Dataset manifests use schema version 1. Each train and validation record must include a relative file path, source URL, author, license, SHA-256, and `rights_review: "cleared_for_training"`. Files are restricted to the manifest directory, hashes are checked before tokenization, exact duplicate contents across train/validation are rejected, and the total in-memory train/validation byte limit is 128 MiB. `final_eval` records are metadata-only: the training process does not open their files, and the manifest's declared hashes must not overlap train/validation hashes. This keeps final evaluation separate, but the final split still requires a properly curated manifest.

Current architecture limits are vocabulary 1,024, embedding 512, context 256, feed-forward width 2,048, and 50 million parameters. The trainer currently supports only the single-layer architecture and ASCII-128 tokenizer. Checkpoints include model and optimizer state, step/history, CPU and available CUDA RNG state, batch-sampling RNG state, training configuration, tokenizer, dimensions, and dataset-manifest hash. Resume requires the same manifest hash and architecture; legacy checkpoints require the explicit `allow_legacy_resume` setting. Outputs refuse to overwrite input files or an existing checkpoint unless resuming into that checkpoint.

An explicit `dataset_transition` configuration object provides a provenance-bound exception for continuing a parent checkpoint on a different rights-reviewed train/validation manifest. It requires the parent checkpoint SHA-256, a project-relative parent manifest path and exact byte hash, the non-empty transition rationale and project-relative evidence path, and a new child checkpoint path. The trainer verifies the parent checkpoint's embedded manifest hash before loading model or optimizer state, then records parent/child paths and hashes in the child checkpoint while preserving the inherited history, optimizer, and RNG state. Paths that escape `.`, stale hashes, malformed declarations, and in-place output are rejected. This is an auditable lineage transition only; it does not qualify model quality, TempleOS/HolyC/DolDoc capability, or distribution rights. The default same-manifest guard remains unchanged, and `final_eval` payloads remain unread by the trainer.

Focused verification uses only temporary tiny fixtures (never historical or public checkpoints):

```powershell
python -m unittest tests.test_teri_training -v
python -m unittest tests.test_teri_training tests.test_teri_model -v
```

These checks validate fixture-generated SHA-256 bindings and rejection cases; they do not run TERI training on a real model or establish a model-quality or rights result.

The selected device may be `cpu`, `cuda`, or `auto`. The current environment has PyTorch 2.7.1+cpu and no CUDA/ROCm device. The GPU route is therefore not verified. Mixed precision, tokenizer training, fine-tuning across dataset-manifest changes, and native HolyC training are not implemented by this trainer.

### Reproducible synthetic mechanics smoke

The local `TERI-M1-TRAINING-SMOKE-20261128` run used only deterministic synthetic ASCII bytes generated by `evaluation/create_training_smoke_fixture.py`; it is not a language corpus. A random-init run completed 8 steps and resumed to step 10, processing 320 input-token positions with 2,772 parameters on CPU. The final train loss was `4.735249` and the fixed validation loss was `4.774086`; these values validate the run record and do not establish useful model behavior. Export to TERIModel v1 FP32 passed header, dimensions, parameter count, checksum, and exact checkpoint-payload verification. The unit suite also confirms a 2-step checkpoint plus 1-step resume produces bit-identical weights to an uninterrupted 3-step run with the same seed and manifest. See `experiments/training-smoke/` and its entry in `EXPERIMENT_REGISTRY.json`.

Reproduce from the repository root in a fresh destination directory (the fixture generator refuses to overwrite a non-empty directory):

```powershell
python evaluation\create_training_smoke_fixture.py
python tools\teri_training.py --config experiments\training-smoke\config.json
python tools\teri_training.py --config experiments\training-smoke\resume-config.json
python tools\teri_model.py verify --model experiments\training-smoke\smoke.teri --checkpoint experiments\training-smoke\checkpoint-10.pt
python -m unittest discover -s tests -v
```

New training configurations, schedules, checkpoints, dataset versions, seeds, hardware, and resource use will be recorded under `experiments/`, `CHECKPOINT_REGISTRY.json`, and `EXPERIMENT_REGISTRY.json`. Training on real corpora remains gated on provenance and rights review. Cloud or billed compute requires a prior approved budget.

### Clean-room v2 experimental model

The historical clean-room v2 lineage used the 1,000-example synthetic corpus in `research/cleanroom-synthetic-slice-v2-2026-11-28/`. The model started from random initialization (seed `20261128`) and trained for 1,000 CPU updates without loading historical TERRY parameters, optimizer state, or corpus. It reached step 1,000 after 1,024,000 token positions; the recorded final train/validation losses were `1.876396` / `1.833109`. A separate run resumed its optimizer and RNG state from step 1,000 to step 1,001 successfully. The user clarified that current TERI work is TempleOS/HolyC-specific and not intended to substitute for OpenAI models or services. The generation-specific agreement and corpus provenance still need confirmation, so the corpus is quarantined from new training and corpus redistribution. Existing and derived model artifacts require separate rights review and are not classified as private by default. Original manifests remain unchanged to preserve completed-run hashes; `tools/teri_training.py` enforces the current-use hold. See `research/cleanroom-source-rights-current-2026-11-28/SCOPE_REASSESSMENT_2026-12-03.md`.

The exported FP32 TERIModel v1 passed the format and checkpoint-payload verifier and loaded through TempleLM's HolyC chat function under Aiwnios. The clean-room checkpoint scored `1.913579` nats per token on 56,130 positions in the synthetic final set; historical TERRY scored `3.256480` on the same strings, but it was loaded only by the post-training evaluator. This measures template fit only and establishes no broad model capability. A later original TempleOS v5.03 run verified model loading, one forward pass, bounded five-token generation, and byte decoding; native training and checkpoint persistence remain unverified. Training records, hashes, per-domain scores, runtime evidence, and the failed earlier TempleOS attempt are in `experiments/cleanroom-v2-2026-11-28/RESULTS.md` and `TEMPLEOS_COMPATIBILITY.md`.

The model export and resumable checkpoint are publicly downloadable from the [clean-room v2 release](https://github.com/LarityLabs/TERI/releases/tag/cleanroom-v2-2026-11-28). The release includes the synthetic data, manifest, tokenizer description, training configuration, local Python training/export tools, and checksums so users can inspect and continue training it without accounts, cloud services, or hosted inference.

The first 100-step continuation candidate resumed this checkpoint from step 1,000 to step 1,100 on the synthetic train/validation corpus as it was designated at the time. Training and validation loss fell, but fresh self-authored next-byte NLL worsened from `3.172928` to `3.219491` across all five domains. The candidate remains local and is not qualified or promoted. A Luna reviewer independently reproduced the scores and inspected the checkpoint/data boundaries. See `experiments/cleanroom-v2-continued-2026-11-29/RESULTS.md`, `INDEPENDENT_REVIEW.md`, and the current scope reassessment.

A separate eight-prompt quality probe used the released model through Aiwnios, not original TempleOS. All outputs met their 20-byte generation bound, but none passed its simple prompt-specific expected-property checks (0/14). This is narrow negative evidence, not a broad benchmark. Exact outputs and method: `experiments/cleanroom-generation-probe-20261129/REPORT.md`.

### CPython clean-room v1 experiment

A separate 1,000-update run started architecture 1/tokenizer 1 from random parameters (seed `20261129`) and used only the 224-record CPython train split for optimization and 31-record validation split for interval checks. The manifest pins CPython documentation v3.13.18 and selects Zero-Clause BSD for the extracted code examples; full retained RST files remain separately under PSF-2.0 documentation terms. The 22-record final set was not read by the trainer. The run processed 1,024,000 token positions, with final train/validation losses `1.629655` / `2.979885`; the minimum recorded validation loss was `2.745957` at step 300. The rising validation loss is a small-data overfit signal.

Post-training evaluation opened only the 390-byte final payload and scored 326 next-byte positions. Fresh CPython v1 scored `3.986385` nats/byte, clean-room v2 `5.263355`, and historical TERRY `4.076348`. The evaluator separately loads clean-room v2 and historical TERRY checkpoints for comparison; neither is used to initialize or update CPython v1. This tiny cross-family byte-prediction result is not semantic, programming, HolyC, or TempleOS evidence. The FP32 TERIModel export passed exact checkpoint-payload verification. Both model and checkpoint remain local pending a separate artifact-level rights review; input-record clearance is not a weight license. See `experiments/cleanroom-cpython-v1-2026-11-29/RESULTS.md` and `research/weight-rights-review-cpython-v1-2026-11-29/REVIEW.md`.

### First bounded HolyC learning calculation

`experiments/native-learning-single-neuron-2026-11-29/` contains a project-authored three-example linear-neuron fixture and one explicit SGD update in HolyC. Under Aiwnios, the loss, analytical gradients, and updated parameters matched an independent Python calculation within `3.34e-13`; central finite differences matched the hand-derived gradients within `1e-9`. This is one arithmetic learning step, not language-model training, and does not establish original TempleOS execution. The first setup attempt exited 3 with empty output because local Aiwnios runtime files were missing from the isolated run directory; that failed attempt is retained. See `REPORT.md` and `result.json` in the experiment folder.
