[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet(1024, 4096, 8192, 10000, 10108, 10112)]
    [int] $Size,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')]
    [string] $RunName
)

$ErrorActionPreference = 'Stop'
$workspaceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..')).TrimEnd('\')
$canonicalRoot = [IO.Path]::GetFullPath('.').TrimEnd('\')
if (-not [string]::Equals($workspaceRoot, $canonicalRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw "This probe runner must run in the canonical TERI workspace $canonicalRoot. Resolved root: $workspaceRoot"
}

$inputPath = Join-Path $PSScriptRoot "inputs\PROBE-$Size.BIN"
$runRoot = Join-Path $workspaceRoot "experiments\native-templeos-dev\runs\$RunName"
$evidenceRoot = Join-Path $runRoot 'evidence'
$runner = Join-Path $workspaceRoot 'tools\templeos\Invoke-TeriTempleOSDevRun.ps1'
$python = Join-Path $workspaceRoot '.venv\Scripts\python.exe'
$stage = Join-Path $workspaceRoot 'tools\templeos\Stage-TeriFat32Overlay.py'
$qemuImg = Join-Path $workspaceRoot 'toolchain\msys64\ucrt64\bin\qemu-img.exe'
$verifierSource = Join-Path $workspaceRoot 'experiments\native-templeos-dev\runs\original-fileread-1024-v1-20261203\tools\verify_raw_payload.py'

foreach ($path in @($inputPath, $runner, $python, $stage, $qemuImg, $verifierSource)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Required probe input/tool missing: $path" }
}

& $runner -Action Prepare -RunName $RunName | Out-Null

$overlay = Join-Path $runRoot 'helper-overlay.qcow2'
$stageManifest = Join-Path $evidenceRoot 'stage-manifest.json'
& $python $stage --overlay $overlay --manifest $stageManifest --file "PROBE   BIN=$inputPath" | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'FAT32 overlay stage/readback failed.' }

$toolsRoot = Join-Path $runRoot 'tools'
New-Item -ItemType Directory -Path $toolsRoot | Out-Null
$verifier = Join-Path $toolsRoot 'verify_raw_payload.py'
Copy-Item -LiteralPath $verifierSource -Destination $verifier
$rawReadback = Join-Path $evidenceRoot 'helper-overlay-readback.raw'
& $qemuImg convert -f qcow2 -O raw $overlay $rawReadback
if ($LASTEXITCODE -ne 0) { throw 'QCOW2 to raw verification export failed.' }

$readbackJsonPath = Join-Path $evidenceRoot 'raw-fat-readback.json'
& $python $verifier $rawReadback $inputPath 'PROBE   BIN' | Set-Content -LiteralPath $readbackJsonPath -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw 'Independent raw FAT32 payload readback failed.' }
$readback = Get-Content -LiteralPath $readbackJsonPath -Raw | ConvertFrom-Json
if (-not $readback.readback_exact -or [int]$readback.payload_size -ne $Size) {
    throw 'Independent raw readback did not match the selected probe size and bytes.'
}

$record = @(
    "workspace=$workspaceRoot"
    "run_name=$RunName"
    "size_bytes=$Size"
    "payload_path=$inputPath"
    "payload_sha256=$($readback.payload_sha256)"
    "payload_fnv1a64=$($readback.fnv1a64)"
    "prefix_hex=$($readback.prefix_hex)"
    "raw_readback_exact=$($readback.readback_exact)"
    'mount_and_guest_read_are_not_yet_verified=true'
) -join [Environment]::NewLine
Set-Content -LiteralPath (Join-Path $evidenceRoot 'host-preboot-verification.txt') -Value $record -Encoding utf8

& $runner -Action Start -RunName $RunName
