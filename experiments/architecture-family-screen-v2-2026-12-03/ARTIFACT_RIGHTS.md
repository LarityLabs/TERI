# Architecture-family screen v2 checkpoint provenance and rights

**Review date:** 2026-12-03  
**Status:** Training source reviewed for the selected examples; checkpoint redistribution remains a separate open review. These artifacts are not classified as private.

## Training-source lineage

All seven screen checkpoints were trained from new random initialization using only the reviewed CPython documentation-code train and validation splits. The source is CPython documentation tag `v3.13.18`, commit `0d4bd512fc429e3d4eacdd113c975e161f21644d`, tag object `c4aea32388690378deb747cd4afe01e3253f0696`. The source review covers selected standalone ASCII code examples extracted from six CPython tutorial RST files. The selected examples are dual-licensed under the PSF License Version 2 and Zero-Clause BSD; the tranche selects Zero-Clause BSD for those examples. Complete retained RST files and the full `Doc/license.rst` notice remain under their separately recorded PSF documentation terms. The official release license page is [Python 3.13 license](https://docs.python.org/3.13/license.html). Individual snippet authors were not audited separately.

Training manifest SHA-256: `FE5D6B9DBDDCAD8E88B3B207E68300C165F0B8CFD063CDB91AFCBE02D6912993`  
Source corpus manifest SHA-256: `E6E85BA0557C44C0B4C1F6AC7D006BF278D46805A555A31B8370DA64B67E5E55`  
Source record ledger SHA-256: `0517D55EA9E6E27A520AE48426A29016B73E59EA71AB69F63332819379B4C79B`  
Train payload SHA-256: `ECA507921E85F0E73AD2A948CBB24A962ED7685314DDB87E9FD61B6E3C818E17`  
Validation payload SHA-256: `72CD6BCDE31FCAB1D7675D98C11536725396EE6B7D8FF1E4B6D719EB8C9EB25F`  
The runner read the train and validation payloads only. It did not resolve, stat, hash, or open the reserved final-evaluation payload.

## Checkpoint lineage

Each run used seed 20261204, 20 AdamW updates, 20,480 input positions, and the shared sampling trace recorded in `results.json`. Model, optimizer, CPU RNG state, update number, architecture configuration, source hashes, and initialization lineage are stored in resumable `TERIArchitectureCheckpointV2` files. No historical TERRY weights were loaded. Each checkpoint cold-loaded with exact logit parity.

| Experiment | Parameters | Checkpoint bytes | SHA-256 | Fresh initialization | Historical TERRY inheritance |
|---|---:|---:|---|---|---|
| `transformer_causal_control_v1` | 173,824 | 2,117,208 | `497D142FF2517543DE8CDC2FBE662AFD1E8659ECFCCEA8C0E46B71E74408DDF3` | yes | no |
| `transformer_sliding_window_control_v1` | 173,824 | 2,117,272 | `B05D20D96DD340622A038246A790CC71FBA11BB649E337859043B0099B0D5F3B` | yes | no |
| `gru_recurrent_control_v1` | 175,784 | 2,135,880 | `1980924E7816A12A716271C3100D5D9268BE086B229D4436549361987D53C676` | yes | no |
| `lstm_recurrence_v2` | 173,440 | 2,099,368 | `0049873FF01C8766518D9274B733337E7F1DD98108B084C6FAD55E026A18274F` | yes | no |
| `dilated_causal_depthwise_conv_v2` | 174,056 | 2,169,901 | `EF28CD076D22B30A6A1C18CD9D003D0C538C9D525497DD850DE2C39F707D7410` | yes | no |
| `local_attention_summary_tokens_v2` | 157,596 | 1,958,541 | `1D8A204AC313CF8CD72838699C2205376D5B49360B8C42EB44AAA19B5371216E` | yes | no |
| `persistent_key_value_memory_v2` | 161,571 | 2,026,749 | `84B7DFABA1D5F202D6CB0753AA6A8AE2B4482B06C76395A406DC745D24635325` | yes | no |

## Distribution disposition

The reviewed CPython terms clear the selected examples for this training use. That source review does not itself assign Apache License 2.0 to the resulting model weights or determine whether specific tensors reproduce protected expression. The checkpoints contain learned parameters, optimizer state, and initial measurements, but no raw source records or token batches. No targeted memorization or extraction audit has been performed.

Keep checkpoint redistribution rights open and artifact-specific; do not classify these weights as private solely because they are model artifacts. Do not apply Apache-2.0 to these checkpoints until the separate artifact review establishes distribution rights. Retain the CPython source notices, record ledger, and provenance if distribution is cleared. These TERI checkpoints are local research artifacts and have not been published.

This record concerns only the seven v2 architecture-screen checkpoints. It does not determine rights for TERI software, historical TERRY artifacts, other datasets, other models, or third-party runtimes.
