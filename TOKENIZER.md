# Tokenizer

TERI currently implements tokenizer code 1, an ASCII-128 byte tokenizer used by the historical baseline, the configuration-driven trainer, and the HolyC inference engine. Byte values 0 through 127 map to token IDs directly. Bytes above 127 are replaced with ASCII `?` (token ID 63) before training or inference, so this encoding is not reversible for arbitrary source bytes.

The implementation is deliberately small and has native HolyC support. It is not a learned or subword tokenizer, and it does not provide broad Unicode coverage. Any future tokenizer code must define its byte and Unicode behavior, ship equivalent Python and HolyC implementations, and include exact cross-runtime fixtures before it is used for a release model.
