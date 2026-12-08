# ADR-0002: Keep diagonal-low-rank candidate unpromoted

- **Date:** 2026-12-03
- **Status:** Accepted
- **Scope:** Host-side architecture research in `.`

## Context

A three-seed, 100-update robustness follow-up compared `diagonal_lowrank_recurrence_v1` and the `transformer_causal_v1` control from fresh random initialization. Both used the same rights-reviewed CPython train/validation manifest, 102,400 positions per run, AdamW, and family configurations near the 172,544 parameter target. The final-evaluation payload remained unopened. The structured candidate had first been selected from an earlier screen using the same validation split.

The structured candidate achieved mean validation NLL `2.851695` (sample SD `0.020219`) versus Transformer `2.920437` (`0.022688`), with three paired seed wins and a `0.977606` median checkpoint-size ratio. Its median training-time ratio was `3.290528`, above the predeclared `1.25` maximum.

## Decision

Do not promote diagonal-low-rank recurrence. Keep its checkpoints as local experimental evidence, preserve architecture-1 as the established control, and retain the validation-selection bias in all summaries. The lower short-run NLL does not offset the measured training-time gate failure for this research stage.

## Consequences

- Do not export or distribute these experimental checkpoints based on this screen.
- Investigate the recurrent implementation's measured training cost and compare it on a new task or independent split before another promotion review.
- Keep training recipe, dataset, and checkpoint-rights reviews separate from the NLL result.
- Treat the historical TERRY same-split NLL as a cross-corpus host diagnostic only; historical training data provenance remains unresolved.
- No original TempleOS inference or native training claim follows from these host runs.

## Evidence

- `experiments/architecture-confirmation-v1-2026-12-03/REPORT.md`
- `experiments/architecture-confirmation-v1-2026-12-03/results.json`
- `experiments/historical-checkpoint-validation-comparison-2026-12-03/FOLLOWUP_REPORT.md`
- `experiments/historical-checkpoint-validation-comparison-2026-12-03/CURRENT_RESULT.json`
