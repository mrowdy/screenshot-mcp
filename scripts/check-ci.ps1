#!/usr/bin/env pwsh
# Script to check if code will pass CI locally

Write-Host "🔧 Running CI checks locally..." -ForegroundColor Cyan

# Check Python formatting
Write-Host "`n📝 Checking Python formatting..." -ForegroundColor Yellow
ruff format --check src_py/ tests/
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Formatting check failed!" -ForegroundColor Red
    Write-Host "To fix: ruff format src_py/ tests/" -ForegroundColor White
    exit 1
}
Write-Host "✅ Python formatting is correct" -ForegroundColor Green

# Check Python linting
Write-Host "`n🔍 Running Python linting..." -ForegroundColor Yellow
ruff check src_py/ tests/
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Linting check failed!" -ForegroundColor Red
    Write-Host "To fix: ruff check --fix src_py/ tests/" -ForegroundColor White
    exit 1
}
Write-Host "✅ Python linting passed" -ForegroundColor Green

# Check type checking
Write-Host "`n🔍 Running type checking..." -ForegroundColor Yellow
mypy src_py/
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  Type checking has issues (CI allows this to fail)" -ForegroundColor Yellow
} else {
    Write-Host "✅ Type checking passed" -ForegroundColor Green
}

# Run tests
Write-Host "`n🧪 Running Python tests..." -ForegroundColor Yellow
pytest tests/ -v -m "not windows"
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Unit tests failed!" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Unit tests passed" -ForegroundColor Green

# Check Rust formatting
Write-Host "`n🦀 Checking Rust formatting..." -ForegroundColor Yellow
Push-Location rust_helper
cargo fmt --all --check
$rustFmtResult = $LASTEXITCODE
Pop-Location
if ($rustFmtResult -ne 0) {
    Write-Host "❌ Rust formatting check failed!" -ForegroundColor Red
    Write-Host "To fix: cd rust_helper && cargo fmt --all" -ForegroundColor White
    exit 1
}
Write-Host "✅ Rust formatting is correct" -ForegroundColor Green

# Check Rust linting
Write-Host "`n🔍 Running Rust linting..." -ForegroundColor Yellow
Push-Location rust_helper
cargo clippy --all-targets --all-features -- -D warnings
$rustClippyResult = $LASTEXITCODE
Pop-Location
if ($rustClippyResult -ne 0) {
    Write-Host "❌ Rust linting failed!" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Rust linting passed" -ForegroundColor Green

Write-Host "`n🎉 All CI checks passed! Your code is ready for CI." -ForegroundColor Green