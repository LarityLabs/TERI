# Tokenizer

The historical model uses byte values 0 through 127 as token IDs. Bytes above 127 are replaced with the ASCII question mark before training. The vocabulary has 128 entries and does not provide a reversible encoding for arbitrary source bytes.

No TERI tokenizer has been implemented. Comparisons between byte-level, subword, and HolyC-aware encodings remain planned. Any production tokenizer must have a native HolyC implementation and exact round-trip fixtures for its supported byte range.
