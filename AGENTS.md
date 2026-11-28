# TERI project guidance

- Canonical TERI workspace: `D:\TERI`.
- Official Git remote: `https://github.com/LarityLabs/TERI.git`; keep this as the sole remote unless the user explicitly changes it.
- TERI is an independent Larity Labs project. Do not use, modify, or place TERI work inside the LARI workspace.
- `D:\Lari-workspace\TERI` is a preserved migration source only. Do not run training, builds, tests, AIWG workers, QEMU, or agents there. Keep it intact until the user separately authorizes cleanup.
- Run all future commands, agents, training, exports, and tests from `D:\TERI`.
- Preserve the supplied TERRY v0.0.3 archive and extracted historical artifacts byte for byte.
- Keep Aiwnios runs distinct from tests on original TempleOS.
- Treat archive-reported metrics as historical until independently reproduced.
- Record source provenance, exact commands, versions, hashes, and limitations for experiments.
- Do not use paid compute or publish artifacts without the user's authorization.
- Keep datasets and generated checkpoints out of Git unless they are small, reviewed artifacts.
