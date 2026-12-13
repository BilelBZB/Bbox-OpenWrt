# Run in the R8 worktree. No system-wide install and no Cargo registry access.
param([string]$Python='python',[switch]$NativeOnly)
$ErrorActionPreference='Stop'
$env:PATH="$pwd\build\rust\bin;"+$env:PATH+';C:\Program Files\Git\usr\bin'
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='1'
$env:MANA_R8_OBSERVE='0'
& $Python tools/rust_dist.py
if ($LASTEXITCODE) {throw 'Rust distribution verification failed'}
$env:CARGO_HOME="$pwd\build\cargo"
$env:CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_LINKER="$pwd\build\rust\lib\rustlib\x86_64-pc-windows-msvc\bin\rust-lld.exe"
$env:RUSTFLAGS='-Clinker-flavor=ld.lld -Clink-arg=-z -Clink-arg=relro -Clink-arg=-z -Clink-arg=now -Clink-arg=-z -Clink-arg=noexecstack'
rustfmt --edition 2021 --check packages/mana-events-rust/src/lib.rs
if ($LASTEXITCODE) {throw 'Rust format'}
$prior=''
foreach ($target in 'native','native-repro') {
    $env:CARGO_TARGET_DIR="$pwd\build\$target"
    cargo build --offline --locked --release --target x86_64-unknown-linux-gnu --manifest-path packages/mana-events-rust/Cargo.toml
    if ($LASTEXITCODE) {throw 'Rust release build failed'}
    $hash=(Get-FileHash "$env:CARGO_TARGET_DIR\x86_64-unknown-linux-gnu\release\libmana_rust.so").Hash
    if ($prior -and $prior -ne $hash) {throw 'Native builds differ'}
    $prior=$hash
    Write-Output $hash
}
if ($NativeOnly) {return}
& $Python tools/hybrid.py
if ($LASTEXITCODE) {throw 'APK verification failed'}
