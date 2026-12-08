# Host FAT32 QCOW2 overlay stager smoke

Date: 2026-11-29  
Status: **Host-side staging and verification passed. No TempleOS guest was launched.**

## Implemented utility

Reusable stager: `tools/templeos/Stage-TeriFat32Overlay.py`  
SHA-256: `F71C095D8FD8F4285E7FFE8DAB445A8325DADCED64C5A0D363AFFF4FC7BB297B`

The utility accepts an existing QCOW2 overlay and one or more explicitly named source files. It verifies the overlay is inside `.\experiments\host-fat32-overlay-stager-smoke-2026-11-29\evidence\fat32-stage-manifest.json
```

Result: two root entries at offsets 32 and 64; FAT32 root cluster 2; first clusters 6 and 7; both files occupy one cluster. Post-stage FAT mirrors were equal, file bytes and hashes matched exactly, and `qemu-img check` reported no errors. Manifest: `evidence/fat32-stage-manifest.json`.

| Artifact | SHA-256 |
|---|---|
| Preserved `helper-fat32.raw` before and after | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |
| Fresh overlay before | `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85` |
| Fresh overlay after | `DCA4F0FC7C5B3487D7CE610194567E53CE2EED517B8616CA6CBFCF622AB5DE59` |
| `ALPHA.TXT` | `8E6E4DCDBF015D2714C66F9F13B69E2EAABE54A52F7B97C894264E04D1FDFCBD` |
| `BETA.BIN` | `46D7C9E30F06774EE03AF126B95C971F6FE6CC8B70ED27377BD4495B72B9B20A` |

Evidence includes before/after hashes, image creation/check output, manifest, stager console, and an overwrite-refusal check. Repeating the stage request for `ALPHA   TXT` exited 2 with `Refusing to overwrite existing root alias`; the overlay hash stayed `DCA4F0FC7C5B3487D7CE610194567E53CE2EED517B8616CA6CBFCF622AB5DE59`. The qemu-nbd child was gone after each utility invocation.

## Scope and limitations

This was a bounded host-only smoke with two tiny files on one fresh overlay. It did not boot or launch `qemu-system`, original TempleOS, Aiwnios, or any guest process. It did not touch the ISO or write to the raw backing image. The base file's SHA-256 matched before and after.

Root-directory extension is not implemented; staging requires existing root directory entries and free clusters. The utility supports explicit uppercase padded FAT 8.3 aliases, files up to 16 MiB each and 32 MiB total. This proves host-side QCOW2/FAT writes and exact host readback only; it does not prove that TempleOS can read the staged files. A failure during block writes may leave a partially modified overlay, so use a disposable fresh overlay for each staging attempt. Use `helper-overlay-final.qcow2` and its manifest as the passing record.
