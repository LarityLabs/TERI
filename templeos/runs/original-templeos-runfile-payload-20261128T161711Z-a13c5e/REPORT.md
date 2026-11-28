# Helper staging stopped before QEMU — 2026-11-28

The first helper-chain staging script failed before VM launch. It wrote helper/FAT data only to a new QCOW2 overlay, then attempted `struct.pack_into` on immutable bytes returned by NBD. The exact exception was `TypeError: argument must be read-write bytes-like object, not bytes` while updating the root directory entry. The corrected script wraps that root data in `bytearray` and is preserved in the following run folder.

No QEMU guest ran; no guest file was created or executed. QEMU-NBD PID 33100 was stopped and is absent. The partial overlay is preserved and `qemu-img check` reported no errors. The reusable FAT32 raw backing remains unchanged at SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`. Full exception: `evidence/staging-failure.txt`; hashes: `evidence/post-staging-failure-hashes.json`; overlay check: `evidence/qcow2-check-after-staging-failure.txt`.
