# Run from the repository root on Windows x64 after reviewing sources.lock.
param([string]$Python="python")
$ErrorActionPreference="Stop"
& $Python tools/fetch.py
if ($LASTEXITCODE) {throw "Source verification failed"}
if (!(Test-Path cache/qemu/qemu-system-x86_64.exe)) {
    if (!(Test-Path cache/seven/Files/7-Zip/7z.exe)) {
        $msi=Start-Process msiexec.exe -ArgumentList "/a ""$pwd\cache\7.msi"" /qn TARGETDIR=""$pwd\cache\seven""" -WindowStyle Hidden -Wait -PassThru
        if ($msi.ExitCode) {throw "Administrative extraction failed"}
    }
    & .\cache\seven\Files\7-Zip\7z.exe x cache/q.exe -ocache/qemu -aos '-ir!*.dll' '-ir!qemu-system-x86_64.exe' '-ir!*.bin' '-ir!*.rom' '-ir!*.img'
    if ($LASTEXITCODE) {throw "QEMU extraction failed"}
}
& .\cache\qemu\qemu-system-x86_64.exe --version
