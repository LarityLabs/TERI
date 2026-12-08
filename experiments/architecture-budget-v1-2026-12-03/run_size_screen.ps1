param([int]$MaxRuns = 12)

$ErrorActionPreference = 'Stop'
$experimentRoot = $PSScriptRoot
$projectRoot = (Resolve-Path (Join-Path $experimentRoot '..\..')).Path
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw "Pinned TERI venv Python not found: $python" }

$campaign = Get-Content -LiteralPath (Join-Path $experimentRoot 'campaign.json') -Raw | ConvertFrom-Json
$configs = @($campaign.runs | Select-Object -First $MaxRuns | ForEach-Object {
    $path = Join-Path $projectRoot $_.config_path
    if (!(Test-Path $path)) { throw "Campaign config missing: $path" }
    [pscustomobject]@{ Id = $_.id; Path = $path; Sha256 = $_.config_sha256 }
})
$rows = [System.Collections.Generic.List[object]]::new()
$summaryPath = Join-Path $experimentRoot 'run-summary.json'
$completed = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)

function Get-ProjectRelativePath([string]$path) {
    $base = [IO.Path]::GetFullPath($projectRoot).TrimEnd('\') + '\'
    $full = [IO.Path]::GetFullPath($path)
    if (!$full.StartsWith($base, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Evidence path is outside project root: $full"
    }
    return $full.Substring($base.Length).Replace('\', '/')
}

function Save-RunSummary {
    $summary = [pscustomobject]@{
        schema_version = 1
        campaign_id = $campaign.campaign_id
        completed_runs = @($rows | Where-Object status -eq 'completed').Count
        total_runs = $campaign.runs.Count
        runs = @($rows)
    }
    $summaryJson = $summary | ConvertTo-Json -Depth 100
    [IO.File]::WriteAllText($summaryPath, $summaryJson + "`n", [Text.UTF8Encoding]::new($false))
}

function Get-TrainerResult($payload) {
    if ($null -ne $payload.trainer_result) { return $payload.trainer_result }
    return $payload
}

if (Test-Path $summaryPath) {
    $previous = Get-Content -LiteralPath $summaryPath -Raw | ConvertFrom-Json
    if ($previous.campaign_id -ne $campaign.campaign_id) { throw 'Existing run summary belongs to another campaign' }
    foreach ($old in @($previous.runs)) {
        $expected = $campaign.runs | Where-Object id -eq $old.id | Select-Object -First 1
        if (!$expected -or $old.config_sha256 -ne $expected.config_sha256) { throw "Existing run $($old.id) no longer matches the prepared config" }
        if ($old.status -ne 'completed') {
            $oldRunDir = Join-Path $experimentRoot (Join-Path 'runs' $old.id)
            $oldOutput = Join-Path $oldRunDir 'stdout.json'
            $oldCheckpoint = Join-Path $oldRunDir 'checkpoints\checkpoint-100.pt'
            if (!(Test-Path $oldOutput) -or !(Test-Path $oldCheckpoint)) { throw "Existing run $($old.id) is incomplete; inspect its evidence before continuing" }
            $oldPayload = Get-Content -LiteralPath $oldOutput -Raw | ConvertFrom-Json
            $oldTrainer = Get-TrainerResult $oldPayload
            $oldHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $oldCheckpoint).Hash
            if ($oldTrainer.status -ne 'completed' -or $oldTrainer.checkpoint_sha256 -ne $oldHash) { throw "Existing run $($old.id) failed independent result/checkpoint reconciliation" }
            $old.status = 'completed'
            $old.exit_code = $null
            $old.peak_working_set_bytes = if ($oldPayload.process_memory) { $oldPayload.process_memory.peak_working_set_bytes } else { $null }
            $old.trainer_result = $oldTrainer
            $old | Add-Member -NotePropertyName measurement_note -NotePropertyValue 'Recovered trainer-completed output and matching checkpoint after process telemetry was incomplete; see stdout.json.' -Force
        }
        $rows.Add($old)
        [void]$completed.Add([string]$old.id)
    }
    Save-RunSummary
}

foreach ($config in $configs) {
    $runId = $config.Id
    if ($completed.Contains($runId)) { continue }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $config.Path).Hash -ne $config.Sha256) {
        throw "Prepared config hash changed: $($config.Path)"
    }
    $runDir = Join-Path $experimentRoot (Join-Path 'runs' $runId)
    $stdoutPath = Join-Path $runDir 'stdout.json'
    $stderrPath = Join-Path $runDir 'stderr.txt'
    $checkpointPath = Join-Path $runDir 'checkpoints\checkpoint-100.pt'
    $metricsPath = Join-Path $runDir 'metrics.jsonl'
    if (Test-Path $checkpointPath) {
        if (!(Test-Path $stdoutPath)) { throw "Checkpoint exists without retained trainer output; refusing to overwrite: $runId" }
        $recoveredPayload = Get-Content -LiteralPath $stdoutPath -Raw | ConvertFrom-Json
        $recoveredResult = Get-TrainerResult $recoveredPayload
        $recoveredHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $checkpointPath).Hash
        if ($recoveredResult.status -ne 'completed' -or $recoveredResult.checkpoint_sha256 -ne $recoveredHash) {
            throw "Existing checkpoint/result pair is incomplete or mismatched: $runId"
        }
        $recoveredRow = [pscustomobject]@{
            id = $runId
            config_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $config.Path).Hash
            status = 'completed'
            exit_code = 0
            started_utc = $null
            ended_utc = (Get-Item -LiteralPath $stdoutPath).LastWriteTimeUtc.ToString('o')
            wall_seconds = $null
            peak_working_set_bytes = if ($recoveredPayload.process_memory) { $recoveredPayload.process_memory.peak_working_set_bytes } else { $null }
            checkpoint_path = Get-ProjectRelativePath $checkpointPath
            checkpoint_sha256 = $recoveredHash
            metrics_path = if (Test-Path $metricsPath) { Get-ProjectRelativePath $metricsPath } else { $null }
            metrics_sha256 = if (Test-Path $metricsPath) { (Get-FileHash -Algorithm SHA256 -LiteralPath $metricsPath).Hash } else { $null }
            trainer_result = $recoveredResult
            parse_error = $null
            stdout_path = Get-ProjectRelativePath $stdoutPath
            stderr_path = if (Test-Path $stderrPath) { Get-ProjectRelativePath $stderrPath } else { $null }
        measurement_note = 'Recovered completed trainer output and matching checkpoint; process wall time and peak working set were not retained.'
        }
        $rows.Add($recoveredRow)
        [void]$completed.Add($runId)
        Save-RunSummary
        Write-Output "RECOVERED $runId trainer_elapsed=$($recoveredResult.elapsed_seconds)s peak_working_set=not-recorded"
        continue
    }
    New-Item -ItemType Directory -Path $runDir -Force | Out-Null
    $startUtc = [DateTimeOffset]::UtcNow
    Write-Output "START $runId $($startUtc.ToString('o'))"

    $process = Start-Process -FilePath $python `
        -ArgumentList @('experiments\architecture-budget-v1-2026-12-03\run_training_with_memory.py', '--config', $config.Path) `
        -WorkingDirectory $projectRoot `
        -RedirectStandardOutput $stdoutPath `
        -RedirectStandardError $stderrPath `
        -PassThru

    [long]$peakWorkingSetBytes = 0
    do {
        $process.Refresh()
        try {
            [long]$sample = $process.PeakWorkingSet64
            if ($sample -gt $peakWorkingSetBytes) { $peakWorkingSetBytes = $sample }
        } catch {}
        if (!$process.HasExited) { Start-Sleep -Milliseconds 50 }
    } while (!$process.HasExited)
    $process.WaitForExit()
    $process.Refresh()
    try {
        [long]$sample = $process.PeakWorkingSet64
        if ($sample -gt $peakWorkingSetBytes) { $peakWorkingSetBytes = $sample }
    } catch {}

    $endUtc = [DateTimeOffset]::UtcNow
    $launchPayload = $null
    $trainerResult = $null
    $parseError = $null
    try {
        $launchPayload = Get-Content -LiteralPath $stdoutPath -Raw | ConvertFrom-Json
        $trainerResult = Get-TrainerResult $launchPayload
    } catch {
        $parseError = $_.Exception.Message
    }
    $checkpointHash = $null
    $metricsHash = $null
    if (Test-Path $checkpointPath) { $checkpointHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $checkpointPath).Hash }
    if (Test-Path $metricsPath) { $metricsHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $metricsPath).Hash }
    $resultMatchesCheckpoint = $trainerResult -and $trainerResult.status -eq 'completed' -and $trainerResult.checkpoint_sha256 -eq $checkpointHash
    $exitCode = if ($null -ne $process.ExitCode) { [int]$process.ExitCode } else { $null }
    $memoryBytes = if ($launchPayload.process_memory) { $launchPayload.process_memory.peak_working_set_bytes } else { $null }
    if ($memoryBytes -and [long]$memoryBytes -lt 64MB) { $memoryBytes = $null }

    $row = [pscustomobject]@{
        id = $runId
        config_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $config.Path).Hash
        status = if (($exitCode -eq 0 -or $null -eq $exitCode) -and $resultMatchesCheckpoint -and !$parseError) { 'completed' } else { 'failed' }
        exit_code = $exitCode
        started_utc = $startUtc.ToString('o')
        ended_utc = $endUtc.ToString('o')
        wall_seconds = [Math]::Round(($endUtc - $startUtc).TotalSeconds, 3)
        peak_working_set_bytes = $memoryBytes
        checkpoint_path = if (Test-Path $checkpointPath) { Get-ProjectRelativePath $checkpointPath } else { $null }
        checkpoint_sha256 = $checkpointHash
        metrics_path = if (Test-Path $metricsPath) { Get-ProjectRelativePath $metricsPath } else { $null }
        metrics_sha256 = $metricsHash
        trainer_result = $trainerResult
        process_memory = if ($launchPayload.process_memory) { $launchPayload.process_memory } else { $null }
        parse_error = $parseError
        stdout_path = Get-ProjectRelativePath $stdoutPath
        stderr_path = Get-ProjectRelativePath $stderrPath
    }
    $rows.Add($row)
    if ($row.status -eq 'completed') {
        $note = if ($null -eq $exitCode) { 'Trainer status and checkpoint SHA-256 verify completion; Windows Start-Process did not return an exit code.' } else { $null }
        if ($null -eq $memoryBytes) { $note = (($note, 'Peak working set was unavailable or below a plausible PyTorch process size.') | Where-Object { $_ }) -join ' ' }
        $row | Add-Member -NotePropertyName measurement_note -NotePropertyValue $note
    }
    Save-RunSummary
    Write-Output "END $runId status=$($row.status) wall=$($row.wall_seconds)s peak_working_set=$($row.peak_working_set_bytes) exit=$($row.exit_code)"

    if ($row.status -ne 'completed') {
        throw "Stopping matrix after failed run $runId; see $($row.stderr_path) and $($row.stdout_path)."
    }
}
