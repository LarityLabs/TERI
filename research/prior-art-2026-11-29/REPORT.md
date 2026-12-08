# Prior-art scan: TempleOS and HolyC models

**Review date:** 2026-11-29  
**Question:** Does public prior art already demonstrate an independently trained model specifically for TempleOS/HolyC, implemented in HolyC and verified running inside original TempleOS?

## Scope and method

This is a bounded web scan, not an exhaustive patent, academic, repository, archive, or private-project search. Searches covered TempleOS/HolyC language models, TempleOS-native inference, and models described as trained from scratch. The linked model cards and project pages were read on the review date. No weights or datasets were downloaded, and no competing project was executed. Search results cannot prove that no other prior art exists.

At the time of this 2026-11-29 scan, project wording said TERI would not compete with other AI models. The 2026-12-03 campaign update supersedes that restriction: technical comparative benchmarking is permitted and encouraged. Comparisons remain research-focused and are not personal conflicts.

## Findings

| Project | What its primary page says | Relation to TERI's specific research question |
|---|---|---|
| [TEMPLE2](https://github.com/empero-org/TEMPLE2) | A roughly 63M-parameter GPT-2-style model described as trained from scratch on Christian scripture, in memory of Terry Davis, with a TempleOS-inspired oracle mode. The repository describes Python training and inference. | Relevant prior art for a from-scratch, Terry/TempleOS-inspired model. The documented training domain is scripture rather than TempleOS/HolyC, and the page does not demonstrate native HolyC inference or execution inside original TempleOS. |
| [Qwen3.8-Distill-4B-TOS-v1](https://huggingface.co/thetinkerer/Qwen3.8-Distill-4B-TOS-v1) and its linked [27B variant](https://huggingface.co/thetinkerer/Qwen3.8-27B-TOS-v1) | The 4B model card describes a Qwen base model fine-tuned for HolyC/TempleOS coding and recommends local host inference through llama.cpp. It identifies a Qwen base model and says it is a fine-tune, not a from-scratch model. The card claims its TempleOS training material excludes third-party and derivative-project content; this scan did not verify that claim or its source-level rights. | Strong adjacent prior art for models specialized in TempleOS/HolyC programming. The reviewed card does not document implementation in HolyC or verified inference inside original TempleOS. It is not an independently trained-from-scratch lineage. |
| [TempleOS Official HolyC Dataset](https://huggingface.co/datasets/NickIBrody/templeos-official-holyc-dataset) | A small raw and supervised instruction dataset sourced from `cia-foundation/TempleOS`; the dataset card labels its source Public-Domain and describes HolyC adaptation and code-generation uses. | Dataset prior art, not evidence of a trained model or native inference. Its public-domain label is not a substitute for the TERI file-level provenance review or proof that the mirror exactly matches an original TempleOS distribution. |
| [AI IDE for the Kosmos Temple Desktop](https://www.moderntelepathy.com/labs/templeos/docs/docs/apps/ai-ide/index.html) | The page, dated 2026-10-27, labels itself a plan with no code. It describes a native HolyC guest UI backed by a host-side OpenHands service and optional model providers. | Adjacent native TempleOS application planning, not evidence of a trained model or a completed native inference implementation. |
| [ELIJAH](https://github.com/veriepicc/Elijah) | Its repository describes a 1.51M-parameter model trained from scratch and inference implemented in HolyC inside TempleOS V5.03. The training recipe documents a seven-layer, width-128 model, GQA, QK-Norm, SwiGLU, tied embeddings, and a 1,024-token byte-level BPE tokenizer. It describes a Bible-text/Bible-Q&A corpus and reports inference throughput. | Direct engineering prior art for scratch training, HolyC model code, and reported inference in original TempleOS. These are author-reported claims, not independently reproduced by TERI. The reviewed documentation does not report held-out HolyC/DolDoc programming evaluation, so it does not establish TempleOS-programming capability. See the source audit addendum below. |

## Conclusion

The source audit identifies ELIJAH as public documentation of the combination of from-scratch training, HolyC model code, and claimed inference inside TempleOS V5.03. TERI has not independently reproduced ELIJAH's training or runtime claims. Its inspected corpus and examples concern Bible text and Bible Q&A, and the reviewed pages do not establish HolyC/DolDoc programming evaluation. Other reviewed work includes scripture-oriented TempleOS-inspired models, Qwen fine-tunes aimed at HolyC/TempleOS programming, a TempleOS/HolyC dataset, and a plan for a native TempleOS AI IDE.

The available evidence does **not** establish that TERI is the first such system. Avoid a public “first” claim unless a broader search and primary-source verification support it. A substantiated description is that TERI is an independent open-weight research effort with a distinct focus on resource-efficient TempleOS/HolyC/DolDoc intelligence and original-TempleOS verification. TERI's learned-model inference in original TempleOS remains pending until its guest acceptance gates pass. Comparative claims should name the task and matched conditions; this is technical research, not a personal dispute.

## Source and verification limits

- Model-card statements are attributed to their authors and were not independently reproduced.
- The 4B model card's base-model and fine-tuning description is visible on the card; no weights or full training record were inspected.
- The TEMPLE2 repository's source code, checkpoint, data acquisition rights, and training claims were not audited here.
- The cited dataset's source-level rights, file boundaries, and relationship to an original TempleOS ISO remain unaudited by this scan.

## 2026-12-03 ELIJAH source audit addendum

The public [ELIJAH repository](https://github.com/veriepicc/Elijah) and its primary project files were reviewed as an external reference. The root [LICENSE](https://github.com/veriepicc/Elijah/blob/main/LICENSE) contains the Unlicense text. That software license does not, by itself, establish rights for the repository's `data/` corpus or `weights/` artifacts. The reviewed training recipe says its text and question-answer data were derived from Bible material, but it does not give source-level acquisition records or separate data/model artifact terms. TERI did not download or run the repository, copy its code, or use its weights or data.

The [training recipe](https://github.com/veriepicc/Elijah/blob/main/TRAINING.md) reports 1,509,696 F64 parameters, 12,077,624 bytes, seven layers, width 128, GQA, QK-Norm, SwiGLU, tied embeddings, and a 1,024-token BPE vocabulary. The reviewed [BPE implementation](https://github.com/veriepicc/Elijah/blob/main/src/BPE.HC) caps the sample passed to `BpeTrain()` at 65,536 bytes; the recipe's reference to `BIBLE.TXT` therefore does not establish that the full corpus trained the tokenizer. `MODEL.HC`, `holyllama.HC`, and `TRAIN.HC` document model loading/inference, token generation, and training code in HolyC. The repository reports performance under QEMU+KVM; TERI has not reproduced those measurements.

The reviewed repository and training documentation do not report a held-out compiler-backed HolyC/DolDoc benchmark or task-level TempleOS-programming evaluation. Its root software license is not evidence of dataset provenance or model-weight redistribution rights. These findings are bounded to the public files reviewed on 2026-12-03; they do not establish that no further rights or evaluation records exist.
