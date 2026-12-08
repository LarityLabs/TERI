# TERI project governance and release policy

TERI (TempleOS Engine for Reasoning and Inference) is an open-source and open-weight research project by Larity Labs, trained from scratch and powered by HolyC. This policy governs source, model, data, and research releases as separate artifact classes.

## Permanent project commitments

- Users must be able to download, inspect, modify, fork, train, fine-tune, redistribute, and independently develop TERI.
- Core use must not require a user account, cloud service, hosted inference, activation server, or remote kill switch. Optional hardware or services must not become mandatory dependencies.
- Training and inference should remain reproducible with documented local tools and formats. Release instructions must disclose optional service requirements, costs, and limits.
- TERI is independent from LARI. Keep repositories, workspaces, datasets, model artifacts, and runtime processes separate.
- Report positive and negative findings, failed experiments, numerical checks, compatibility boundaries, and known model limitations. Distinguish verified Aiwnios inference from verified original TempleOS execution and from planned work.
- TERI is an independent, free and open-source/open-weight project dedicated to Terry A. Davis. It researches capable, resource-efficient intelligence native to TempleOS, HolyC, and DolDoc, and is not intended to substitute for OpenAI models or services. Technical benchmarking and outperforming TempleOS-specific implementations are in scope; keep comparisons research-focused and not personal.
- If the intended use changes, reassess any training-data terms or service-policy basis that depended on the prior scope before generating, selecting, training on, or distributing model material. A CC0 dedication or ownership of output does not override applicable service terms.

## Artifact licensing

| Artifact class | Intended terms | Scope |
| --- | --- | --- |
| Original TERI software authored and owned by Larity Labs | Apache License 2.0 | Does not relicense dependencies or third-party material. |
| Project documentation | CC BY 4.0 | Preserve attribution and applicable notices. |
| Original research data | CC0 1.0 where appropriate | Apply only where Larity Labs has the necessary rights; keep third-party source terms and attribution. |
| Original model weights and resumable checkpoints | Apache License 2.0 when lineage and distribution rights are established | Publish an artifact-specific license, source manifest, training record, and checksums. |
| Third-party material | Its actual upstream license or terms | Do not relicense it under a TERI license. |
| Tribute artwork | Separate asset-specific dedication | See `ARTWORK_PROVENANCE.md`; its terms do not determine software, corpus, or model rights. |

The intent to publish open weights is permanent. Unresolved provenance for a historical checkpoint or source is tracked as a bounded issue for that artifact. It does not make all model weights private and must not block an independently built clean-room lineage. If redistribution rights are unclear for a source, exclude it from the clean training lineage and provide a reproducible acquisition or preparation path where allowed.

## Current-use corpus holds

Honor a dataset directory's `CURRENT_USE_HOLD.json` before training or redistributing its corpus payloads. The trainer rejects held manifests before opening train or validation payload files. Preserve the original manifest hashes and completed run records. A hold may be lifted only by a dated review that identifies the governing terms and provenance, lists the exact cleared manifest hashes, and links to an existing project-relative review record. Rights to existing or derived model artifacts remain subject to separate review; a corpus hold does not by itself label all weights private.

## Corpus and model lineage requirements

Before a source is used for training or evaluation, record its source URL or acquisition method, title, author or rights holder, version/date, license or public-domain basis, applicable jurisdiction or terms, upstream hash, any transformations, and review status. Preserve notices and attribution. Separate original TempleOS materials from Aiwnios and other derivative projects; a project-level license claim does not substitute for checking file-level notices and credited exceptions.

For each dataset release, publish the source-level manifest, preparation scripts, per-file checksums, record counts, domain labels, transformations, and train/validation/final-evaluation assignment. Keep the final evaluation split disjoint and unopened by training. Record exact duplicate and near-duplicate review results and any known limitations. Synthetic examples must be labeled as synthetic, identify their generation and verification method, and state the limits of any rights dedication.

A clean-room model release must record that parameters were randomly initialized; the training code and version; dataset-manifest hash; seed; tokenizer and architecture; hardware and software versions; training/resume steps; evaluation manifest and metrics; model and checkpoint hashes; and license basis. The clean training process must not load historical TERRY weights, optimizer state, or corpus-derived checkpoints. Historical TERRY artifacts remain preserved as separate local research evidence until their own provenance and distribution rights are resolved.

## Source-level licensing review

Maintain an auditable ledger that distinguishes:

1. No known license or unresolved rights.
2. Explicit public-domain dedication or release, with scope and jurisdiction recorded.
3. Permissive license, with conditions and notices preserved.
4. Copyleft license, with its source and distribution obligations assessed.
5. Redistribution restrictions or terms requiring acquisition from the source.
6. Original Larity Labs material, with author and ownership basis recorded.

Apply this review to TempleOS originals, derivative projects such as Aiwnios, libraries such as SDL2, training corpora, programming examples, tokenizer assets, and other incorporated materials independently. A public-domain statement about one work does not clear associated exceptions, a derivative project, or unrelated corpus material.

When redistribution is not allowed or remains unclear, do not bundle the material or train the clean lineage on it. Provide source-specific acquisition, verification, and preparation instructions when the upstream terms permit. Do not create externally billed services or accounts as part of a release without authorization.

## Distribution and transparency

- Use GitHub for source, tests, and documentation. Keep large versioned model artifacts and resumable checkpoints in GitHub Releases or another suitable public artifact host; consider Hugging Face when an authorized account and release path are available. Do not put generated binaries, duplicate archives, or temporary VM overlays into Git history.
- Publish SHA-256 checksums and a manifest for every downloadable model, tokenizer, configuration, checkpoint, and dataset artifact. Explain how to verify downloads and resume training locally.
- Keep a clear status for each capability: verified, partially verified, failed, pending, or planned. A runtime test under Aiwnios is not evidence of execution on original TempleOS.
- Document evaluation inputs and procedures, retain unsuccessful results, and avoid claims that exceed the tested context or held-out data.

## Review and change control

Update this policy when distribution intent changes. A release review checks artifact provenance, applicable license notices, reproducibility, integrity hashes, evaluation boundaries, and user-facing instructions. Rights review is an engineering deliverable: resolve uncertainty with source evidence or construct an independent clean-room alternative, rather than silently treating all model artifacts as non-public.
