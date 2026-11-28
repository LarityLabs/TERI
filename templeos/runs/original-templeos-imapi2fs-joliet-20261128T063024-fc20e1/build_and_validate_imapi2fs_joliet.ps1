$ErrorActionPreference = 'Stop'
$sourceDir = Join-Path $PSScriptRoot 'source-content'
$source = Join-Path $sourceDir 'HELLO.HC'
$iso = Join-Path $PSScriptRoot 'teri-imapi-joliet.iso'
$log = Join-Path $PSScriptRoot 'imapi-build-and-validation.log'
Start-Transcript -LiteralPath $log -Force | Out-Null
$mounted = $false
try {
    Add-Type -TypeDefinition @"
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
public static class ImapiImageStreamWriter {
    [DllImport("shlwapi.dll", CharSet = CharSet.Unicode, PreserveSig = true)]
    private static extern int SHCreateStreamOnFileEx(string path, uint mode, uint attrs,
        [MarshalAs(UnmanagedType.Bool)] bool create, IStream template, out IStream stream);
    public static long Save(object imageStream, string path) {
        IStream source = (IStream)imageStream;
        IStream target;
        int hr = SHCreateStreamOnFileEx(path, 0x1001, 0x80, true, null, out target);
        Marshal.ThrowExceptionForHR(hr);
        STATSTG sourceStat;
        source.Stat(out sourceStat, 1);
        source.CopyTo(target, sourceStat.cbSize, IntPtr.Zero, IntPtr.Zero);
        target.Commit(0);
        STATSTG targetStat;
        target.Stat(out targetStat, 1);
        Marshal.ReleaseComObject(target);
        return targetStat.cbSize;
    }
}
"@
    $fsi = New-Object -ComObject IMAPI2FS.MsftFileSystemImage
    $fsi.FileSystemsToCreate = 3 # ISO9660 + Joliet
    $fsi.ISO9660InterchangeLevel = 1 # ISO 9660 Level 1
    $fsi.SessionStartBlock = 0
    $fsi.FreeMediaBlocks = 1024
    $fsi.VolumeName = 'TERI_HELLO'
    $fsi.UseRestrictedCharacterSet = $true
    $fsi.Root.AddTree($sourceDir, $false)
    $result = $fsi.CreateResultImage()
    $saved = [ImapiImageStreamWriter]::Save($result.ImageStream, $iso)
    Write-Output "builder=IMAPI2FS.MsftFileSystemImage"
    Write-Output "filesystems=ISO9660+Joliet"
    Write-Output "interchange_level=1"
    Write-Output "session_start_block=$($fsi.SessionStartBlock)"
    Write-Output "block_size=$($result.BlockSize)"
    Write-Output "total_blocks=$($result.TotalBlocks)"
    Write-Output "image_stream_bytes=$saved"
    Write-Output "iso=$iso"
    Write-Output "source_sha256=$((Get-FileHash -Algorithm SHA256 -LiteralPath $source).Hash)"
    Write-Output "iso_sha256=$((Get-FileHash -Algorithm SHA256 -LiteralPath $iso).Hash)"
    $rawImage = [IO.File]::ReadAllBytes($iso)
    $descriptorTypes = @()
    $supplementaryEscape = ''
    for ($sector = 16; $sector -lt [Math]::Floor($rawImage.Length / 2048); $sector++) {
        $offset = $sector * 2048
        if ([Text.Encoding]::ASCII.GetString($rawImage, $offset + 1, 5) -ne 'CD001') { break }
        $type = [int]$rawImage[$offset]
        $descriptorTypes += $type
        if ($type -eq 2) { $supplementaryEscape = [Text.Encoding]::ASCII.GetString($rawImage, $offset + 88, 3) }
        if ($type -eq 255) { break }
    }
    Write-Output "volume_descriptor_types=$($descriptorTypes -join ',')"
    Write-Output "supplementary_escape=$supplementaryEscape"
    if ($descriptorTypes -notcontains 2) { throw 'No supplementary volume descriptor found.' }
    $diskImage = Mount-DiskImage -ImagePath $iso -StorageType ISO -Access ReadOnly -PassThru
    $mounted = $true
    $volume = Get-Volume -DiskImage $diskImage
    if (-not $volume -or -not $volume.DriveLetter) { throw 'Windows mounted ISO but exposed no drive letter.' }
    $mountedPath = "$($volume.DriveLetter):\HELLO.HC"
    $expected = [IO.File]::ReadAllBytes($source)
    $actual = [IO.File]::ReadAllBytes($mountedPath)
    $equal = [Linq.Enumerable]::SequenceEqual[byte]($expected, $actual)
    Write-Output "windows_mount=read-only"
    Write-Output "volume_label=$($volume.FileSystemLabel)"
    Write-Output "volume_file_system=$($volume.FileSystem)"
    Write-Output "mounted_path=$mountedPath"
    Write-Output "expected_bytes=$($expected.Length)"
    Write-Output "actual_bytes=$($actual.Length)"
    Write-Output "payload_bytes_match=$equal"
    if (-not $equal) { throw 'Mounted ISO file payload differs from the source.' }
    Get-ChildItem -LiteralPath "$($volume.DriveLetter):\" | Format-Table Name,Length
}
finally {
    if ($mounted) {
        Dismount-DiskImage -ImagePath $iso -ErrorAction Stop
        Write-Output 'windows_iso_dismounted=true'
    }
    Stop-Transcript | Out-Null
}


