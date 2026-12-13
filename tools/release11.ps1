# Fresh R11 worktree. Use the same verified QEMU cache as R7-R9.
param([string]$Python='python')
$ErrorActionPreference='Stop'
$env:PATH+=';C:\Program Files\Git\usr\bin'
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='1'
if (Test-Path artifacts/r11/packages/mana-events-0.1.0-r11.apk) {throw 'Use the documented resume steps'}
if (!(Test-Path cache/qemu/qemu-system-x86_64.exe)) {throw 'Prepare the verified cache using tools/prepare.ps1'}
New-Item -ItemType Directory -Force build,reports |Out-Null
& $Python tools/run_case.py fetch trust
if ($LASTEXITCODE) {throw 'Source verification failed'}
foreach ($name in "mana-diagnostics","luci-app-mana-network") {
    if (Test-Path "artifacts/r7/packages/$name-0.1.0-r7.apk") {continue}
    & $Python tools/build.py $name
    if ($LASTEXITCODE) {throw 'Base package build failed'}
}
& ./tools/build8.ps1 -Python $Python -NativeOnly
$env:MANA_CANDIDATE='default11'
& $Python -u tools/replay11.py
if ($LASTEXITCODE) {throw 'Inspect reports before resuming'}
