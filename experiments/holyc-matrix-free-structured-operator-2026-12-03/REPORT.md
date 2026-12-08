# Matrix-free structured HolyC operator

- **Campaign:** `TERI-HOLYC-MATRIX-FREE-STRUCTURED-OPERATOR-20261203`
- **Status:** All nine numerical and execution checks passed under Aiwnios.
- **Runtime boundary:** This is not an original TempleOS execution result.

## Question and method

Can a compact diagonal-plus-rank-one layer execute its forward and backward computations directly in HolyC, without reconstructing a dense matrix?

The operator was

`y = x * diagonal + (x * left) * right + bias`

with batch size 3, width 4, and rank 1. The HolyC implementation evaluates the latent scalar and output directly; it does not build a dense 4×4 weight matrix. The structured form uses 16 trainable scalar parameters versus 20 for a general dense affine 4×4 layer, a 20% parameter-count reduction for this fixture. This is an algebraic count only, not a speed or serialized-size result.

The run used one hand-authored synthetic numeric batch, no corpus, and one SGD update at learning rate `0.02`. Python independently computed the matrix-free result, a dense-equivalent reference, all parameter gradients, all input gradients, centered finite differences, and updated parameters. Aiwnios output was parsed and compared with absolute tolerance `1e-8`.

## Results

All nine checks passed:

- Aiwnios exited with code 0.
- The HolyC forward values and loss matched the Python matrix-free reference.
- The matrix-free Python reference matched the dense-equivalent calculation.
- All diagonal, left-factor, right-factor, bias, and input gradients matched Python.
- Centered finite differences checked every trainable parameter and every input value.
- The one-step HolyC SGD update matched the independent Python update.

| Check | Maximum absolute error |
|---|---:|
| HolyC forward vs. Python | `2.22e-16` |
| Matrix-free vs. dense reference | `1.11e-16` |
| Parameter gradients | `3.34e-13` |
| Input gradients | `3.34e-13` |
| Parameter gradient vs. finite difference | `7.63e-11` |
| Input gradient vs. finite difference | `5.67e-11` |
| Loss | `3.33e-13` |

Aiwnios emitted its existing `ToI64`/`ToF64`/`MaxI64`/`MinI64` header-argument warnings and a missing `God` file message before the markers. It exited 0 and every numerical marker was present; the startup output is preserved in `aiwnios-run.log`.

## Reproduction and provenance

From `.\aiwnios\worktree\Aiwnios-main\aiwnios.exe -t <experiment-directory> -c MatrixFree.HC`. It stages the existing local `HCRT2.BIN` and `Registry.HC.Z` runtime files into the ignored experiment directory and records their hashes.

- Python: 3.13.2, `C:\Python313\python.exe`
- Aiwnios source revision: `b19b4ee786cd05efebaffb6d774c3c8e52bf920c`
- Aiwnios executable SHA-256: `118A9855EE685DB040F19F388EEE99822038206C82B2A69929B963CD14CC0DC2`
- HolyC source SHA-256: `95F142241DE3CD987D1CA40203F164F8B7F4C3187C7830643F4EE3C5538AB2B7`
- Python runner SHA-256: `E537AA831F7CF8B14F110DAA841AE4826B16217064BEA282B1261308E824A332`
- Numeric fixture SHA-256: `D8235A2036D0A30E1555EADA1420D17CC020A9B3B1DA50270BF2D6B8D65403D7`

Complete values, environment, all checks, and hashes are in `result.json`.

## Limits

This is one tiny linear operator and one deterministic SGD step. It does not establish full-model training, convergence, language-model behavior, tokenizer or checkpoint integration, native TempleOS execution, inference, runtime efficiency, or a general compression benefit. No corpus, historical checkpoint, final-evaluation data, QEMU guest, or paid compute was used.
