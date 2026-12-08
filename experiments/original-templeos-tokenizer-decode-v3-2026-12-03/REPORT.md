# Original TempleOS tokenizer decoder load diagnostic — 2026-12-03

> **Follow-up correction:** This report accurately records that this individual v3 run stopped with `Drv::BlkRead` before decoder entry. The experiment omitted the TempleOS `Mount;` step, leaving the helper FAT32 drive unmapped as `C:`. Later mounted runs passed a direct source read, one native decoder round-trip, and one generation-to-decoded-bytes fixture. See the [decoder follow-up](../original-templeos-tokenizer-decode-v4-2026-12-03/REPORT.md) and [generation-to-bytes report](../original-templeos-generation-decode-v1-2026-12-03/REPORT.md). The historical v3 run result itself is unchanged.

**Result:** Inconclusive. The native decoder call was not reached.

## Question

Can the canonical HolyC TLMTokenizerDecode implementation round-trip five ASCII bytes after loading the existing clean-room model/tokenizer code in original TempleOS v5.03?

## Source audit

The canonical implementation is in templeos/src/TLMTokenizer.HC (SHA-256 4D3F659850D42A659D7AE0F2FC6B5E3935D69A4D4F0863C6537B6C71446FE169). It validates arguments and tokenizer metadata, then copies token IDs in the byte range back to output bytes.

The retained staged sources from both original model-generation diagnostic runs each contain a TLMTokenizerDecode call but no I64 TLMTokenizerDecode definition (SHA-256 E7FEAC909459E98FA9B16930F98E3E75C91A875C8080D01DBE66A2BB38B62B1A and 8D2510DA05784CCE3D7AD5B6F3843F21ECF460B86B79598D2FF305C6A2AA98A2). The standalone v1 decode probe likewise calls the function without defining it. Those compiler diagnostics do not test the canonical decoder implementation. The standalone probe-construction error is preserved in experiments/original-templeos-tokenizer-decode-v1-2026-12-03/.

The corrected v2 source included the canonical decoder body and a direct-assignment round-trip caller. It was staged exactly (23,930-byte source; SHA-256 11060DCE22389FFCC5314FD671C5A6645AC386A0781EAB0E119197A746BEE1DD). The combined interactive shell line produced a compiler exception. After separating the source-load command, original TempleOS raised Drv::BlkRead before the decode entry marker. The decoder was not run.

The v3 probe split the previously verified base source (22,229 bytes) from the decoder/caller module (1,699 bytes). The original ISO and helper disk remained protected, and all three staged files matched their host bytes. After declining the install and tour prompts, ExeFile2("C:/TLMTEST.HC"); visibly produced a Drv::BlkRead exception before returning to the prompt. The small decoder module was never loaded and DECODE_STAGE_START, DECODE_ROUNDTRIP_OK, and DECODE_DONE were not observed. Because even the known base source failed to load in this run, the result is a guest file-loading diagnostic, not a decoder pass or failure.

## Runtime and integrity

- Guest: original TempleOS v5.03.
- Emulator: QEMU 11.1.3 TCG, one virtual CPU, 768 MiB; guest networking disabled.
- ISO: mounted read-only; SHA-256 after run 3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b, unchanged.
- Preserved FAT32 helper base: SHA-256 after run 7d9407db8fedf1a4518568663df2c9a49ec01f6133748543d9d1c78b12fa4695, unchanged.
- v3 disposable overlay: SHA-256 1c1fdf8e4cd9428b041601a8b836b6073b2b3c870cfdf7187f57f33658ee4476; qemu-img check passed.
- All v3 staged files had exact raw FAT readback. The stage manifest reports mirrored FATs equal.
- QEMU shut down cleanly and no TERI QEMU or TempleOS HMP proxy process remained.

## Interpretation and limits

The earlier successful five-token greedy generation and token/context boundary checks remain valid. Those results verify native token IDs and model computation; they do not establish conversion of generated token IDs back to user-facing text. No tokenizer decode marker was reached in this campaign. No training, validation, or final-evaluation data was read, and no historical TERRY weights were loaded.

## Next diagnostic

Resolve the Drv::BlkRead encountered while loading the staged base source and compare the guest storage/mount state with the earlier successful generation run. Once ExeFile2 returns from loading the base, load the small decoder module as a separate command and invoke ProbeDecodeCall on a later prompt. Require the guest-visible DECODE_ROUNDTRIP_OK bytes=5 and DECODE_DONE markers before claiming native decode support.
