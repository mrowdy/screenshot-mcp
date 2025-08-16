# PowerShell build script for MCP Windows Vision

Write-Host "Building MCP Windows Vision..." -ForegroundColor Green

Write-Host "`nBuilding Rust helper binary..." -ForegroundColor Yellow
Set-Location .\..\rust_helper
cargo build --release
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to build Rust helper"
    exit 1
}
Set-Location ..\scripts

Write-Host "`nCopying helper binary to package..." -ForegroundColor Yellow
$packageDir = "..\src_py\mcp_windows_vision\_vendor\helper"
if (!(Test-Path $packageDir)) {
    New-Item -ItemType Directory -Path $packageDir -Force | Out-Null
}
Copy-Item "..\rust_helper\target\release\helper.exe" "$packageDir\helper.exe"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to copy helper binary"
    exit 1
}

Write-Host "`nInstalling Python package in development mode..." -ForegroundColor Yellow
Set-Location ..
pip install -e .
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to install Python package"
    exit 1
}

Write-Host "`nBuild completed successfully!" -ForegroundColor Green
Write-Host "`nTry these commands:" -ForegroundColor Cyan
Write-Host "  windows-screenshot-mcp health" -ForegroundColor White
Write-Host "  windows-screenshot-mcp list" -ForegroundColor White