# Original TempleOS shell input and arithmetic smoke

Date: 2026-11-29 (America/New_York)

This fresh run used a new QCOW2 overlay over the preserved FAT32 helper disk and the original TempleOS v5.03 ISO. The ISO remained read-only and guest networking was disabled. After waiting for the visible install prompt, a single `n` visibly declined installation; a second `n` declined the optional tour and exposed the `T:/Home>` prompt. One early `n` sent before the guest reached its prompt was ignored during boot; no result was inferred from that capture.

At the visible prompt, the guest received `Print(1+1);`. `evidence/print-arithmetic.png` (SHA-256 `30AD5E41D1BFE64DEE6669F32BB382BEF6AFA89A170FA329131E30DABC5345E2`) shows the submitted statement, output `2`, and return to `T:/Home>`. This verifies one harmless original TempleOS shell statement and HMP key delivery. It does not establish file loading, TERI model loading, tokenization, neural forward inference, or generation.

`Stop` completed through HMP and `Finalize` passed. The ISO SHA-256 remained `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`; the helper base remained `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`. The overlay passed `qemu-img check` and remained unchanged at `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85`.
