# Complete architecture-size screen comparison

**Campaign:** `TERI-ARCHITECTURE-BUDGET-V1-20261203`  
**Scope:** 12 recorded fresh-init runs; no checkpoint tensors or final-evaluation payloads opened during this analysis.

## By parameter size

| Parameters | Initial train loss (step 1) mean ± SD | Final train loss mean ± SD | Final validation loss mean ± SD (range) | Train drop / parameter | Train drop / trainer second | Mean checkpoint bytes | Trainer seconds (mean) | Positions / trainer second | Peak working set (coverage, range MiB) | Process wall measurements |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 172,544 | 4.8479 ± 0.0036 | 2.7973 ± 0.0430 | 2.8459 ± 0.0539 (2.8046–2.9068) | 1.188e-05 | 0.377 | 2,102,765 | 6.25 | 18,758 | 1/3, 276.9–276.9 MiB | 2/3 |
| 473,888 | 4.8587 ± 0.0155 | 2.6004 ± 0.0781 | 2.6788 ± 0.0492 (2.6484–2.7357) | 4.765e-06 | 0.215 | 5,718,893 | 10.50 | 9,761 | 3/3, 291.3–292.2 MiB | 3/3 |
| 1,518,944 | 4.8530 ± 0.0065 | 2.4265 ± 0.0784 | 2.5521 ± 0.0423 (2.5235–2.6007) | 1.597e-06 | 0.081 | 18,259,693 | 30.11 | 3,405 | 3/3, 326.9–327.8 MiB | 3/3 |
| 3,312,256 | 4.8581 ± 0.0019 | 2.3347 ± 0.0847 | 2.4934 ± 0.0420 (2.4593–2.5403) | 7.618e-07 | 0.039 | 39,779,437 | 64.69 | 1,584 | 3/3, 377.4–378.5 MiB | 3/3 |

## Matched-seed change versus 172,544 parameters

Negative validation change means the candidate's final validation loss was lower than the same-seed baseline.

- **473,888:** seed 20261203: val -0.1711, train -0.1827, trainer-time 1.08×, seed 20261204: val -0.1522, train -0.1691, trainer-time 2.42×, seed 20261205: val -0.1777, train -0.2387, trainer-time 2.26×.
- **1,518,944:** seed 20261203: val -0.3061, train -0.3486, trainer-time 3.05×, seed 20261204: val -0.2724, train -0.3517, trainer-time 6.49×, seed 20261205: val -0.3027, train -0.4120, trainer-time 7.02×.
- **3,312,256:** seed 20261203: val -0.3665, train -0.4245, trainer-time 6.66×, seed 20261204: val -0.3239, train -0.4559, trainer-time 14.77×, seed 20261205: val -0.3669, train -0.5074, trainer-time 14.04×.

## Missing fields and interpretation

- The first logged training loss is step 1, not an initial pre-training evaluation. No separate initial evaluation was recorded.
- `elapsed_seconds` is trainer wall-clock time. Per-process CPU seconds were not captured, so loss-drop per trainer second is a CPU-only, single-thread proxy rather than measured CPU time.
- Process wall time exists for 11/12 runs. The 172,544-parameter recovery run lacks wall time; its second run lacks peak working set. Peak working set exists for 10/12 runs. Only one process exit code is available; the other 11 trainer results report completion and their files match recorded SHA-256 values.
- All larger models had lower step-100 validation loss than their same-seed baseline on this development slice. The mean change is descriptive; its costs scale substantially. The 3.31M model uses about 19.2× the parameters and 10.4× the mean trainer time of the 172K model for a 12.4% lower mean validation loss. This does not establish capability or a model winner.
- The screen trained on the AI-assisted synthetic v2 development slice. User intent is now clarified as TempleOS-specific and non-substitutive, but the applicable account terms and corpus provenance still require independent confirmation before extending or distributing this lineage.

Per-run fields are in `comparison.csv`; all source values and integrity boundaries are in `comparison.json`.
