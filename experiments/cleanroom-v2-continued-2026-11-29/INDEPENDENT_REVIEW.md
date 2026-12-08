# Independent review: clean-room v2 continuation

Date: 2026-11-29  
Reviewer: Luna subagent, read-only review

## Lineage and data boundaries

The continuation configuration points to the public clean-room v2 step-1,000 checkpoint. Its recorded SHA-256, `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`, matches the checkpoint registry. Checkpoint metadata records step 1,000, 1,024,000 token positions, and the synthetic CC0 dataset manifest SHA-256 `B8773F476B8FD2796A8A78B23192E4EFC010684A487CE8E05E7A4DE4B81F642B`. The continued checkpoint records step 1,100 and 1,126,400 positions under the same manifest; SHA-256 `A96F831BE6BEAF79E2CF31DAB9188582D002D27CF69F2D1F859698B1A630FBD3`.

The trainer reads train and validation payloads. For `final_eval`, it records declared hashes from the manifest and continues before resolving or opening the payload paths. The continuation configuration and trainer contain no historical TERRY input. The preserved TERRY checkpoint hash was unchanged. These conclusions rely on configuration, code, and checkpoint metadata; no file-access trace was retained.

## Metric reproduction

The reviewer reran the existing evaluator for the step-1,000 baseline and step-1,100 candidate, directing results to stdout without changing the retained evidence. Per-domain and aggregate NLLs matched the recorded JSON exactly. Both scores cover the same five self-authored files and 1,926 target bytes.

| Domain | Step 1,000 NLL | Step 1,100 NLL | Change |
| --- | ---: | ---: | ---: |
| General language | 2.955071 | 2.987870 | +0.032799 |
| Mathematics | 2.904301 | 2.941437 | +0.037136 |
| Python | 2.979617 | 3.045251 | +0.065634 |
| HolyC | 4.131392 | 4.187117 | +0.055725 |
| DolDoc | 3.561691 | 3.614399 | +0.052708 |
| **Overall** | **3.172928** | **3.219491** | **+0.046563 (+1.468%)** |

The five probe input hashes match the retained before/after evaluation records. The probe scores next-byte NLL, treats every nonempty line as its own sequence, omits line separators, caps context at 64 bytes, and turns 30 intended examples into 48 scored line segments. The result supports the narrow conclusion that this short continuation worsened this probe; it is not a semantic capability benchmark.

## Decision

The candidate is reproducible and has no identified integrity defect, but it is not qualified or promoted. Lower train/validation loss did not translate to improvement on the fresh probe. Do not replace or modify the public step-1,000 release. Future comparisons should first investigate the training/evaluation mismatch and use a larger, independently reviewed benchmark before selecting a continuation schedule.
