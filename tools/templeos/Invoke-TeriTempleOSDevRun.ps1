[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Preflight', 'Prepare', 'Start', 'SendKeys', 'Screenshot', 'Stop', 'Finalize', 'Status')]
    [string] $Action,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')]
    [string] $RunName,

    [string] $IsoPath,
    [string] $BaseDiskPath,

    [string] $KeySequence,

    [string] $ScreenshotName = 'guest.png'
)

$ErrorActionPreference = 'Stop'
$workspaceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..')).TrimEnd('\')
$canonicalRoot = [IO.Path]::GetFullPath('.').TrimEnd('\')
if (-not [string]::Equals($workspaceRoot, $canonicalRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw "This TERI-only harness must be run from the canonical workspace $canonicalRoot. Resolved root: $workspaceRoot"
}

$qemuExe = Join-Path $workspaceRoot 'toolchain\msys64\ucrt64\bin\qemu-system-x86_64.exe'
$qemuImgExe = Join-Path $workspaceRoot 'toolchain\msys64\ucrt64\bin\qemu-img.exe'
$qemuShare = Join-Path $workspaceRoot 'toolchain\msys64\ucrt64\share\qemu'
$proxyScript = Join-Path $workspaceRoot 'tools\templeos\hmp_proxy.py'
$pythonExe = Join-Path $workspaceRoot '.venv\Scripts\python.exe'
if (-not $IsoPath) {
    $IsoPath = Join-Path $workspaceRoot 'templeos\iso\TempleOS_v5-03.ISO'
}
if (-not $BaseDiskPath) {
    $BaseDiskPath = Join-Path $workspaceRoot 'templeos\runs\original-templeos-blkread-joliet-probe-20261128T074146-e70db2\helper-fat32.raw'
}
$runRoot = Join-Path $workspaceRoot "experiments\native-templeos-dev\runs\$RunName"
$statePath = Join-Path $runRoot 'run-state.json'

function Resolve-WorkspaceFile {
    param([Parameter(Mandatory = $true)][string] $Path)
    $resolved = [IO.Path]::GetFullPath($Path)
    $prefix = $workspaceRoot + '\'
    if (-not $resolved.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Path must be inside ${workspaceRoot}: $resolved"
    }
    if (-not (Test-Path -LiteralPath $resolved -PathType Leaf)) {
        throw "Required file does not exist: $resolved"
    }
    return $resolved
}

function Get-Sha256 {
    param([Parameter(Mandatory = $true)][string] $Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Save-Json {
    param([Parameter(Mandatory = $true)][string] $Path, [Parameter(Mandatory = $true)] $Value)
    $Value | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Read-State {
    if (-not (Test-Path -LiteralPath $statePath -PathType Leaf)) {
        throw "Run state does not exist. Prepare first: $statePath"
    }
    $json = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    $state = [ordered]@{}
    foreach ($property in $json.PSObject.Properties) { $state[$property.Name] = $property.Value }
    return ,$state
}

function Get-FreeLoopbackPort {
    $probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
    try { $probe.Start(); return ([Net.IPEndPoint]$probe.LocalEndpoint).Port }
    finally { $probe.Stop() }
}

function Test-RunProcess {
    param([Parameter(Mandatory = $true)] $State)
    if (-not $State.process_id) { return $null }
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $($State.process_id)" -ErrorAction SilentlyContinue
    if (-not $proc) { return $null }
    $expectedExe = [IO.Path]::GetFullPath($State.qemu_exe)
    if (-not [string]::Equals([IO.Path]::GetFullPath($proc.ExecutablePath), $expectedExe, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Recorded PID $($State.process_id) is not the expected QEMU executable; refusing to signal it."
    }
    if ($proc.CommandLine -notlike "*$($State.overlay_path)*") {
        throw "Recorded PID $($State.process_id) is not attached to this run's overlay; refusing to signal it."
    }
    return $proc
}

function Invoke-MonitorCommand {
    param([Parameter(Mandatory = $true)] $State, [Parameter(Mandatory = $true)][string] $Command)
    $response = & $State.python_exe $State.proxy_script --request $State.proxy_ready_file $Command 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { throw "HMP proxy command failed: $response" }
    return $response
}

function Read-QmpReply {
    param([Parameter(Mandatory = $true)][IO.StreamReader] $Reader)
    while ($true) {
        $line = $Reader.ReadLine()
        if ($null -eq $line) { throw 'QEMU closed the QMP connection before replying.' }
        $reply = $line | ConvertFrom-Json
        if ($reply.PSObject.Properties['event']) { continue }
        if ($reply.PSObject.Properties['error']) { throw "QMP command failed: $($reply.error | ConvertTo-Json -Compress)" }
        if ($reply.PSObject.Properties['return']) { return $reply }
    }
}

function Invoke-QmpCommand {
    param(
        [Parameter(Mandatory = $true)][int] $Port,
        [Parameter(Mandatory = $true)][ValidateSet('quit', 'screendump')][string] $Command,
        [hashtable] $Arguments = @{}
    )
    $client = [Net.Sockets.TcpClient]::new()
    try {
        $client.ReceiveTimeout = 15000
        $client.SendTimeout = 5000
        $client.Connect([Net.IPAddress]::Loopback, $Port)
        $stream = $client.GetStream()
        $stream.ReadTimeout = 15000
        $stream.WriteTimeout = 5000
        $reader = [IO.StreamReader]::new($stream, [Text.Encoding]::UTF8, $false, 1024, $true)
        $writer = [IO.StreamWriter]::new($stream, [Text.UTF8Encoding]::new($false), 1024, $true)
        $writer.AutoFlush = $true
        $greetingLine = $reader.ReadLine()
        if (-not $greetingLine -or -not (($greetingLine | ConvertFrom-Json).PSObject.Properties['QMP'])) {
            throw 'QEMU did not send a valid QMP greeting.'
        }
        $writer.WriteLine('{"execute":"qmp_capabilities"}')
        [void](Read-QmpReply -Reader $reader)
        $payload = [ordered]@{ execute = $Command }
        if ($Arguments.Count -gt 0) { $payload.arguments = $Arguments }
        $writer.WriteLine(($payload | ConvertTo-Json -Compress))
        return Read-QmpReply -Reader $reader
    }
    finally {
        if ($client) { $client.Dispose() }
    }
}

function Stop-RunViaQmp {
    param([Parameter(Mandatory = $true)] $State)
    if (-not (Test-RunProcess -State $State)) { return $false }
    [void](Invoke-QmpCommand -Port ([int]$State.qmp_port) -Command 'quit')
    $deadline = [DateTime]::UtcNow.AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 250
        $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($State.process_id)" -ErrorAction SilentlyContinue
    } while ($process -and [DateTime]::UtcNow -lt $deadline)
    if ($process) { throw "QEMU did not exit after QMP quit; it was not force-terminated. Investigate PID $($State.process_id) manually." }
    return $true
}

function Get-InputHashes {
    param([Parameter(Mandatory = $true)] $State)
    return [ordered]@{
        iso_sha256 = Get-Sha256 -Path $State.IsoPath
        base_disk_sha256 = Get-Sha256 -Path $State.BaseDiskPath
    }
}

function Wait-ForMonitor {
    param([Parameter(Mandatory = $true)][int] $Port, [Parameter(Mandatory = $true)][int] $ProcessId, [int] $TimeoutSeconds = 60)
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    do {
        $running = Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId" -ErrorAction SilentlyContinue
        if (-not $running) { return $false }
        $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
        if ($listeners | Where-Object { $_.Port -eq $Port -and ($_.Address.ToString() -in @('127.0.0.1', '0.0.0.0', '::1', '::')) }) { return $true }
        Start-Sleep -Milliseconds 250
    } while ([DateTime]::UtcNow -lt $deadline)
    return $false
}

switch ($Action) {
    'Preflight' {
        $resolvedIso = Resolve-WorkspaceFile -Path $IsoPath
        $resolvedBase = Resolve-WorkspaceFile -Path $BaseDiskPath
        $resolvedQemu = Resolve-WorkspaceFile -Path $qemuExe
        $resolvedQemuImg = Resolve-WorkspaceFile -Path $qemuImgExe
        $resolvedProxy = Resolve-WorkspaceFile -Path $proxyScript
        $resolvedPython = Resolve-WorkspaceFile -Path $pythonExe
        if (-not (Test-Path -LiteralPath $qemuShare -PathType Container)) {
            throw "QEMU share directory is missing: $qemuShare"
        }
        $result = [ordered]@{
            workspace = $workspaceRoot
            iso_path = $resolvedIso
            iso_bytes = (Get-Item -LiteralPath $resolvedIso).Length
            base_disk_path = $resolvedBase
            base_disk_bytes = (Get-Item -LiteralPath $resolvedBase).Length
            qemu_exe = $resolvedQemu
            qemu_version = ((& $resolvedQemu --version 2>&1 | Out-String).Trim())
            qemu_img_exe = $resolvedQemuImg
            qemu_img_version = ((& $resolvedQemuImg --version 2>&1 | Out-String).Trim())
            proxy_script = $resolvedProxy
            python_exe = $resolvedPython
            guest_network = 'disabled by -net none'
            writable_guest_disk = 'fresh QCOW2 overlay only'
            iso_mount = 'raw, read-only'
            guest_execution_started = $false
        }
        $result | ConvertTo-Json -Depth 4
    }

    'Prepare' {
        if (Test-Path -LiteralPath $runRoot) {
            throw "Run directory already exists; choose a new RunName to preserve existing evidence: $runRoot"
        }
        $resolvedIso = Resolve-WorkspaceFile -Path $IsoPath
        $resolvedBase = Resolve-WorkspaceFile -Path $BaseDiskPath
        $resolvedQemu = Resolve-WorkspaceFile -Path $qemuExe
        $resolvedQemuImg = Resolve-WorkspaceFile -Path $qemuImgExe
        $resolvedProxy = Resolve-WorkspaceFile -Path $proxyScript
        $resolvedPython = Resolve-WorkspaceFile -Path $pythonExe
        if (-not (Test-Path -LiteralPath $qemuShare -PathType Container)) {
            throw "QEMU share directory is missing: $qemuShare"
        }

        New-Item -ItemType Directory -Path (Join-Path $runRoot 'evidence') -Force | Out-Null
        $overlayPath = Join-Path $runRoot 'helper-overlay.qcow2'
        $monitorPort = 0
        $probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
        try {
            $probe.Start()
            $monitorPort = ([Net.IPEndPoint]$probe.LocalEndpoint).Port
        }
        finally {
            $probe.Stop()
        }
        $qmpPort = Get-FreeLoopbackPort
        while ($qmpPort -eq $monitorPort) { $qmpPort = Get-FreeLoopbackPort }
        $proxyControlPort = Get-FreeLoopbackPort
        while ($proxyControlPort -in @($monitorPort, $qmpPort)) { $proxyControlPort = Get-FreeLoopbackPort }

        $hashesBefore = [ordered]@{
            iso_sha256 = Get-Sha256 -Path $resolvedIso
            base_disk_sha256 = Get-Sha256 -Path $resolvedBase
        }
        Save-Json -Path (Join-Path $runRoot 'evidence\input-hashes-before.json') -Value $hashesBefore
        $qemuVersion = (& $resolvedQemu --version 2>&1 | Out-String).Trim()
        $qemuImgVersion = (& $resolvedQemuImg --version 2>&1 | Out-String).Trim()
        Set-Content -LiteralPath (Join-Path $runRoot 'evidence\qemu-version.txt') -Value $qemuVersion -Encoding UTF8
        Set-Content -LiteralPath (Join-Path $runRoot 'evidence\qemu-img-version.txt') -Value $qemuImgVersion -Encoding UTF8

        $overlayCreate = & $resolvedQemuImg create -f qcow2 -F raw -b $resolvedBase $overlayPath 2>&1
        if ($LASTEXITCODE -ne 0) { throw "qemu-img create failed with exit code ${LASTEXITCODE}: $overlayCreate" }
        Set-Content -LiteralPath (Join-Path $runRoot 'evidence\overlay-create.txt') -Value ($overlayCreate | Out-String) -Encoding UTF8
        $overlayCheck = & $resolvedQemuImg check $overlayPath 2>&1
        if ($LASTEXITCODE -ne 0) { throw "Fresh overlay failed qemu-img check: $overlayCheck" }
        Set-Content -LiteralPath (Join-Path $runRoot 'evidence\overlay-check-before.txt') -Value ($overlayCheck | Out-String) -Encoding UTF8
        $overlayInfo = (& $resolvedQemuImg info --output=json $overlayPath | Out-String) | ConvertFrom-Json
        if ($LASTEXITCODE -ne 0) { throw 'qemu-img info failed for the fresh overlay.' }
        if (-not [string]::Equals([IO.Path]::GetFullPath($overlayInfo.'backing-filename'), $resolvedBase, [StringComparison]::OrdinalIgnoreCase)) {
            throw "Overlay backing file did not resolve to the selected protected base disk."
        }

        $state = [ordered]@{
            schema = 'teri-templeos-dev-run-v1'
            run_name = $RunName
            created_utc = [DateTime]::UtcNow.ToString('o')
            workspace = $workspaceRoot
            iso_path = $resolvedIso
            iso_sha256_before = $hashesBefore.iso_sha256
            base_disk_path = $resolvedBase
            base_disk_sha256_before = $hashesBefore.base_disk_sha256
            qemu_exe = $resolvedQemu
            qemu_img_exe = $resolvedQemuImg
            qemu_share = $qemuShare
            qemu_version = $qemuVersion
            overlay_path = $overlayPath
            overlay_sha256_prelaunch = Get-Sha256 -Path $overlayPath
            monitor_port = $monitorPort
            qmp_port = $qmpPort
            proxy_control_port = $proxyControlPort
            proxy_script = $resolvedProxy
            python_exe = $resolvedPython
            proxy_ready_file = (Join-Path $runRoot 'evidence\proxy-ready.json')
            proxy_log = (Join-Path $runRoot 'evidence\hmp-proxy.log')
            process_id = $null
            proxy_process_id = $null
            qmp_fallback_used = $false
            status = 'prepared'
        }
        Save-Json -Path $statePath -Value $state
        Write-Output $statePath
    }

    'Start' {
        $state = Read-State
        if ($state.status -ne 'prepared') { throw "Run must be prepared before start; current status is $($state.status)." }
        $resolvedIso = Resolve-WorkspaceFile -Path $state.iso_path
        $resolvedBase = Resolve-WorkspaceFile -Path $state.base_disk_path
        $resolvedOverlay = Resolve-WorkspaceFile -Path $state.overlay_path
        if ((Get-Sha256 -Path $resolvedIso) -ne $state.iso_sha256_before -or
            (Get-Sha256 -Path $resolvedBase) -ne $state.base_disk_sha256_before) {
            throw 'ISO or base disk hash changed since Prepare; refusing to launch.'
        }
        if (Test-RunProcess -State $state) { throw 'This run already has a QEMU process.' }

        $guestLog = Join-Path $runRoot 'evidence\qemu-guest.log'
        $monitor = "tcp:127.0.0.1:$($state.monitor_port),server,nowait"
        $qmp = "tcp:127.0.0.1:$($state.qmp_port),server=on,wait=off"
        $arguments = @(
            '-machine', 'pc', '-m', '768M', '-smp', '1', '-accel', 'tcg', '-cpu', 'qemu64',
            '-boot', 'order=d', '-no-reboot',
            '-drive', "file=$resolvedOverlay,format=qcow2,if=ide,index=0,media=disk",
            '-drive', "file=$resolvedIso,format=raw,if=ide,index=2,media=cdrom,readonly=on",
            '-net', 'none', '-display', 'sdl', '-monitor', $monitor, '-qmp', $qmp,
            '-L', $state.qemu_share, '-d', 'guest_errors', '-D', $guestLog
        )
        $quoted = foreach ($argument in $arguments) {
            if ($argument -match '[\s"]') { '"' + ($argument -replace '"', '\"') + '"' } else { $argument }
        }
        Set-Content -LiteralPath (Join-Path $runRoot 'evidence\qemu-arguments.json') -Value ($arguments | ConvertTo-Json) -Encoding UTF8
        Set-Content -LiteralPath (Join-Path $runRoot 'evidence\qemu-command.txt') -Value (($state.qemu_exe + ' ' + ($quoted -join ' ')) + "`n") -Encoding UTF8

        $process = Start-Process -FilePath $state.qemu_exe -ArgumentList $quoted -PassThru -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $runRoot 'evidence\qemu.stdout.txt') `
            -RedirectStandardError (Join-Path $runRoot 'evidence\qemu.stderr.txt')
        $state.process_id = $process.Id
        $state.started_utc = [DateTime]::UtcNow.ToString('o')
        Save-Json -Path $statePath -Value $state
        # Verify image and this run's exact overlay before the proxy can attach or any action can signal QEMU.
        if (-not (Test-RunProcess -State $state)) { throw 'QEMU process identity/overlay verification failed before proxy attach.' }
        if (-not (Wait-ForMonitor -Port $state.monitor_port -ProcessId $process.Id)) {
            $state.status = 'start-failed'
            $state.start_error = Get-Content -LiteralPath (Join-Path $runRoot 'evidence\qemu.stderr.txt') -Raw -ErrorAction SilentlyContinue
            try {
                if (Wait-ForMonitor -Port ([int]$state.qmp_port) -ProcessId $process.Id -TimeoutSeconds 10) {
                    $state.qmp_fallback_used = Stop-RunViaQmp -State $state
                    $state.stopped_utc = [DateTime]::UtcNow.ToString('o')
                }
            }
            catch { $state.qmp_cleanup_error = $_.Exception.Message }
            Save-Json -Path $statePath -Value $state
            throw "QEMU did not open HMP within 60 seconds. A loopback QMP quit was attempted when available; preserve the run directory and inspect the recorded state/logs."
        }
        if (-not (Test-RunProcess -State $state)) { throw 'QEMU process identity/overlay verification failed before proxy attach.' }
        $proxyArgs = @($state.proxy_script, '--qemu-host', '127.0.0.1', '--qemu-port', [string]$state.monitor_port,
            '--qemu-pid', [string]$state.process_id, '--qemu-exe', $state.qemu_exe, '--control-port', [string]$state.proxy_control_port,
            '--ready-file', $state.proxy_ready_file, '--allowed-root', $runRoot,
            '--connect-timeout', '60', '--response-timeout', '30')
        $proxy = Start-Process -FilePath $state.python_exe -ArgumentList $proxyArgs -PassThru -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $runRoot 'evidence\hmp-proxy.stdout.txt') `
            -RedirectStandardError (Join-Path $runRoot 'evidence\hmp-proxy.stderr.txt')
        $state.proxy_process_id = $proxy.Id
        $proxyDeadline = [DateTime]::UtcNow.AddSeconds(75)
        do {
            Start-Sleep -Milliseconds 250
            $proxyReady = Test-Path -LiteralPath $state.proxy_ready_file -PathType Leaf
            $proxyAlive = Get-CimInstance Win32_Process -Filter "ProcessId = $($proxy.Id)" -ErrorAction SilentlyContinue
        } while (-not $proxyReady -and $proxyAlive -and [DateTime]::UtcNow -lt $proxyDeadline)
        if (-not $proxyReady) {
            $state.status = 'start-failed'
            $state.start_error = Get-Content -LiteralPath (Join-Path $runRoot 'evidence\hmp-proxy.stderr.txt') -Raw -ErrorAction SilentlyContinue
            try {
                if (Test-RunProcess -State $state) {
                    $state.qmp_fallback_used = Stop-RunViaQmp -State $state
                    $state.stopped_utc = [DateTime]::UtcNow.ToString('o')
                }
            }
            catch { $state.qmp_cleanup_error = $_.Exception.Message }
            Save-Json -Path $statePath -Value $state
            throw 'HMP proxy did not publish its ready file within 75 seconds. A loopback QMP quit was attempted; preserve the run directory and inspect the recorded state/logs.'
        }
        $ready = Get-Content -LiteralPath $state.proxy_ready_file -Raw | ConvertFrom-Json
        if ($ready.control_host -ne '127.0.0.1' -or [int]$ready.qemu_pid -ne [int]$state.process_id -or [int]$ready.qemu_port -ne [int]$state.monitor_port) {
            throw 'HMP proxy ready metadata failed loopback/QEMU identity validation.'
        }
        if ([int]$ready.pid -le 0) { throw 'HMP proxy ready metadata did not contain a valid proxy PID.' }
        $state.proxy_process_id = [int]$ready.pid
        $state.status = 'running'
        Save-Json -Path $statePath -Value $state
        Write-Output "QEMU started (PID $($process.Id)); persistent HMP proxy started (PID $($proxy.Id))."
    }

    'SendKeys' {
        $state = Read-State
        if (-not $KeySequence) { throw 'Provide comma-separated QEMU HMP key names with -KeySequence.' }
        if (-not (Test-RunProcess -State $state)) { throw 'QEMU is not running for this prepared run.' }
        $keys = @($KeySequence.Split(',') | ForEach-Object { $_.Trim() })
        foreach ($key in $keys) {
            if ($key -notmatch '^[A-Za-z0-9][A-Za-z0-9_+-]{0,31}$') { throw "Invalid HMP key name: $key" }
            [void](Invoke-MonitorCommand -State $state -Command "sendkey $key 100")
            Start-Sleep -Milliseconds 250
        }
        Write-Output "Sent $($keys.Count) HMP key events to the local monitor. Confirm guest-visible input before interpreting its result."
    }

    'Screenshot' {
        $state = Read-State
        if (-not (Test-RunProcess -State $state)) { throw 'QEMU is not running for this prepared run.' }
        if ($ScreenshotName -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\.png$') { throw 'ScreenshotName must be a simple .png file name.' }
        $screenshotPath = Join-Path $runRoot "evidence\$ScreenshotName"
        [void](Invoke-QmpCommand -Port ([int]$state.qmp_port) -Command 'screendump' -Arguments @{ filename = $screenshotPath; format = 'png' })
        Start-Sleep -Milliseconds 250
        if (-not (Test-Path -LiteralPath $screenshotPath -PathType Leaf)) { throw 'QEMU did not produce the requested screenshot.' }
        Write-Output $screenshotPath
    }

    'Stop' {
        $state = Read-State
        $process = Test-RunProcess -State $state
        if ($process) {
            try {
                [void](Invoke-MonitorCommand -State $state -Command 'quit')
                $state.stop_method = 'HMP'
            }
            catch {
                $state.hmp_stop_error = $_.Exception.Message
                $state.qmp_fallback_used = Stop-RunViaQmp -State $state
                $state.stop_method = 'QMP'
            }
            $deadline = [DateTime]::UtcNow.AddSeconds(20)
            do {
                Start-Sleep -Milliseconds 250
                $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($state.process_id)" -ErrorAction SilentlyContinue
            } while ($process -and [DateTime]::UtcNow -lt $deadline)
            if ($process -and $state.stop_method -ne 'QMP') {
                $state.qmp_fallback_used = Stop-RunViaQmp -State $state
                $state.stop_method = 'QMP'
                $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($state.process_id)" -ErrorAction SilentlyContinue
            }
            if ($process) { throw "QEMU did not exit after HMP or QMP quit; it was not force-terminated. Investigate PID $($state.process_id) manually." }
        }
        $proxyProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($state.proxy_process_id)" -ErrorAction SilentlyContinue
        if ($proxyProcess) {
            $proxyDeadline = [DateTime]::UtcNow.AddSeconds(10)
            do { Start-Sleep -Milliseconds 250; $proxyProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($state.proxy_process_id)" -ErrorAction SilentlyContinue } while ($proxyProcess -and [DateTime]::UtcNow -lt $proxyDeadline)
        }
        if ($proxyProcess) { throw "HMP proxy did not terminate cleanly; investigate PID $($state.proxy_process_id) manually." }
        $state.stopped_utc = [DateTime]::UtcNow.ToString('o')
        $state.status = 'stopped'
        Save-Json -Path $statePath -Value $state
        Write-Output 'QEMU clean shutdown recorded.'
    }

    'Finalize' {
        $state = Read-State
        if ($state.status -ne 'stopped') { throw "Run must be stopped cleanly before Finalize; current status is $($state.status)." }
        if (Test-RunProcess -State $state) { throw 'Cannot finalize while this run still has a QEMU process; use Stop first.' }
        $after = Get-InputHashes -State ([pscustomobject]@{ IsoPath = $state.iso_path; BaseDiskPath = $state.base_disk_path })
        $overlayCheck = & $state.qemu_img_exe check $state.overlay_path 2>&1
        if ($LASTEXITCODE -ne 0) { throw "Overlay check failed: $overlayCheck" }
        Set-Content -LiteralPath (Join-Path $runRoot 'evidence\overlay-check-after.txt') -Value ($overlayCheck | Out-String) -Encoding UTF8
        if (Test-Path -LiteralPath $state.proxy_ready_file -PathType Leaf) {
            $ready = Get-Content -LiteralPath $state.proxy_ready_file -Raw | ConvertFrom-Json
            if ($ready.PSObject.Properties['token']) { $ready.PSObject.Properties.Remove('token') }
            Save-Json -Path $state.proxy_ready_file -Value $ready
        }
        $inputIntegrity = [ordered]@{
            iso_unchanged = ($after.iso_sha256 -eq $state.iso_sha256_before)
            base_disk_unchanged = ($after.base_disk_sha256 -eq $state.base_disk_sha256_before)
            iso_sha256_after = $after.iso_sha256
            base_disk_sha256_after = $after.base_disk_sha256
        }
        if (-not $inputIntegrity.iso_unchanged -or -not $inputIntegrity.base_disk_unchanged) {
            throw 'Protected input hash changed. Preserve evidence and investigate; no automatic cleanup was performed.'
        }
        $result = [ordered]@{
            schema = 'teri-templeos-dev-run-result-v1'
            run_name = $RunName
            finalized_utc = [DateTime]::UtcNow.ToString('o')
            input_integrity = $inputIntegrity
            overlay_path = $state.overlay_path
            overlay_sha256 = Get-Sha256 -Path $state.overlay_path
            overlay_qemu_img_check = ($overlayCheck | Out-String).Trim()
            qemu_version = $state.qemu_version
            qemu_process_id = $state.process_id
            qemu_started_utc = $state.started_utc
            qemu_stopped_utc = $state.stopped_utc
            qmp_port = $state.qmp_port
            qmp_fallback_used = $state.qmp_fallback_used
            qemu_command_file = 'evidence/qemu-command.txt'
            limitations = @('Guest command entry and output still require explicit visual or file-based confirmation.', 'The original TempleOS ISO and base helper disk are recorded and hash-checked; only the QCOW2 overlay is writable.')
        }
        Save-Json -Path (Join-Path $runRoot 'run-result.json') -Value $result
        Write-Output (Join-Path $runRoot 'run-result.json')
    }

    'Status' {
        $state = Read-State
        $process = Test-RunProcess -State $state
        [pscustomobject]@{
            RunName = $state.run_name
            Status = $state.status
            ProcessId = $state.process_id
            ProcessActive = [bool]$process
            Monitor = "127.0.0.1:$($state.monitor_port)"
            QmpMonitor = "127.0.0.1:$($state.qmp_port)"
            RunDirectory = $runRoot
        }
    }
}
