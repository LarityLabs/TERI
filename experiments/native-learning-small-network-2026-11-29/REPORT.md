# Native HolyC small-network check

## Scope

This isolated experiment advances the prior single-neuron check to one synthetic batch through a fully connected 2-2-1 network with linear activations. It computes a batch mean of `0.5 * squared_error`, its analytical gradient by backpropagation, and one SGD update. It was executed by Aiwnios on Windows; this is not evidence from original TempleOS.

## Reproduction

From `./experiments/native-learning-small-network-2026-11-29 -c SmallNetwork.HC`, with a 90-second execution timeout. Python computes an independent forward/loss/backprop reference and checks each of the nine parameter gradients against a central finite difference (`epsilon=1e-6`). It then compares every printed HolyC gradient, loss, and updated parameter to Python with absolute tolerance `1e-8`.

## Result

All five checks passed; Aiwnios exited 0. Loss was `0.0715625`. Analytical gradient order `w1[0..3], b1[0..1], w2[0..1], b2` was `[0.140875, 0.30975, -0.100625, -0.22125, 0.231, -0.165, 0.0125, 0.14725, 0.33]`; complete ordered values are in `result.json`. Updated parameters at learning rate `0.01` were `[0.19859125, -0.1030975, 0.40100625, 0.3022125, 0.04769, -0.19835, 0.699875, -0.5014725, 0.0967]`. Maximum agreement tolerance was `1e-8`; full observed values, environment, Aiwnios source revision, checks, and SHA-256 hashes are recorded in `result.json`. Raw output is in `aiwnios-run.log`.

Aiwnios emitted startup warnings and missing `T:/Headers.HH` and `God` file messages before evaluating the experiment. The expected result markers were present, process exit was zero, and all numeric checks passed; these messages are retained in the raw log.

## Limits

This checks only a fixed synthetic batch, a fixed 2-2-1 architecture with linear activations, and one update. It does not establish corpus training, convergence, useful model behavior, token/model integration, general training capability, or original TempleOS compatibility. No QEMU or paid compute was used. The preceding single-neuron experiment was not modified.
