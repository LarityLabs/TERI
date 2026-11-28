# Original TempleOS inference continuation

**Status:** failed before model loading; no inference verified.

**Target:** original TempleOS v5.03, run in QEMU 11.1.3 with TCG, 768 MiB, one virtual CPU, and networking disabled.

**Checkpoint under test:** preserved historical TERRY v0.0.3 checkpoint, used as local research evidence. The clean-room v2 model was not tested in original TempleOS in this attempt.

The host verifier confirmed that the existing FP32 TERIModel v1 export exactly matched the preserved checkpoint payload before staging. The guest probe was intended to load that model, encode the ASCII prompt `Hello`, compute logits, and print a next-token result. The guest did not reach its first probe marker. TempleOS showed a HolyC parser exception containing `Undefined identifier at "::"`, followed by `#UD Invalid Opcode` in its debugger. A separate `#include` attempt raised through guest file-read and lexer frames. No model file read, decoded token IDs, logits, next-token ID, or generated output was verified.

The original checkpoint, TERIModel export, TERRY archive, TempleOS ISO, and raw helper backing image retained their pre-run hashes. QEMU shut down cleanly. Disposable overlays were used for each attempt. The failure does not negate the separate Aiwnios results and is not evidence of original TempleOS inference.

The next bounded work is to isolate the first parser-incompatible construct with small syntax-only fragments and independently test ordinary guest file reads from the helper volume. Resume model loading only after both checks pass. Do not treat host-expected `Hello` token IDs as guest output.

Detailed local captures and command records are retained separately; this public summary omits machine-local paths and VM captures.
