# Fresh R9 worktree with a verified OpenWrt cache and matching R7 APKs.
param([string]$Python='python')
$ErrorActionPreference='Stop'
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='1'
$env:MANA_R8_OBSERVE='0'
$env:PATH+=';C:\Program Files\Git\usr\bin'
function Invoke-R9Python {
    & $Python @args
    if ($LASTEXITCODE) {throw "Keep logs. Failed command $args"}
}
if ((Test-Path reports/paired9-*.log) -or (Test-Path reports/run-confinement-*.json)) {
    throw 'Existing evidence. Resume by stage, see docs/qualification-r9.md'
}
if (!(Test-Path cache/qemu/qemu-system-x86_64.exe)) {throw 'Prepare the R7 cache'}
if (!(Test-Path artifacts/r7/packages/mana-events-0.1.0-r7.apk)) {throw 'Supply the four frozen R7 APKs'}
New-Item -ItemType Directory -Force build,reports |Out-Null
Invoke-R9Python tools/read8.py
Invoke-R9Python tools/run_case.py fetch trust
& ./tools/build8.ps1 -Python $Python
Invoke-R9Python tools/elf8.py
Invoke-R9Python tools/probe9.py
Invoke-R9Python tools/hybrid.py --cached
Invoke-R9Python tools/probe9.py cached
Invoke-R9Python tools/diff8.py --cached
Invoke-R9Python tools/diff8.py --adapter
Invoke-R9Python tools/paired9.py
Invoke-R9Python tools/hybrid.py --cached
Invoke-R9Python tools/safety8.py --cached
# Uses the local Cargo, RUSTFLAGS and linker exported by build8.ps1.
Invoke-R9Python tools/abi9.py
Invoke-R9Python tools/wake9.py
Invoke-R9Python tools/qualify9.py
Invoke-R9Python tools/qualify9.py --read
$env:MANA_CANDIDATE='cached'
Invoke-R9Python tools/package8.py --check
