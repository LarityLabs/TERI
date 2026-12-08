[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')]
    [string] $RunName,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$')]
    [string] $CommandEvidenceName
)

$ErrorActionPreference = 'Stop'
$workspaceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..')).TrimEnd('\')
$canonicalRoot = [IO.Path]::GetFullPath('.').TrimEnd('\')
if (-not [string]::Equals($workspaceRoot, $canonicalRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw "This input helper must run in the canonical TERI workspace $canonicalRoot. Resolved root: $workspaceRoot"
}

$runRoot = Join-Path $workspaceRoot "experiments\native-templeos-dev\runs\$RunName"
$evidenceRoot = Join-Path $runRoot 'evidence'
$commandPath = Join-Path $evidenceRoot "$CommandEvidenceName-command.txt"
$keymapPath = Join-Path $evidenceRoot "$CommandEvidenceName-keymap.txt"
if (-not (Test-Path -LiteralPath $commandPath -PathType Leaf)) {
    throw "Command evidence file does not exist: $commandPath"
}
$command = [IO.File]::ReadAllText($commandPath).TrimEnd("`r", "`n")
if (-not $command -or $command -match '[\r\n\x00]') { throw 'Command text must be one nonempty line.' }

$punctuation = @{
    ' ' = 'spc'; ';' = 'semicolon'; ':' = 'shift-semicolon'; '=' = 'equal'
    '(' = 'shift-9'; ')' = 'shift-0'; '"' = 'shift-apostrophe'; '/' = 'slash'
    '.' = 'dot'; ',' = 'comma'; '&' = 'shift-7'; '*' = 'shift-8'; '%' = 'shift-5'
    '^' = 'shift-6'; '+' = 'shift-equal'; '{' = 'shift-bracket_left'
    '}' = 'shift-bracket_right'; '[' = 'bracket_left'; ']' = 'bracket_right'
    '_' = 'shift-minus'; '<' = 'shift-comma'; '>' = 'shift-dot'; '!' = 'shift-1'
    '-' = 'minus'
}

$keys = [System.Collections.Generic.List[string]]::new()
foreach ($character in $command.ToCharArray()) {
    $value = [string]$character
    if ($value -cmatch '^[A-Z]$') {
        $key = 'shift-' + $value.ToLowerInvariant()
    }
    elseif ($value -cmatch '^[a-z0-9]$') {
        $key = $value
    }
    elseif ($punctuation.ContainsKey($value)) {
        $key = $punctuation[$value]
    }
    else {
        throw "No TempleOS/QEMU key mapping for character: $value"
    }
    $keys.Add($key)
}

$textHash = (Get-FileHash -LiteralPath $commandPath -Algorithm SHA256).Hash.ToUpperInvariant()
$keymap = @(
    "command_file=$([IO.Path]::GetFileName($commandPath))"
    "command_sha256=$textHash"
    "character_count=$($command.Length)"
    "key_count=$($keys.Count)"
    'hold_ms=100'
    'inter_key_delay_ms=250 (runner default)'
    ($keys -join ' ')
) -join [Environment]::NewLine
Set-Content -LiteralPath $keymapPath -Value $keymap -Encoding utf8

$runnerPath = Join-Path $workspaceRoot 'tools\templeos\Invoke-TeriTempleOSDevRun.ps1'
& $runnerPath -Action SendKeys -RunName $RunName -KeySequence ($keys -join ',')
