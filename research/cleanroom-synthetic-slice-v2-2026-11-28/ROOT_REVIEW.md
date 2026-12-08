# Root review and training authorization record

> **Historical-scope note (2026-12-03):** The user clarified that TERI remains specialized TempleOS/HolyC/DolDoc research, is not intended to substitute for OpenAI models or services, and may compare against TempleOS-specific implementations. This clarification does not itself establish that any particular OpenAI agreement governs the generations or settle how its terms apply. In particular, the individual Terms of Use use a broader “models that compete with OpenAI” clause than the Usage Policies' alternatives/substitutes restriction. Verify generation-specific terms and source provenance before further training or redistribution. The original review and generation record are retained as historical evidence; see `../cleanroom-source-rights-current-2026-11-28/SCOPE_REASSESSMENT_2026-12-03.md`.

**Review date:** 2026-11-28

**Dataset:** `cleanroom-teri-synthetic-v2`

**Decision (historical, 2026-11-28):** reviewed for the then-described clean-room training and release lineage, subject to the limits below. This historical decision is not current blanket authorization for additional training or redistribution.

## Evidence reviewed

- The deterministic generator reads only its own source literals and rules. It declares no external payload and does not read TempleOS/Aiwnios source, historical TERRY data or weights, or the old migration workspace.
- The manifest covers 1,000 unique ASCII records in five domains, split 600/200/200 by whole template family. Record hashes and output-file hashes match.
- The independent verifier recomputes math answers, executes 200 Python snippets, and finds no exact duplicates. Its cross-split token-set Jaccard screening found no pair at or above 0.80.
- Aiwnios compiled and ran all 200 HolyC examples with expected results and parsed all 200 DolDoc examples. These validations do not establish original TempleOS compatibility, and DolDoc visual rendering was not verified.
- The user directed public open-weight development. The scope stated at review time is preserved in the historical rights basis below; the 2026-12-03 clarification is recorded above.

## Rights basis

The generator was created with OpenAI Codex Luna under the user's direction; its exact serving snapshot is unavailable. The content is clearly labeled AI-assisted and may not be unique. The user authorized CC0 for original TERI research data where appropriate. Larity Labs therefore dedicates only whatever rights it holds in these records under CC0 1.0 and makes no exclusive-copyright claim.

OpenAI's Terms assign output to the user as between the parties, subject to applicable law, and warn that output may be similar or non-unique. The Usage Policies effective November 20, 2026 prohibit using OpenAI models or outputs to generate, prepare, select, or supply training material/signals for models intended as alternatives to or substitutes for OpenAI models or services. The individual Terms of Use published January 1, 2026 separately say not to use Output to develop models that compete with OpenAI; the Services Agreement has a related clause and applies only to specified business/developer services. The user's current stated purpose is specialized TempleOS/HolyC/DolDoc research and not an OpenAI substitute, with TempleOS-specific comparisons in scope. The exact agreement governing these generations and application of any broader clause remain unverified. This review is not legal advice and does not guarantee uniqueness or current eligibility.

Sources: [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/), [OpenAI Usage Policies effective November 20, 2026](https://openai.com/policies/usage-policies/), and [CC0 1.0 Legal Code](https://creativecommons.org/publicdomain/zero/1.0/legalcode).

## Limits and separation

- The data are small, synthetic, and template-driven. Results from it cannot establish broad language, mathematics, programming, HolyC, or DolDoc capability.
- The final split is family-disjoint, but some scaffolding is shared across generated records; the similarity test is a bounded screen, not proof of statistical independence.
- No external training-corpus search was run. The model provenance and terms basis apply only to this generated dataset and do not clear historical TERRY, Aiwnios, original TempleOS, SDL, other dependencies, or any unrelated data.
- Original TempleOS public-domain source and credits remain a separate review. Aiwnios is a derivative runtime and is used here only to validate generated examples.

Historical checkpoints remain preserved as local evidence and are excluded from this new training lineage. The trainer's first run uses random initialization; the historical checkpoint is used only for post-training evaluation.
