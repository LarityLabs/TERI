# HolyC executable-knowledge pilot — 2026-12-03

**Status:** pass; two bounded procedures were induced and cold-reloaded under Aiwnios.

## Method

`Learn.HC` searches a finite typed integer procedure grammar: add a constant or multiply by a constant, with at most two operations and constants from −3 through 3. It induces a keyed record from four input/output examples for key 101, then adds a second keyed record from three examples for key 202. Identity operations and adjacent repeated operation kinds are removed from the grammar. Each training rule had exactly one matching canonical program.

The generated records were serialized by the Python harness to `ColdReload.HC`. A separate Aiwnios process compiled that HolyC source and applied both procedures to three held-out inputs each. It then removed each exact key from a one-record shadow store, checked that the other record still routed, and rejected an unknown key. This is a cold-process source reload, not verified native HolyC file persistence.

## Results

| Record key | Induced program | Training examples | Held-out outputs |
|---:|---|---:|---|
| 101 | `MULTIPLY 2 → ADD 3` | 4 | -7, 7, 17 |
| 202 | `ADD -1` | 3 | 5, -5, -1 |

### Checks

| Check | Result |
|---|---:|
| `learner_process_exit_zero` | PASS |
| `two_keyed_records_induced` | PASS |
| `each_record_has_unique_fit_in_bounded_grammar` | PASS |
| `all_training_examples_match_independent_integer_oracle` | PASS |
| `generated_record_compiled_in_distinct_process` | PASS |
| `cold_reload_heldout_outputs_match` | PASS |
| `heldout_101` | PASS |
| `heldout_202` | PASS |
| `ablate_101` | PASS |
| `retain_202_after_ablation` | PASS |
| `ablate_202` | PASS |
| `retain_101_after_ablation` | PASS |
| `reject_unknown_key` | PASS |
| `cold_reload_process_exit_zero` | PASS |

## Provenance and limits

All integer examples and held-out cases are TERI-authored synthetic data. No training corpus, existing model weight, LARI code or runtime, final-evaluation split, or paid compute was used. The program synthesizer and procedure executor are original TERI HolyC experiment code.

This demonstrates only exact induction in a tiny bounded arithmetic grammar. It does not demonstrate neural learning, natural-language reasoning, autonomous capability acquisition, safe general-purpose executable knowledge, or TempleOS compatibility. Key ablation is a controlled routing experiment over these two records. Record serialization is performed by the Python harness; native HolyC file writing and durable restart are still unverified. Aiwnios is not original TempleOS.

The design follows general research principles of typed procedures, held-out checks, cold reload, exact-record ablation, and transactional separation; no LARI implementation or runtime code was copied.

Exact source, generated record, interpreter output, process IDs, versions, and SHA-256 values are in `learned_record.json`.
