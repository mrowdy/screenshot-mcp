@echo off
REM Build script for Windows Screenshot MCP

echo Building Windows Screenshot MCP...

echo.
echo Building Rust helper binary...
cd ..\rust_helper
cargo build --release
if errorlevel 1 (
    echo Failed to build Rust helper
    exit /b 1
)
cd ..\scripts

echo.
echo Copying helper binary to package...
if not exist "..\src_py\mcp_windows_vision\_vendor\helper" mkdir "..\src_py\mcp_windows_vision\_vendor\helper"
copy "..\rust_helper\target\release\helper.exe" "..\src_py\mcp_windows_vision\_vendor\helper\helper.exe"
if errorlevel 1 (
    echo Failed to copy helper binary
    exit /b 1
)

echo.
echo Installing Python package in development mode...
cd ..
pip install -e .
if errorlevel 1 (
    echo Failed to install Python package
    exit /b 1
)

echo.
echo Build completed successfully!
echo.
echo Try these commands:
echo   windows-screenshot-mcp health
echo   windows-screenshot-mcp list
echo.