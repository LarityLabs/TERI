# TERIModel v1

TERIModel is the versioned weight container used for new model exports. The historical `terry.bin` remains a raw twelve-tensor FP64 stream without a header or checksum. It is preserved as a baseline artifact and is not a TERIModel file.

## Header

Every TERIModel v1 file starts with an exactly 80-byte header. Multibyte integers use little-endian encoding. Reserved bytes must be zero.

| Offset | Width | Field | Required value or meaning |
| ---: | ---: | --- | --- |
| 0 | 8 | Magic | `TERI\r\n\x1a\n` |
| 8 | 2 | Version | `1` |
| 10 | 2 | Header size | `80` |
| 12 | 1 | Dtype code | `1` for IEEE FP32 little-endian, `2` for IEEE FP64 little-endian |
| 13 | 1 | Architecture code | `1` = single-layer, single-head decoder transformer v1 |
| 14 | 1 | Tokenizer code | `0` = external/unspecified; `1` = ASCII-128 with bytes above 127 mapped to `?` |
| 15 | 1 | Reserved | Zero |
| 16 | 4 | Vocabulary size | Positive `u32` |
| 20 | 4 | Embedding dimension | Positive `u32` |
| 24 | 4 | Context length | Positive `u32` |
| 28 | 4 | Feed-forward dimension | Positive `u32` |
| 32 | 8 | Parameter count | `u64`, equal to the architecture formula below |
| 40 | 8 | Payload size | `u64`, equal to parameter count times bytes per parameter |
| 48 | 32 | Payload SHA-256 | Digest of payload bytes only |

The file must contain exactly `80 + payload_size` bytes. Architecture code 1 specifies learned token and position embeddings, one causal self-attention block, residual attention and feed-forward paths, a ReLU feed-forward layer, and a vocabulary projection. The architecture is one layer and one attention head; v1 has no normalization layer. Tokenizer code 0 is for test fixtures or separately specified tokenizers. Code 1 reproduces the archived 128-value byte mapping and requires `vocab_size=128`: input bytes 0–127 map to the same token ID and bytes 128–255 map to `?` (token 63). `TLMTokenizer.HC` implements this encoder and decoder; the mapping is lossy for non-ASCII input, while ASCII round-trips byte-for-byte. The reader rejects unknown architecture, tokenizer, version, or dtype codes, an incompatible tokenizer/vocabulary pair, a nonzero reserved byte, inconsistent dimensions or counts, truncation, trailing data, and a payload digest mismatch.

## Payload

The payload is a contiguous row-major sequence of tensors in this order.

1. `e` with shape `[vocab_size, embed_dim]`
2. `pos` with shape `[context_len, embed_dim]`
3. `q.weight` with shape `[embed_dim, embed_dim]`
4. `k.weight` with shape `[embed_dim, embed_dim]`
5. `v.weight` with shape `[embed_dim, embed_dim]`
6. `o.weight` with shape `[embed_dim, embed_dim]`
7. `f.weight` with shape `[ff_dim, embed_dim]`
8. `f.bias` with shape `[ff_dim]`
9. `g.weight` with shape `[embed_dim, ff_dim]`
10. `g.bias` with shape `[embed_dim]`
11. `out.weight` with shape `[vocab_size, embed_dim]`
12. `out.bias` with shape `[vocab_size]`

The total parameter count is

```text
2 * vocab_size * embed_dim
+ context_len * embed_dim
+ 4 * embed_dim * embed_dim
+ 2 * embed_dim * ff_dim
+ ff_dim + embed_dim + vocab_size
```

For the preserved TERRY v0.0.3 dimensions (`vocab_size=128`, `embed_dim=128`, `context_len=64`, `ff_dim=256`) this formula gives 172,544 parameters. The FP32 payload is 690,176 bytes and the complete file is 690,256 bytes. FP64 uses twice the payload size.

## Tooling

`tools/teri_model.py` uses Python, PyTorch, and NumPy for checkpoint packing. Checkpoints are loaded with `weights_only=True`. Treat input checkpoints as trusted project artifacts.

Pack an FP32 model from the preserved checkpoint.

```powershell
python tools/teri_model.py pack `
  --checkpoint baseline/TERRY-v003/checkpoint.pt `
  --output experiments/m1-format-smoke/TERRY-v003-fp32.teri `
  --dtype fp32 `
  --tokenizer-code 1 `
  --force
```

Inspect a model file and validate its header, exact length, and checksum.

```powershell
python tools/teri_model.py inspect --model experiments/m1-format-smoke/TERRY-v003-fp32.teri
```

Verify the same model and compare its payload with a trusted checkpoint after converting that checkpoint to the model file's dtype.

```powershell
python tools/teri_model.py verify `
  --model experiments/m1-format-smoke/TERRY-v003-fp32.teri `
  --checkpoint baseline/TERRY-v003/checkpoint.pt
```

The pack command refuses to replace an existing output unless `--force` is supplied. It writes a temporary file in the destination directory, checks the completed container, flushes it, then atomically replaces the destination. The Python tests exercise header fields, dimensions, shape and dtype checks, exact serialization, payload corruption, truncation, trailing data, and overwrite protection.

The HolyC reader caps vocabulary at 1,024, embedding at 512, context at 256, feed-forward width at 2,048, and total parameters at 50 million. These are implementation limits, not architecture-quality targets. `templeos/src/TLMModelV1.HC` validates the v1 header, exact file size, dimensions, payload SHA-256, and finite weights, then runs last-position inference. `templeos/src/TLMGeneration.HC` adds bounded generation, greedy or seeded temperature sampling, top-k, top-p, repetition penalty, and token stop conditions. FP32 and FP64 parity, a separate small-dimension fixture, malformed files, boundary cases, and deterministic sampling have been exercised under Aiwnios on Windows. Original TempleOS v5.03 also has a verified bounded model-load, forward, five-token generation, one five-byte decode round-trip, and one generation-to-decoded-bytes fixture; see [TempleOS compatibility results](TEMPLEOS_COMPATIBILITY.md). Those guest fixtures do not establish broad tokenizer behavior, useful language output, native training, or checkpoint persistence. The container checksum detects accidental or unsophisticated corruption; it does not add a signature or authenticate model provenance.
