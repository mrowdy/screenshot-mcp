# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-08-15

### Added
- Initial release of Windows Screenshot MCP
- Windows window enumeration with metadata (PID, title, rect, z-order)
- Window screenshot capture with automatic window focus
- Client area capture (excludes window borders and taskbar)
- MCP server with `list_open_windows` and `screenshot_window` tools
- CLI interface for debugging and testing (`windows-screenshot-mcp`)
- Support for PNG and JPEG output formats with quality control
- Comprehensive error handling for elevated/minimized/secure windows
- Python package with embedded Rust helper binary
- Dynamic window resize detection
- Foreground window targeting for accurate capture

### Technical
- Rust helper binary for high-performance Windows API integration
- Screen capture using BitBlt with client area coordinates
- SetForegroundWindow/BringWindowToTop for accurate targeting
- GetClientRect for precise content area detection
- JSONL communication protocol between Python and Rust

### Security
- Access control for elevated windows
- Safe handling of secure desktop scenarios
- No administrative privileges required for standard operations