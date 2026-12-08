# Historical TERRY same-split comparison — follow-up

- **Campaign:** `TERI-HISTORICAL-TERRY-VALIDATION-COMPARISON-RETRY-20261203`
- **Status:** Complete same-split host validation diagnostic.

## Method

After the first buffered PyTorch probe produced no output, an unbuffered probe showed Python 3.11.9 and PyTorch 2.7.1+cpu ready in 26.6 seconds. The retry loaded only the verified CPython train and validation payloads through the existing hash-checking development loader; the validation payload was scored and the final-evaluation payload was never opened.

The historical TERRY v0.0.3 checkpoint was loaded with `weights_only=True` after its SHA-256 matched the preserved identity `CC6FEB44131FD265A7A0BC12217827A4876D2C5E3557160CF7CC7D9F8EFF4591`. Its architecture was instantiated from the historical source definition up to, but not including, the corpus loader. The three Transformer and three diagonal-low-rank checkpoints were each cold-loaded into their declared versioned architecture and scored over the same 64-byte context windows with the same byte token IDs and summed cross-entropy normalization. Each candidate score matched its training-run validation result within `1e-10`.

## Results

| Model | Parameters | Validation NLL on CPython split |
|---|---:|---:|
| Historical TERRY v0.0.3 | 172,544 | 2.984283 |
| Transformer control, mean of 3 seeds | 173,824 | 2.920437 |
| Diagonal-low-rank recurrence, mean of 3 seeds | 170,512 | 2.851695 |

The three structured-seed NLL values were `2.862202`, `2.864497`, and `2.828386`; each was below the historical checkpoint's `2.984283` on this split. The structured mean was `0.132588` nats lower than TERRY and `0.068742` nats lower than the three-seed Transformer mean.

## Interpretation and limits

This is a same-split, cross-corpus host loss diagnostic. TERRY v0.0.3 used a different historical training corpus and recipe whose provenance remains unresolved; the new checkpoints used the reviewed CPython development split. The structured candidate was also selected after an earlier screen on the reused validation split. These results provide neither independent confirmation nor a controlled training comparison, broad capability evidence, or evidence of HolyC/DolDoc competence.

The run made no model updates and did not load the final-evaluation payload. It establishes no Aiwnios or original TempleOS execution for these architecture checkpoints. Historical weights remain local research evidence under their separate distribution-rights review.

Exact split hashes, checkpoint hashes, scored token counts, and limitations are recorded in `CURRENT_RESULT.json`; the command and comparison implementation are in `compare_followup.py`.
