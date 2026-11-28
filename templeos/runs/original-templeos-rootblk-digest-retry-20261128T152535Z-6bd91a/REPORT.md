# Original TempleOS Joliet root-block digest retry

**Outcome: root-block digest matched; directory-record check failed because the helper scanner is one byte late. No payload was read.** This is a bounded raw-block experiment on original TempleOS V5.03, not evidence of stock Joliet file support.

## Run and protections

Run folder: `original-templeos-rootblk-digest-retry-20261128T152535Z-6bd91a`. QEMU 11.1.3 booted with TCG, `-net none`, and 768 MiB RAM. The original TempleOS ISO and secondary Joliet ISO were both `readonly=on`. The only writable device was a fresh QCOW2 overlay over the previously validated FAT32 helper raw base. No guest format, partition, or media-write command was issued. The exact QEMU invocation is in `evidence/qemu-command.txt`.

The helper source is 1,273 bytes, SHA-256 `0EC5C44B44813094B7346E3DA934D8EB3B276DBF155579222DFAE0D290CD7C4F`. Host stage validation read it back exactly from the fresh overlay; writes were confined to the overlay and the raw base was opened read-only. See `evidence/helper-overlay-stage-validation.json`.

## Guest mapping and commands

The guest mounted C: as FAT32 from ATA device 1, then U: from ATARep device 3. The final drive report visibly showed U as ISO9660 ATAPI, Base0 `0x0170`, Base1 `0x0374`, Unit 1, matching the secondary Joliet CD. Prompt-by-prompt captures are in `evidence/*mount*.png`, `evidence/u-atarep-results.png`, and `evidence/u-mount-selection-result.png`.

The one submitted readback preflight was the exact no-`else` `FileRead` command in `evidence/preflight-command.txt`. It returned `SIZE=1273 PREFIX=U0 IsoProbe()`. The one submitted helper invocation was `RunFile("C:/ISOPROBE.HC");`, staged in `evidence/runfile-staged.png` and captured after execution in `evidence/runfile-result.png`.

Visible guest output:

```text
FNV_TEST_OK
ISO_META fs=3 root=220000 spc=4
BLOCK_FNV64=B82532294E6D8BDA
BLOCK_FNV_MATCH
HELLO_RECORD_NOT_FOUND
```

`root=0x220000` reflects the pinned Joliet descriptor structure offset mismatch already documented in the source audit. The helper did not derive its block offset from that field: after `DskCacheInvalidate` and `spc==4`, it called `BlkRead(dv,dir,96,4)`, then hashed the 2,048-byte buffer. The guest FNV-1a64 matched the host value `B82532294E6D8BDA` for bytes `[24*2048:25*2048]`. The host SHA-256 of that block is `86893401FEFBD4C043869905EE004112E06C02485C8CB423880E57DCAE7B8699`; the guest did not compute SHA-256. The matching 64-bit digest is strong evidence that the guest buffer held the host-validated root block, with the usual collision limitation of a non-cryptographic digest.

The record scan itself did not pass. A read-only host audit of the actual helper and saved host block found an off-by-one in the Joliet filename comparison: ISO record offset 68 stores the identifier length at `o+32`, but the identifier begins at `o+33`; the helper starts comparisons at `o+34`. Thus it tests `0x48` (`H`) where it expects a zero high byte. Its `;` and version checks are also one byte late. This explains `HELLO_RECORD_NOT_FOUND` despite the matching full-block FNV. Exact byte offsets are in `evidence/helper-scan-offset-audit.json`. A corrected host scan of the same saved block confirms `HELLO.HC;1` at offset 68, extent 25, and size 25; `evidence/corrected-host-record-scan.json` records the byte comparisons. No guest directory-record assertion passed, and the helper did not read the file extent or payload.

## Shutdown and integrity

QEMU PID 8752 exited after HMP `quit` and is absent. `evidence/input-hashes-before-qemu.json` and `evidence/input-hashes-after-qemu.json` match for all five inputs: TempleOS ISO (17,346,560 bytes; SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`), Joliet ISO (53,248 bytes; `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`), FAT32 raw backing (67,108,864 bytes; `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`), helper, and fresh overlay (393,216 bytes; `FAE68E0C549D7A78F2B51D7EADC71E59CBD1767DA584E725EF361D11BB7637F2`). `qemu-img check` reported no errors.

This run demonstrates a matching custom root-block digest under the stated guest mapping. It does not demonstrate that the helper found the Joliet filename, read `HELLO.HC`, compiled or executed it, or that stock TempleOS supports Joliet file access. No retry or payload read was made.


