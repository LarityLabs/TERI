# Original TempleOS model v1 smoke — stopped before guest preflight

## Result

The run reached original TempleOS 5.03 under QEMU 11.1.3 with TCG and networking disabled. Host-side staging of the transient bundle and converted checkpoint into a fresh FAT32 QCOW2 overlay passed exact readback checks. TempleOS mounted the overlay as C: FAT32. The guest UI input path then timed out while staging the read-only file size check. No guest preflight result, model load, generation, or inference is established. `RunFile` was not submitted.

## Inputs and host validation

The unchanged checkpoint copy is `inputs/MODEL.TER`, 690,256 bytes, SHA-256 `66380B5E8EBF28134A3D18D602EB029F5E9FFFBA47872C6E8F8EE6FE8AFF4CE6`. The host parser verified TERIModel v1, 80-byte header, FP32, architecture 0, tokenizer 0, vocab/embed/context/ff 128/128/64/256, 172,544 parameters, and 690,176 payload bytes. No checkpoint was modified.

The run-only bundle `TLMTEST.HC` is 25,822 bytes, SHA-256 `00E96ACBF96604E60D446ACC399AEC212144D7C4CA57EA89160F687F71DC63AC`. Its source provenance and generated-only transformations are recorded in `evidence/bundle-source-transform-manifest.json`. Original sources and app harness remain unchanged. The bundle was concatenated in dependency order, include directives removed in copies, model paths changed only in copies to `C:/MODEL.TER`, and a last-function smoke wrapper plus header/reply-hex prints were generated.

The FAT32 staging script `tools/stage-model-and-bundle.py` added `TLMTEST.HC` and `MODEL.TER` entries to a new overlay based on the preserved raw FAT32 base. It preserved the existing ISOPROBE.HC entry, allocated independent chains, updated both FAT mirrors, and performed exact file-content readback. See `evidence/fat32-overlay-stage-validation.json`; `qemu-img check` before and after reports no errors.

The host Aiwnios compile/load preflight exited 0 with no HolyC syntax/compiler error. It emitted the known missing `T:/Headers.HH` and `God` startup diagnostics and no smoke markers, so it establishes compilation/loading only, not inference. Its isolated preflight copy changes the model path from C: to T:; the staged original bundle is unchanged.

## Guest attempt and shutdown

QEMU used the original TempleOS ISO read-only, the fresh QCOW2 overlay as the only writable disk, TCG, one vCPU, 768 MiB RAM, and `-net none`. The guest answered `n` to both the hard-drive install and tour prompts. `Mount;` assigned C to ATA device 1, the primary IDE hard drive (0x1F0/0x3F4, unit 0), and displayed C as FAT32.

After returning to `T:/Home>`, the CUA key-entry call for the one-command file-size check timed out before a screenshot or result could be captured. The command was not submitted with Return; partial keystrokes may remain in the input buffer. No guest preflight result is available, and no `RunFile` was sent. The VM was cleanly shut down through HMP; PID 26188 is absent. Before/after SHA-256 values match for the TempleOS ISO, raw FAT32 backing, overlay, bundle, and model copy.

## Conclusion and limits

This run establishes only host-side bundle/model staging and a successful TempleOS FAT32 mount. It does not establish guest file readability, model loading, inference, generated output, or native compatibility. The preserved checkpoint and original TempleOS ISO were not changed. No training, network access, or paid compute occurred.

Exact commands, stage validation, hashes, Aiwnios preflight log, and shutdown evidence are under `evidence/`; the staging script is under `tools/`.
