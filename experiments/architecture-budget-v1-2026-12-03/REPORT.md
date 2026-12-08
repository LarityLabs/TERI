# Architecture 1 parameter and resource screen v1

**Date:** 2026-12-03  
**Campaign:** `TERI-ARCHITECTURE-BUDGET-V1-20261203`  
**Status:** 12/12 fresh-init runs completed; resource screen only.

## Question and method

This screen asks how the current architecture-1 trainer behaves across the supported parameter range under one matched, inexpensive budget. It does not compare architecture families. The experiment used four sizes, three independent random seeds per size, 100 updates per run, batch size 16, context 64, CPU with one thread, and 102,400 input-token positions per run. All runs used the development-only manifest `research/cleanroom-synthetic-slice-v2-2026-11-28/training-development-manifest.json` (SHA-256 `40BAE0A476E7C5624B55138A23F7AD6A71C0C0446D0EC6722FAD1FA0D081401E`). Its historical “root-approved” note is superseded for current use by the 2026-12-03 hold in `research/cleanroom-synthetic-slice-v2-2026-11-28/CURRENT_USE_HOLD.json`; this does not invalidate the completed runs as evidence.

Initialization was random for every run; none resumed a historical or clean-room checkpoint. The manifest contains five train and five validation payloads and no final-evaluation entries. All 12 trainer records show `starting_step=0` and `runtime.dataset_files.final_eval=[]`. No final-evaluation payload was opened and no final evaluator was invoked.

## Results

| Parameters | Seeds | Mean validation loss (range) | Mean trainer time | Median wall time | Peak working set coverage and maximum |
|---:|---:|---:|---:|---:|---:|
| 172,544 | 3 | 2.8459 (2.8046–2.9068) | 6.25 s | 14.93 s (2/3 measured) | 1/3 measured; 290.3 MB |
| 473,888 | 3 | 2.6788 (2.6484–2.7357) | 10.50 s | 21.83 s | 3/3 measured; 306.4 MB |
| 1,518,944 | 3 | 2.5521 (2.5235–2.6007) | 30.11 s | 40.29 s | 3/3 measured; 343.7 MB |
| 3,312,256 | 3 | 2.4934 (2.4593–2.5403) | 64.69 s | 76.11 s | 3/3 measured; 396.9 MB |

Trainer times are from the recorded trainer result. Wall time is process duration recorded by the PowerShell runner. The first 172,544-parameter run was recovered after an earlier summary-writer failure; its trainer output, metrics, and checkpoint are intact, but wall time and peak working set were not retained. The second run has wall time but no peak working set. Windows `Start-Process` did not return an exit code for 11 runs. Their trainer outputs report `completed`, and checkpoint and metrics hashes match the recorded files. All metrics logs contain 100 updates through step 100.

Across these short runs, each larger model had lower step-100 validation loss than its same-seed 172,544-parameter baseline. The 3,312,256-parameter model's mean was 12.4% lower, with about 19.2× the parameters and 10.4× the mean trainer time. That is a consistent short-run fit signal on this small synthetic development slice, not a task-capability result or a final model choice. The screen provides resource evidence for the current architecture, not evidence about alternative architectures or general TempleOS/HolyC/DolDoc capability.

## Integrity and runtime

- Checkpoint SHA-256 and metrics SHA-256 in `run-summary.json` match all 12 files on disk.
- Each `stdout.json` contains a completed trainer result (direct JSON for the first two runs; nested under `trainer_result` for the remaining ten).
- All 12 configurations match the prepared configuration hashes. The run summary records one process exit code as `0`; the other 11 are unavailable from Windows `Start-Process`.
- `COMPARISON.md`, `comparison.csv`, and `comparison.json` provide the requested per-run and per-size analysis: first/final logged train loss, validation-loss spread, checkpoint bytes, peak-memory coverage, trainer/process time, throughput, matched-seed differences, and loss-drop ratios. Process CPU seconds were not captured; the trainer-time ratio is labeled as a proxy, not CPU time.
- Host: Windows x64, Python 3.11.9, PyTorch 2.7.1+cpu, NumPy 2.2.6; CPU-only, one thread.
- No checkpoint was loaded for inference, exported, promoted, or published. This screen does not test HolyC execution, original TempleOS, or native inference.
- Architecture 1 supports dimensions up to the current implementation cap; the largest run had 3,312,256 parameters. The planned 5M and 15M targets remain unsupported without architecture/runtime changes.

## Reproduction

From the repository root, after the recorded configs and development manifest are present:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File experiments\architecture-budget-v1-2026-12-03\run_size_screen.ps1 -MaxRuns 12
```

Evidence is retained in `campaign.json`, the 12 per-run configs and run directories, and `run-summary.json`. The existing trainer, model, and TempleOS model implementation hashes recorded when the campaign was prepared are respectively `BEAAE9615F56D8B5FA225508112F361E76A83A1EA26BD89C10CD40C73B60A337`, `50AD62FCC857B4F65F95FF33A70F56F2E967BDC371F27255EAB3A04C3212008A`, and `68CC2BC3433ECDFD897B0A05755262581F56F849F4765BA2B7D4FE12F980D0ED`.

## Decision

Keep the 172K model as the established baseline. Retain these four sizes as resource-screen evidence; select no winner. The next useful step is a separately controlled structured-parameter pilot using a corpus whose rights and applicable terms have been cleared, recording training cost and held-out behavior without touching the sealed final-evaluation split.

## Corpus-scope status

The development manifest contains the AI-assisted synthetic v2 records. The user clarified on December 3 that TERI remains specialized to TempleOS/HolyC/DolDoc and is not intended to substitute for OpenAI models or services; comparative benchmarking against TempleOS-specific systems is in scope. That purpose does not itself establish corpus eligibility. Actual account terms, source provenance, and checkpoint distribution rights remain separate open checks. The parameter/resource measurements remain recorded, but this report does not authorize further use or distribution of these checkpoints. See `research/cleanroom-source-rights-current-2026-11-28/SCOPE_REASSESSMENT_2026-12-03.md`.
