# TERI clean-room v2 continuation candidate

**Date:** 2026-11-29  
**Status:** Bounded local experiment completed; candidate not qualified or promoted

## Lineage and scope

- Resumed `experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt` at step 1,000. It is the public clean-room v2 checkpoint; its SHA-256 before and after the run was `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`.
- Used only the existing synthetic v2 training and validation records. The rights-cleared CC0 source manifest SHA-256 is `B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B`.
- Historical TERRY weights, data, and optimizer state were not loaded. The preserved historical checkpoint SHA-256 remained `CC6FEB44131FD265A7A0BC12217827A4876D2C5E3557160CF7CC7D9F8EFF4591`.
- Device was CPU, one thread, PyTorch `2.7.1+cpu`; CUDA was unavailable. No paid compute was used.
- The experiment does not change TERI's scope: free, open TempleOS/HolyC/DolDoc research, not intended to compete with or substitute for other AI models or services.

## Configuration and command

The separate `config.json` resumed the original optimizer/RNG state for 100 updates, preserving the original model dimensions (172,544 parameters), batch size 16, context 64, and cosine schedule. The global schedule had already reached its 0.0002 minimum learning rate at step 1,000; it remained at that minimum through step 1,100. Output was a new checkpoint path. The configuration, training log and checkpoint were not written over existing files.

```powershell
.venv\Scripts\python.exe tools\teri_training.py --config experiments\cleanroom-v2-continued-2026-11-29\config.json
```

The only official checkpoint/evaluation data opened by the trainer were the train and validation records. The trainer's returned manifest summary lists hashes for final-evaluation records, but its loader deliberately does not read their file contents. The previously used official final-evaluation set was not used for this continuation or its evaluation.

## Results

- Completed at global step 1,100 and 1,126,400 cumulative input-token positions.
- Last training loss: `1.490111`; last validation loss: `1.821350`.
- Training elapsed time: `2.943` seconds, excluding environment setup and evaluation.
- Candidate checkpoint SHA-256: `A96F831BE6BEAF79E2CF31DAB9188582D002D27CF69F2D1F859698B1A630FBD3`.
- No model export was created and no public release was changed.

## Fresh evaluation

Before training, I authored five small ASCII evaluation files with 30 intended examples across general language, arithmetic, Python, HolyC, and DolDoc. Their hashes are recorded in `evaluation-before.json` and `evaluation-after.json`. They are project-authored experimental probes, not a curated or independently reviewed benchmark. The scoring script treats each non-empty line as its own sequence; multi-line snippets therefore become multiple scored segments. It scores next-byte negative log-likelihood with a 64-byte maximum context and does not score line separators.

| Domain | Targets (bytes) | Step 1,000 NLL | Step 1,100 NLL |
| --- | ---: | ---: | ---: |
| General language | 576 | 2.955071 | 2.987870 |
| Mathematics | 438 | 2.904301 | 2.941437 |
| Python | 440 | 2.979617 | 3.045251 |
| HolyC | 254 | 4.131392 | 4.187117 |
| DolDoc | 218 | 3.561691 | 3.614399 |
| **Overall** | **1,926** | **3.172928** | **3.219491** |

Higher NLL is worse. The aggregate rose by about 1.47%; every domain also rose. This tiny, self-authored byte-prediction probe supplies negative evidence for this particular continuation, not a semantic capability judgment. Training/validation loss alone does not establish quality. Do not promote this candidate based on these results.

## Reproduction and retained evidence

Runtime setup required an isolated local `.venv` because no available Python environment had PyTorch. PyTorch 2.7.1 CPU was installed from the official CPU wheel index; it is ignored by Git. A non-blocking warning noted that NumPy was absent; this trainer/evaluator run did not require NumPy.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt
.venv\Scripts\python.exe experiments\cleanroom-v2-continued-2026-11-29\evaluate_fresh.py experiments\cleanroom-v2-2026-11-28\checkpoint-1000.pt
.venv\Scripts\python.exe tools\teri_training.py --config experiments\cleanroom-v2-continued-2026-11-29\config.json
.venv\Scripts\python.exe experiments\cleanroom-v2-continued-2026-11-29\evaluate_fresh.py experiments\cleanroom-v2-continued-2026-11-29\checkpoint-1100.pt
```

Retained files in this experiment directory include the config, generator for the fresh probe, five evaluation inputs, evaluator, baseline/post-run scores, training output, metrics, and this report. The generated `.pt` is ignored by Git. An independent Luna review reproduced every baseline/candidate domain score and confirmed the recorded lineage and limitations; see [INDEPENDENT_REVIEW.md](INDEPENDENT_REVIEW.md). No historical checkpoint was used for training, and the public step-1,000 release was not modified.
