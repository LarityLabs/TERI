# Original TempleOS startup automation source audit

**Status: host-only source audit; startup automation remains unqualified.** No QEMU or QEMU-NBD process was launched for this audit. No kernel or historical run evidence was changed.

## Finding

Pinned TempleOS v5.03 source documents an existing user-space startup route suitable for a disposable, installed development disk:

1. `Kernel/KMain.HC` calls `ExeFile("StartOS")` during Adam initialization.
2. `StartOS.HC` configures the user environment and includes `~/MakeHome`.
3. The distributed `MakeHome.HC` explains that `/Home` can override root defaults, then includes `~/HomeSys`.
4. The distributed `HomeSys.HC` defines `StartUpTasks`; it starts two user tasks and sends the first one `Cd;#include "Once";`.
5. The distributed `Once.HC` says it is executed by the first terminal at startup and is intended to be customized in `/Home`. Its default contents prompt on DVD boot, so a test image would need a reviewed `/Home/Once.HC` override. A single harmless test can be called there without changing the kernel.

This makes automatic execution technically plausible and source-supported. It is not guest-verified here. A test can expose a native result by writing a small status file to the writable guest root with TempleOS `FileWrite`; an earlier original-TempleOS run proved `FileWrite` plus `FileRead` readback for a staged file. That prior run invoked `RunFile` manually, so it does not establish that `/Home/Once.HC` runs automatically or that a result survives a restart.

## Source provenance and hashes

Source URLs below are pinned to `cia-foundation/TempleOS` commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`. Byte counts and SHA-256 values are from `research/clean-room-templeos-2026-11-28-v2/source_inventory.csv`.

| Source | Lines relevant to the audit | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`Kernel/KMain.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KMain.HC) | `ExeFile("StartOS")`; then Adam server mode | 6,011 | `f87bd7c1401f0c77a91c7add691c2270d569709d3a9734a21568a492d7244f5b` |
| [`StartOS.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/StartOS.HC) | lines 1–2, 38–42: boot execution; includes `~/MakeHome` | 1,158 | `501a463128ce77b66668a9ed8adbcfdc7da71db2bbf3d857534378da71990346` |
| [`MakeHome.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/MakeHome.HC) | lines 2–3, 7–12: `/Home` overrides; includes `~/HomeSys` | 427 | `43264ae37cea1c00d5720fb935925111c465a4505fd5a82c8458edd3e348bc6d` |
| [`HomeSys.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/HomeSys.HC) | lines 20–34: `StartUpTasks`, starts users, includes `Once` in first user | 745 | `0ceb6445e7425f3f9e5d6e8214cd4b4e5ef1c6c412c4ec82d98f12a5b3cfd5e7` |
| [`Once.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Once.HC) | lines 1–7: `/Home` customization and first-terminal startup; lines 11–49: prompts by boot source | 1,151 | `7e49ca2817c8b712fedc9739d13e7c94a6091d431f796805f4ea2095f40ce161` |
| [`Adam/Opt/Boot/BootHD.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/Opt/Boot/BootHD.HC) | boot loader reads kernel blocks and jumps to kernel startup | 1,962 | `b7616832b04bb2aa310d0581e3f21d3e2bc7f5a108c05bed409eb2b77d58faa1` |
| [`Adam/Opt/Boot/BootHDIns.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/Opt/Boot/BootHDIns.HC) | lines 15–48: installs boot loader and writes disk boot record | 1,548 | `d09d99354d967b0353d19b6dd1ac483bccc488278ea056fcefc2ed74092a84d7` |
| [`Doc/Install.DD`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Doc/Install.DD) | lines 1–8: install is live-CD guided; partition/format/boot-loader steps | 4,012 | `7326be57bdb948cfc55196d7f007a5b2b942d4e1a27f34caf1a9c975cf810c71` |

The source inventory marks these code files as provisional review candidates rather than rights-cleared TERI material. This audit uses them as attributed technical evidence only; it copies none of their code into TERI.

## Existing evidence and its limits

- `experiments/native-templeos-dev/runs/native-harness-verify-20261129a/host-validation-result.json` says `guest_launched: false`; the recorded base is `helper-fat32.raw`, not an installed TempleOS system disk. Its ISO and raw helper hashes match before and after; the fresh 64 MiB QCOW2 overlay passes `qemu-img check`.
- `templeos/runs/original-templeos-runfile-payload-20261128T162048Z-c42e81/evidence/guest-transcript.txt` records a manually submitted `RunFile("C:/ISOPROBE.HC");`; the helper reported `FILEWRITE_OK`, exact readback, `Hello, World!`, and returned. This validates an interactive run and native file operations only.
- The two 128 MiB raw images under `templeos/runs/original-templeos-writable-disk-*` were disposable install/partition experiments. Their reports explicitly stop before confirming a finished install and warn that displayed completion was unclear. They are not established as bootable development disks and must not be assumed to be suitable inputs.
- `templeos/NATIVE_DEV_WORKFLOW.md` currently describes the helper-disk harness and says guest startup automation is unverified. It correctly says the existing harness does not auto-run a guest startup script.

## Smallest next host-only proof

Before another guest run, identify or create a **separate, disposable, successfully installed** TempleOS v5.03 system disk candidate from an already permitted source; compute and record its size/hash; verify it is distinct from the preserved ISO and helper disk; and confirm it contains the expected TempleOS boot and `/Home` filesystem structures using read-only host inspection. Do not reuse the two incomplete 128 MiB attempts without positive inspection. Then prepare a fresh overlay and stage a minimal `/Home/Once.HC` plus a unique result filename in that overlay. Validate that only the new overlay differs and retain exact file bytes/hashes. This is host-side setup evidence only; a later original-TempleOS guest run is still required to establish automatic execution and result-file readback.

## Exact audit commands and tool versions

Commands were run from the repository root in PowerShell with `login:false`:

```powershell
Get-Content 'templeos/NATIVE_DEV_WORKFLOW.md'
Get-Content 'tools/templeos/Invoke-TeriTempleOSDevRun.ps1'
git status --short --branch
$csv = Import-Csv 'research/clean-room-templeos-2026-11-28-v2/source_inventory.csv'
$csv | Where-Object { $_.path -in @('Kernel/KMain.HC','StartOS.HC','MakeHome.HC','HomeSys.HC','HomeWrappers.HC','Once.HC','Adam/Opt/Boot/BootHD.HC','Adam/Opt/Boot/BootHDIns.HC','Doc/Install.DD') }
Get-ChildItem 'templeos' -Recurse -File -Include *.raw,*.img,*.qcow2
Get-Content 'templeos/runs/original-templeos-writable-disk-20261128T052216-f6c2a1/REPORT.md'
Get-Content 'templeos/runs/original-templeos-writable-disk-20261128T054137-c81b7e/REPORT.md'
Get-Content 'templeos/runs/original-templeos-runfile-payload-20261128T162048Z-c42e81/evidence/guest-transcript.txt'
Get-FileHash 'templeos/NATIVE_DEV_WORKFLOW.md','tools/templeos/Invoke-TeriTempleOSDevRun.ps1','experiments/native-templeos-dev/runs/native-harness-verify-20261129a/host-validation-result.json','templeos/runs/original-templeos-runfile-payload-20261128T162048Z-c42e81/evidence/guest-transcript.txt' -Algorithm SHA256
```

Primary source text was inspected at the exact raw URLs in the table. The only network command used to check content-type availability was `curl.exe -L --silent --show-error '<pinned raw URL>' | Select-String -Pattern 'StartOS|MakeHome|RunFile|Home|server|Shell|include|ExeFile' -Context 1,1`; this did not write any source files into the workspace. The source inventory was used for pinned commit, byte counts and hashes.

Host tools: Windows PowerShell `7.6.9`; curl `8.23.0`; the prior harness record identifies QEMU `11.1.3`. The audit itself used no QEMU tools.

Local artifact SHA-256:

```text
98789c3578552a0d3eb0e24ca349ed300f97bab5bc75a84c713bb836cc49e652  templeos/NATIVE_DEV_WORKFLOW.md
4e9b7587323bef724d312ac6fef1dd72d2c3d52c58ebbbb5de488f76b2647c67  tools/templeos/Invoke-TeriTempleOSDevRun.ps1
0656d045fb9c30665adf9a53c215fe2b2ae681d7066f07b72c8eae72358035c9  experiments/native-templeos-dev/runs/native-harness-verify-20261129a/host-validation-result.json
9581aca196a8951c09ed796f68dc0dc4463bf927751a953b869bf674b600805f  templeos/runs/original-templeos-runfile-payload-20261128T162048Z-c42e81/evidence/guest-transcript.txt
```

## Unsupported assumptions and remaining gates

- Source comments and call flow support that `/Home/Once.HC` is executed by the first terminal at startup, but the override behavior has not been exercised on this VM image.
- `FileWrite` and `FileRead` worked for an interactive guest probe, but the startup hook has not written a result file, nor has the result been retrieved and matched after shutdown.
- The `D:` system drive letter, write permissions, valid custom `/Home/Once.HC` content, and behavior of a replacement `Once` without the normal DVD prompts remain to be confirmed on an installed disposable disk.
- The existing development harness targets the FAT32 helper disk and does not accept a prepared bootable-system-disk input. Extending that harness or adding disk staging now would be premature without a verified candidate disk and a bounded mount/staging proof.
- No startup automation qualification, kernel change, TERI model test, or inference capability is established by this source audit.
