# Training-scope reassessment — 2026-12-03

## Trigger and owner clarification

The November 28 rights review treated TERI as a noncompetitive TempleOS/HolyC/DolDoc research project and used that stated purpose to assess AI-assisted synthetic training records. The user clarified on December 3 that TERI remains specialized to TempleOS/HolyC/DolDoc research, is **not intended to substitute for OpenAI models or services**, and may compare and outperform TempleOS-specific implementations. That clarifies the stated intent for the Usage Policies' alternatives/substitutes restriction. It does not automatically establish corpus eligibility: identify the agreement governing each generation, review its wording, and verify source rights, provenance, and licensing independently. Quarantine material whose eligibility cannot be established.

## Applicable published policy text

OpenAI's [Usage Policies](https://openai.com/policies/usage-policies/) are effective November 20, 2026. The current text restricts using OpenAI models or outputs to prepare training material or signals for models intended as alternatives to or substitutes for OpenAI models or services, and permits research, evaluation, and benchmarking within those boundaries. The individual [Terms of Use](https://openai.com/policies/terms-of-use/) effective January 1, 2026 separately say not to use Output to develop models that compete with OpenAI. The [Services Agreement](https://openai.com/policies/services-agreement/) has a related restriction and applies only to specified business/developer services. Which agreement governed each generation has not been established in this repository; applicability of the broader “compete” wording to this specialized research project also remains unresolved.

This assessment distinguishes copyright/license rights in an output from contractual and usage-policy limits on using it for model development. A CC0 dedication cannot resolve the latter. This document is a project evidence record, not legal advice.

## Current decisions and evidence boundaries

- The user's clarified intended use is TempleOS/HolyC/DolDoc-specific research and is not intended as an alternative or substitute for OpenAI models or services. Comparative benchmarking against TempleOS-specific implementations is in scope.
- The prior review's corpus clearance is not automatic. The clarified purpose is not intended to satisfy the Usage Policies' alternatives/substitutes restriction, but exact generation-time terms remain to be established. The broader individual Terms of Use “compete” clause may be relevant if it governed a generation; the business Services Agreement's scope and any exception also depend on the actual account/service. The corpus's provenance, non-uniqueness, and rights evidence remain separate checks.
- Do not quarantine the corpus solely because TERI compares itself with TempleOS-specific projects. Quarantine any particular material whose source, applicable terms, or redistribution eligibility remains unclear, as the user directed.
- The 12-run architecture size screen used the existing synthetic-v2 development manifest. Its checkpoint and metric hashes, training settings, and split metadata remain valid as experiment evidence. Quarantine the corpus from new training and corpus redistribution until the generation-specific agreement and source/provenance review is complete. Existing and derived model artifacts need separate rights review; this does not classify them as private by default or alter historical runs.
- The generated corpus manifests preserve their generation-time `terms_scope_note` verbatim so prior manifest/checkpoint hashes remain reproducible. That note records the earlier declared scope; it is not current clearance. Use this dated reassessment for present decisions.
- The 55-case compressed-operator screen used generated numeric matrices only; it did not read the synthetic corpus, a dataset, a model checkpoint, or a final-evaluation payload.
- No final-evaluation payload was opened during the size screen or operator screen. This statement concerns file access, not policy eligibility of the training material.
- Historical published releases are not changed by this local reassessment. Any future update, continuation, or new distribution requires a fresh artifact-specific review.
- Original TempleOS, Aiwnios, and other third-party material retain their separate source-level rights review. The status of one source does not clear another.

## Next evidence needed

1. Identify the account and service terms governing each historical OpenAI generation and current project use; review how the applicable “compete” wording applies to this declared scope.
2. Recheck the synthetic-v2 generation history and similarity/provenance limitations; document the basis and any applicable terms limits before extending or distributing that lineage.
3. Continue the source-level audit of independent, permissively licensed and public-domain candidate material. Keep unreviewed TempleOS files, model artifacts, and evaluation data separated.

The clarified intended use removes the earlier ambiguity, but actual account terms and source-level eligibility still need evidence. Retain the existing synthetic examples and checkpoints as local research evidence until that review is complete; continue architecture and runtime work with data already cleared for the specific experiment.
