# Clean-room CPython v1 experiment

**Date:** 2026-11-29  
**Workspace:** `.-cpython-v1.teri` | `225ED18AD835CCBE908BBF2CE31EE0C5FD44E4B4A44024921D7E8D426BF483E0` |
| Final evaluation JSON | `7336FCF8B3B3CB195D8E61526EA9A8E5396BB8A242891B4F8F32DFF5457B1A4A` |

Supporting machine-readable records: `final-evaluation.json`, `export-pack-result.json`, and `export-verify-result.json`. The checkpoint and TERIModel export are ignored by Git and have not been published. They are preserved locally for further rights review and research.

The final-split scorer is `evaluation/compare_cpython_baselines.py`; it opens the final payload for scoring and does not provide training updates. It separately loads clean-room v2 and historical TERRY as comparison models. The training job and post-training evaluation therefore have distinct checkpoint access scopes.

## Licensing and release status

The input code records have a documented training basis. This alone does not resolve whether copyright subsists in the resulting weights, what rights attach to those weights, or whether a public Apache-2.0 grant is appropriate. The [artifact-specific review](../../research/weight-rights-review-cpython-v1-2026-11-29/REVIEW.md) remains open. Do not label this model Apache-2.0 or distribute it publicly until that review is recorded. This is a bounded review gate, not a permanent decision to withhold TERI weights; pursue the rights analysis and a public downloadable clean-room model release.

No external service, paid compute, cloud inference, or account was used.
