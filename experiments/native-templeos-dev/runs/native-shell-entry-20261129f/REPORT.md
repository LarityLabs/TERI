# One-key TempleOS install-prompt response

Date: 2026-11-29 (America/New_York)

On a fresh original TempleOS v5.03 run, the wrapper sent one HMP `n` while the guest displayed its install prompt. The screenshot visibly showed `NO` and the following “Take Tour?” prompt (`evidence/after-decline.png`, SHA-256 `D1884AA0299D7A92AC1A323059066CE2A9AB736A9CA1FF020A0929FA7FB4DE1A`). The command confirmed guest-visible input, but this run did not proceed to the shell.

QEMU shut down cleanly through HMP. The ISO and helper base hashes were unchanged; the overlay passed `qemu-img check` and remained unchanged at SHA-256 `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85`. No source file, model, or checkpoint was loaded.
