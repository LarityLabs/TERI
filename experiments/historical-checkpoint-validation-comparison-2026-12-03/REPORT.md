# Historical TERRY validation comparison attempt

- **Campaign:** Initial attempt `TERI-HISTORICAL-TERRY-VALIDATION-COMPARISON-ATTEMPT-20261203`
- **Status:** The initial attempt blocked without a score. A later bounded retry completed same-split host validation scoring; see `FOLLOWUP_REPORT.md` and `CURRENT_RESULT.json`.

## Attempt

The architecture-family campaign requested a direct comparison between a fresh-initialized candidate and the preserved historical TERRY checkpoint on the same CPython validation split. A bounded attempt called PyTorch `torch.load` on `baseline/TERRY-v003/checkpoint.pt` with `map_location="cpu"` and `weights_only=True`, solely to prepare the historical checkpoint as an evaluation comparator. It produced no output or completion within more than 60 seconds and was interrupted. The available evidence does not show whether the stall occurred during PyTorch import/startup or checkpoint deserialization.

No training or validation scoring completed; no validation payload was opened by this attempt, and no NLL was produced. The current sealed final-evaluation payload was not opened. The earlier historical TERRY score on a different final-evaluation set is not comparable to the architecture-family screen. The separate eight-checkpoint audit only verified raw sizes and SHA-256 values and did not load tensors.

## Next gate

The follow-up resolved the loader and scoring gate after an unbuffered probe showed PyTorch 2.7.1+cpu was importable. The new result uses the same validation bytes, tokenizer, context, and likelihood convention for historical TERRY and all six fresh-init architecture checkpoints. It remains a host-only diagnostic, not a controlled training comparison.

This report records a blocked attempt, not a result or evidence that the historical checkpoint is corrupt.
