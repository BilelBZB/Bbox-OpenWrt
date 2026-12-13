# Run in a clean development worktree with the cache already prepared.
param([string]$Python='python')
$ErrorActionPreference='Stop'
$env:PATH+=';C:\Program Files\Git\usr\bin'
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='1'
$env:MANA_R8_OBSERVE='0'
function Invoke-LabPython {
    & $Python @args
    if ($LASTEXITCODE) {throw "Lab command failed. Preserve reports and inspect $args"}
}
$base='47ee84c012f7240a2d8487502965f64d290689a9'
if (!(Test-Path cache/qemu/qemu-system-x86_64.exe)) {throw 'Prepare the locked cache first'}
if (Test-Path build/reference) {throw 'Existing campaign. Use the individual resume steps in docs/qualification-r8.md'}
New-Item -ItemType Directory -Force build/reference,artifacts/r7/packages,reports | Out-Null
if (Test-Path build/initial.tar) {throw 'Preserve the previous archive'}
git archive $base --format=tar -o build/initial.tar
if ($LASTEXITCODE) {throw 'Frozen R7 unavailable'}
tar -xf build/initial.tar -C build/reference
if ($LASTEXITCODE) {throw 'R7 extraction'}
New-Item -ItemType Junction build/reference/cache -Target (Get-Item cache).FullName | Out-Null
Push-Location build/reference
try {
    Invoke-LabPython tools/replay7.py
    Invoke-LabPython tools/qualify7.py
} finally {Pop-Location}
foreach ($apk in Get-ChildItem build/reference/artifacts/r7/packages/*.apk) {
    $out=Join-Path 'artifacts/r7/packages' $apk.Name
    if (!(Test-Path $out)) {Copy-Item -LiteralPath $apk.FullName -Destination $out}
    if ((Get-FileHash $out).Hash -ne (Get-FileHash $apk.FullName).Hash) {throw 'Reference APK mismatch'}
}
& ./tools/build8.ps1 -Python $Python
Invoke-LabPython tools/elf8.py
Invoke-LabPython tools/diff8.py
Invoke-LabPython tools/paired8.py
Invoke-LabPython tools/hybrid.py
Invoke-LabPython tools/safety8.py
Invoke-LabPython tools/paired8.py --replica
Invoke-LabPython tools/qualify8.py
Invoke-LabPython tools/read8.py
