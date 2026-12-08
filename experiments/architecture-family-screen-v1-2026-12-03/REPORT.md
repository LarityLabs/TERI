# Architecture-family screen v1 — 2026-12-03

**Status:** 15 distinct computational graphs trained from random initialization; one seed per graph; screening only.

## Method and boundaries

Each configuration used 20 AdamW updates, batch 16, context 64, and 20,480 input-token positions. A family-specific shape was selected against a 172,544-parameter target; all instantiated counts were checked against an analytic count and fit within a ±15% band. Each run began from new random weights. No historical TERRY or prior clean-room checkpoint was loaded.

The only payloads read were the rights-reviewed CPython documentation-code `train.txt` and `validation.txt` files. Their SHA-256 values and the manifest digest are in `results.json`. `final_eval.txt` was not resolved, statted, hashed, or opened. Training weights and checkpoints remain local research artifacts; their separate redistribution-rights review is still required.

This dataset is a very small Python tutorial-code tranche, not a HolyC/DolDoc capability benchmark. The screen reports 20-step fit behavior only. A single seed cannot estimate per-family variance, and the models did not receive matched wall-clock budgets or native inference measurements. Promoted configurations require at least three seeds and task-based validation.

## Results

The 15 candidates contain 2,583,628 parameters in aggregate; mean per-model count is 172,242. The largest absolute deviation from the target is 3.11%. All 15 checkpoint SHA-256 values match their saved bytes.

| Family | Parameters | Initial train loss | Final train loss | Initial validation loss | Final validation loss | Δ validation | Training seconds | Positions/s | Checkpoint bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `transformer_causal_v1` | 173,824 | 5.0501 | 3.9050 | 5.0238 | 3.6958 | -1.3280 | 27.233 | 752 | 2,112,437 |
| `transformer_sliding_window_v1` | 173,824 | 5.0518 | 3.9363 | 5.0257 | 3.7308 | -1.2949 | 1.104 | 18548 | 2,112,437 |
| `transformer_grouped_query_v1` | 170,624 | 5.0460 | 3.8918 | 5.0598 | 3.7124 | -1.3474 | 1.168 | 17533 | 2,074,037 |
| `linear_attention_causal_v1` | 173,824 | 5.0504 | 3.9021 | 5.0245 | 3.7005 | -1.3241 | 5.178 | 3955 | 2,112,437 |
| `indexed_retrieval_attention_v1` | 173,824 | 5.0479 | 3.8789 | 5.0186 | 3.6782 | -1.3404 | 1.333 | 15360 | 2,112,437 |
| `gated_recurrent_v1` | 175,784 | 5.0277 | 3.5521 | 5.0808 | 3.3902 | -1.6905 | 4.186 | 4893 | 2,130,613 |
| `recurrent_attention_hybrid_v1` | 169,352 | 5.1091 | 3.5094 | 5.0949 | 3.3450 | -1.7499 | 2.515 | 8144 | 2,060,149 |
| `shared_recursive_block_v1` | 173,824 | 5.0546 | 3.7227 | 5.0323 | 3.5360 | -1.4964 | 1.965 | 10421 | 2,112,693 |
| `shared_block_lowrank_correction_v1` | 167,568 | 5.2190 | 3.6966 | 5.3441 | 3.5541 | -1.7900 | 2.124 | 9641 | 2,039,797 |
| `structured_lowrank_layers_v1` | 171,920 | 5.0117 | 3.6182 | 5.0139 | 3.5152 | -1.4987 | 0.895 | 22884 | 2,086,389 |
| `diagonal_lowrank_recurrence_v1` | 170,512 | 4.8324 | 3.3125 | 4.7991 | 3.2198 | -1.5793 | 3.640 | 5626 | 2,064,949 |
| `block_structured_attention_v1` | 177,104 | 5.0391 | 3.9588 | 5.0428 | 3.7520 | -1.2908 | 1.237 | 16555 | 2,151,797 |
| `dictionary_basis_layers_v1` | 167,184 | 5.0219 | 4.2307 | 5.0049 | 4.0667 | -0.9382 | 0.507 | 40397 | 2,028,021 |
| `sparse_modular_mlp_v1` | 170,932 | 4.9576 | 4.4274 | 4.9889 | 4.3733 | -0.6156 | 6.578 | 3113 | 2,084,353 |
| `structured_recurrent_hybrid_v1` | 173,528 | 5.0556 | 3.8897 | 5.0921 | 3.7739 | -1.3181 | 3.503 | 5847 | 2,114,177 |

Lowest final validation loss was `diagonal_lowrank_recurrence_v1` (3.2198); highest was `sparse_modular_mlp_v1` (4.3733). All candidates improved the fixed split over these 20 updates. This is a descriptive short-run result, not evidence of a reliable ranking or useful TempleOS/HolyC/DolDoc skill.

## Architecture semantics and limits

The registered graphs implement full causal attention, local-window attention, grouped-query attention, positive-feature causal linear attention, top-k indexed retrieval attention, gated recurrence, recurrent/local-attention hybrid, shared recursive transformer block, shared block with low-rank correction, low-rank channel layers, diagonal-plus-low-rank recurrence, block-structured query/output projections, dictionary-basis channel layers, top-k sparse expert dispatch, and structured-recurrence/local-attention hybrid.

Some families are intentionally partial structured variants: block-structured attention uses block matrices only for query/output projections; dictionary and low-rank candidates retain dense components; the sparse expert candidate dispatches only to selected experts but this small CPU kernel may be slower than dense computation. The shared-block and recurrent families have sequential/loop execution costs. These names describe the actual experimental graph, not a claim of optimal implementation.

The versioned `TERIArchitectureCheckpointV1` saves the architecture ID, full config, parameter count, optimizer state, seed, update, and source hashes. It remains separate from TERIModel v1, whose exporter and native loader support only architecture code 1. These candidates are not exportable through the legacy format and are not yet runnable in original TempleOS.

## Evidence and reproduction

- `results.json`: full per-run configuration, losses, timing, input positions, checkpoint hashes, dataset hashes, and final-evaluation boundary.
- `comparison.csv`: compact per-family table data.
- `architecture_api.py`: registry, configuration, reference forward paths, parameter accounting, and architecture-specific module definitions.
- `run_family_screen.py`: random-init trainer and resumable architecture-specific checkpoint writer.
- `.pt` files are ignored by Git and remain local pending a separate artifact-rights review.

Reproduction from the repository root: `python experiments/architecture-family-screen-v1-2026-12-03/run_family_screen.py`, then `python experiments/architecture-family-screen-v1-2026-12-03/analyze_family_screen.py`. Python 3.11.9, PyTorch 2.7.1+cpu, CPU only, one thread. No paid compute.

This completes the first 15-family trained screen. The 50-configuration objective remains open; distinct seeds do not count as new configurations, and no candidate is promoted from this one-seed screen.
