# Compressed-domain operator screen v1

**Date:** 2026-12-03  
**Scope:** 11 synthetic matrix-representation families × 5 deterministic seeds = 55 controlled operator configurations.
**Command:** `.venv\Scripts\python.exe experiments\compressed-operator-screen-v1-2026-12-03\run_operator_screen.py`
**Script SHA-256:** `E8AFB01D4E0B88229976266CCA9C656501001D1901CB808B19EE8CE086764EF3`
**Runtime:** Python 3.11.9, NumPy 2.2.6, Windows-10-10.0.26300-SP0, logical CPUs reported: 16.

## Method

Each case constructs a deterministic `128×128` float32 operator from its named representation, serializes the representation and metadata as a compressed NPZ container, decodes it, and compares a direct representation-specific operator with a dense float32 matrix reference over 64 input vectors. Encoding, decoding, dense matmul, and direct-operator times are medians of repeated host measurements. BLAS thread environment variables are set to one before NumPy import.

The 11 families are: dense_control, repeated_row, repeated_column, block_diagonal, low_rank, kronecker, circulant, diagonal_plus_low_rank, sparse_10pct, weighted_column_dictionary, shared_block_dictionary.

## Results by family

| Family | Cases | Median serialized bytes | Median dense/direct ratio | Median max absolute delta | Max estimated live array bytes |
|---|---:|---:|---:|---:|---:|
| dense_control | 5 | 61203 | 0.993× | 0 | 327,680 |
| repeated_row | 5 | 8420 | 1.996× | 1.34e-05 | 184,576 |
| repeated_column | 5 | 8436 | 0.187× | 2.29e-05 | 184,576 |
| block_diagonal | 5 | 4353 | 0.308× | 1.91e-06 | 204,800 |
| low_rank | 5 | 15903 | 1.789× | 9.16e-05 | 200,704 |
| kronecker | 5 | 1963 | 0.225× | 2.48e-05 | 199,168 |
| circulant | 5 | 1056 | 0.152× | 2.67e-05 | 295,936 |
| diagonal_plus_low_rank | 5 | 9080 | 1.216× | 9.16e-05 | 183,296 |
| sparse_10pct | 5 | 8785 | 0.016× | 2.86e-06 | 609,792 |
| weighted_column_dictionary | 5 | 9171 | 0.095× | 3.05e-05 | 185,600 |
| shared_block_dictionary | 5 | 1764 | 0.301× | 1.91e-06 | 198,688 |

## Interpretation and limits

All 55 outputs met the predeclared absolute tolerance `0.0005` against their own dense matrix constructions. This is numerical/operator evidence only. The matrices were generated from their corresponding structured factors; this does not show that arbitrary dense weights can be compressed losslessly, nor that a trained model retains task quality under a structured parameterization.

Serialized size is the actual compressed NPZ container size for the stored arrays plus small family metadata. It does not include a production model header, optimizer state, code, tokenizer, or runtime. The memory column is a tracked NumPy-array estimate, not process peak RSS; it excludes Python/NumPy overhead and some transient allocator behavior. Timing is a small host microbenchmark over a batched matrix operation and is not full-model inference, training throughput, TempleOS performance, or a portable speed claim.

No language-model training, checkpoint loading, dataset reading, final evaluation, native HolyC execution, or candidate promotion occurred in this screen. Direct execution on compressed representations was measured on the host only.

## Reproduction artifacts

- `results.json`: complete per-configuration measurements and environment.
- `results.csv`: tabular per-configuration measurements.
- `run_operator_screen.py`: deterministic generator, serializer, reference and direct kernels.
