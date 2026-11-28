# Clean-room TERI v2 training run

This run uses only `cleanroom-teri-synthetic-v2` under the manifest at `research/cleanroom-synthetic-slice-v2-2026-11-28/training_manifest.json`. It starts from random initialization with seed `20261128`, without a resume checkpoint or historical TERRY weights. Architecture dimensions match the 172,544-parameter historical baseline for a bounded comparison.

The training manifest contains 600 training and 200 validation records across five domain files each. Five final-evaluation files are metadata-only to the trainer and are evaluated only after training. The historical TERRY checkpoint is a comparison-only input after the clean model is saved.

Run from the TERI repository root in an environment with PyTorch 2.7.1+cpu:

```powershell
python tools\teri_training.py --config experiments\cleanroom-v2-2026-11-28\config.json
python tools\teri_model.py pack --checkpoint experiments\cleanroom-v2-2026-11-28\checkpoint-1000.pt --output experiments\cleanroom-v2-2026-11-28\TERI-cleanroom-v2.teri --dtype fp32 --tokenizer-code 1
python tools\teri_model.py verify --model experiments\cleanroom-v2-2026-11-28\TERI-cleanroom-v2.teri --checkpoint experiments\cleanroom-v2-2026-11-28\checkpoint-1000.pt
python evaluation\compare_cleanroom_to_historical.py --manifest research\cleanroom-synthetic-slice-v2-2026-11-28\training_manifest.json --clean-checkpoint experiments\cleanroom-v2-2026-11-28\checkpoint-1000.pt --historical-checkpoint baseline\TERRY-v003\checkpoint.pt --output experiments\cleanroom-v2-2026-11-28\final-evaluation.json
```

The training, resume, export, final-evaluation, and Aiwnios chat-path results are complete and summarized in [RESULTS.md](RESULTS.md). The separate original TempleOS attempt used the preserved historical TERRY checkpoint, not the new clean-room weights, and failed before model loading; see [the bounded outcome](ORIGINAL_TEMPLEOS_FAILURE.md). Large generated files stay out of Git history and are distributed in the versioned model release. See [GOVERNANCE.md](../../GOVERNANCE.md), the dataset [root review](../../research/cleanroom-synthetic-slice-v2-2026-11-28/ROOT_REVIEW.md), and the public [clean-room v2 release](https://github.com/LarityLabs/TERI/releases/tag/cleanroom-v2-2026-11-28).
