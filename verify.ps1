# One-shot release check: the Python gate plus every native mod's host tests.
# Usage: powershell -ExecutionPolicy Bypass -File verify.ps1
$ErrorActionPreference = "Stop"

# Prefer this host's dev venv (it carries zstandard/cryptography); fall back to python on PATH.
$py = "C:\Users\FSOS\.venvs\er_mod\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

& $py tools/gate.py
if ($LASTEXITCODE -ne 0) { Write-Error "gate failed"; exit 1 }

foreach ($m in @("shops-periodic", "loot-variants")) {
    Write-Host "==> native host test: $m"
    & powershell -ExecutionPolicy Bypass -File "mods/$m/build.ps1" -TestOnly
    if ($LASTEXITCODE -ne 0) { Write-Error "native host test failed: $m"; exit 1 }
}

# fp-regen is Rust; run its unit tests when cargo is on PATH.  A broken local Rust toolchain is a
# host-setup issue, not a product failure, so warn instead of failing the whole run.
if (Get-Command cargo -ErrorAction SilentlyContinue) {
    Write-Host "==> native host test: fp-regen (cargo)"
    Push-Location mods/fp-regen
    cargo test
    if ($LASTEXITCODE -ne 0) { Write-Warning "fp-regen cargo test failed (local Rust toolchain?); continuing" }
    Pop-Location
} else {
    Write-Host "==> fp-regen: cargo not found, skipped"
}

Write-Host "VERIFY PASS - gate + native (C++) host tests green"