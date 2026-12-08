# Native HolyC single-neuron update

## Scope and method

This experiment checks one batch SGD update for a single linear neuron under Aiwnios. It is not a full-model training run and is not an original TempleOS execution. The three project-authored synthetic examples and initial parameters are in `dataset.json`.

The neuron is `prediction = weight*x + bias`. For residual `e_i = prediction_i - target_i`, the explicit loss is `L = sum(0.5*e_i^2)/N`. Differentiation gives `dL/dweight = sum(e_i*x_i)/N` and `dL/dbias = sum(e_i)/N`. The update is `parameter -= 0.05 * gradient`. An independent Python implementation computes the loss, analytical gradient and central finite difference with epsilon `1e-6`; it then compares those values and the expected update against the values printed by HolyC. Absolute tolerance is `1e-9`.

## Result

Aiwnios execution succeeded with exit code 0. For three examples, HolyC reported loss `1.2425`, weight gradient `-2.1`, bias gradient `-0.233333333333`, updated weight `0.355`, and updated bias `0.111666666667`. Maximum absolute difference from the independent Python expected loss/gradient/update was `3.34e-13`. Central finite-difference errors against the analytical gradients were below `1e-9` for both parameters. All six recorded checks passed. Exact values, commands, environment, checks and SHA-256 hashes are in `result.json`; raw runtime output is in `aiwnios-run.log`.

The initial isolated invocation exited with code 3 and empty output before the local `HCRT2.BIN` and `Registry.HC.Z` files were copied into the run directory. It is retained in `initial-attempt.json`; it was a setup failure and is not counted as a successful computation.

## Limits

This is one linear neuron, one fixed batch and one update using synthetic numeric values. It does not test a multilayer network, a language model, corpus training, convergence, or original TempleOS. Aiwnios evidence must remain labeled Aiwnios evidence.
