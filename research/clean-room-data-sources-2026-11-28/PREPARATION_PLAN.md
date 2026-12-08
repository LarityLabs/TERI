# Reproducible clean-room corpus preparation plan

## Current state

This folder contains only a rights assessment and proposed manifest. No corpus source was downloaded, no samples or snippets were copied, no dataset was transformed, and no training or paid/cloud service was used. The initial lineage must not read from or derive from the historical Aiwnios corpus, TERRY v0.0.3 weights, or `<preserved-migration-source>`.

## Acquisition controls

1. Work only from the repository root. Keep raw downloaded material under a new, source-specific staging path that is excluded from Git; do not modify original TERI archives or checkpoints.
2. Before fetching a source, create a manifest row with source owner, exact official URL, title, release/tag/edition, visible rights notice, intended subset, cost (must be `$0`), and an approver/reviewer. Stop if an account, payment, paid API, cloud compute, or unclear license is required.
3. Acquire only the selected small test slice needed to validate the parser. If the rights notice and source scope are clear, record retrieval UTC time, command, tool version, byte count, and SHA-256 of both the original container and the extracted files. A sample is not a proxy for the full source's rights or quality.
4. Preserve the untouched source archive byte-for-byte. Never strip notices from a source copy. Store extraction and filtering outputs as separate derived files.
5. For each record, retain `record_id`, source ID, upstream release, original path, byte/line/page span, license/notice ID, extraction tool/version, transformation ID, and source hash. Keep excluded spans with exclusion reason in an audit log, without copying protected text into this rights report.

## Source-specific preparation

### General language: Project Gutenberg #15 (candidate)

- Confirm the exact version and rights statement from the official eBook page at acquisition time. Confirm that only the underlying US public-domain novel text is selected, and assess source edition/transcription, territorial scope, and PG package/trademark conditions.
- Exclude Project Gutenberg's boilerplate, marks, and any later editorial apparatus from training. Preserve the original file separately and record precisely which spans are excluded.
- If the planned model will be redistributed, obtain a specific review of attribution and trademark implications for weights. If unresolved, do not include this source in the first trainable corpus; use TERI-authored original prose instead.

### Mathematics: OpenStax College Algebra 2e (candidate)

- Download only from the official title page. Pin exact format/revision and SHA-256, then verify the license in that exact file rather than relying on the library-wide summary.
- Extract text and equations with section/page mapping; exclude images, logos, trademarks, and any component whose notice is separate or missing. Keep required CC BY 4.0 attribution with every redistribution of the corpus and note edits.
- Hold out from the initial model lineage until the corpus and downstream weight release pass a license review.

### Programming: Python documentation examples (candidate)

- Pin one official Python docs tag and checkout/archive hash. Identify the precise source files covered by the official 0BSD-for-documentation-code notice.
- Extract only code blocks whose source and notices fall within that scope. Do not ingest prose, third-party snippets, tests/data, or code with a different notice without independent clearance.
- Keep exact original code, normalized form, path/line spans, release, per-file SHA-256, and an extraction script/version. Include the required license text in redistributions if needed by the audited scope; 0BSD itself imposes no notice condition, but provenance should still be retained.

### HolyC and DolDoc: original TempleOS source (candidate)

- Identify the official upstream distribution and exact revision first. Keep it distinct from any local migration archive. Hash before extraction and preserve the raw source image/archive unchanged.
- Audit global `Credits.DD`, per-file headers/notices, and any attribution/provenance references. Public-domain status for TempleOS generally does not override the credits' listed exceptions. Do not include `FontCyrillic.HC` or any other identified third-party/unclear material.
- Treat each HolyC file, DolDoc page, embedded code block, font, image, and imported asset as a separate rights unit. Only admit units with a documented Terry-authored provenance and public-domain evidence. Keep a machine-readable allowlist and denylist.
- Extract Holyc code and DolDoc markup separately with a pinned parser; record parser release/hash, encoding behavior, line endings, source offsets, and embedded-object references. Do not discard source syntax in a way that erases license or author cues.

### Project-authored synthetic material (planned, preferred clean seed)

- Write original short texts plus worked math problems and explanations; Python-style code exercises; HolyC examples; and DolDoc tutorials/examples. Use no copied exercise wording, textbook problem, source-code block, or adapted TempleOS document.
- Avoid paid APIs and cloud services. Store authored source and local review records. If any assistant/model helps draft material, record the exact tool/model and terms, then require human originality and rights review before classifying it as project-authored.
- Select and apply an explicit permissive license to TERI-authored material, verify contributor ownership, and preserve contributor/provenance metadata.

## Transform and quality controls

- Build a deterministic local pipeline that accepts only IDs in a reviewed allowlist. Reject unlisted paths by default.
- Record exact command lines, OS/runtime and package versions, parser versions, configuration, timestamps, locale, and all input/output hashes in a run manifest.
- Keep raw, normalized, filtered, and train-ready material in separate directories. Never overwrite an upstream input. Use UTF-8 normalization only in derived files and log each conversion.
- Strip navigation/boilerplate only with rule-based transformations that emit source-span mappings and counts. Do not silently paraphrase or deduplicate across sources.
- Keep third-party license notices and source attributions in the release bundle. Every training record must be traceable to its source hash or to a TERI authorship record.
- Freeze the corpus manifest before training. Record training code/config/checkpoint hashes and bind the resulting model artifact to the exact manifest version.

## Clearance gates

1. **Candidate review:** resolve exact source release, file-level rights, terms, third-party exceptions, and model-distribution obligations.
2. **Sample review:** inspect only a small rights-cleared slice; verify extraction and provenance mappings without copying snippets into reports.
3. **Corpus review:** rerun allowlist/hash checks and verify notices/attribution and exclusion logs.
4. **Open-weight release review:** independently establish that each included source permits the intended corpus distribution and that the resulting weights and accompanying materials can be redistributed under the proposed model license. Do not claim clean-room or redistributable status until this is documented.

## Expected acquisition record fields

`source_id`, `title`, `author_or_owner`, `official_source_url`, `retrieval_utc`, `release_or_edition`, `source_revision`, `source_sha256`, `license_name_and_version`, `license_url`, `rights_scope_evidence`, `third_party_exclusions`, `exact_command`, `tool_versions`, `sample_or_full_source`, `transformation_id`, `derived_sha256`, `attribution_text_or_notice_path`, `reviewer`, `review_date`, `decision`, and `decision_rationale`.

All current candidate records are unacquired; release/revision and hashes are intentionally marked as pending rather than guessed.
