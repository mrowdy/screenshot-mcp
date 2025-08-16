# Windows Screenshot MCP

A Windows-only screenshot service for the Model Context Protocol (MCP) that provides window enumeration and screenshot capabilities. This service uses a high-performance Rust helper binary for Windows-specific operations while exposing a clean Python MCP interface.

## Features

- **Window Enumeration**: List all visible top-level windows with metadata (PID, title, position, z-order)
- **Window Screenshots**: Capture screenshots of specific windows using Windows Graphics Capture API
- **Foreground Capture**: Automatically brings target windows to the foreground to ensure successful screenshot capture
- **High Performance**: Rust-based helper for optimal Windows integration
- **Multiple Formats**: Support for PNG and JPEG output with quality control
- **Error Handling**: Robust handling of minimized, elevated, and secure windows
- **MCP Integration**: Full Model Context Protocol server implementation
- **CLI Interface**: Command-line tools for debugging and testing

## Requirements

- **Windows 10 1903+ or Windows 11**
- **Python 3.10+**
- **.NET Framework** (for Windows Graphics Capture API)

## Installation

### From PyPI (Recommended)

```bash
pip install windows-screenshot-mcp
```

### From Source

```bash
# Clone the repository
git clone https://github.com/mrowdy/windows-screenshot-mcp.git
cd windows-screenshot-mcp

# Build using the provided script (recommended)
# Windows Command Prompt:
scripts\build.bat

# Or PowerShell:
scripts\build.ps1

# Or manual build:
cd rust_helper && cargo build --release && cd ..
pip install -e .
```

## Quick Start

### Command Line Interface

```bash
# List all open windows
windows-screenshot-mcp list

# Take a screenshot by window handle
windows-screenshot-mcp shot --hwnd 0x12345678 --out screenshot.png

# Take a screenshot by process ID
windows-screenshot-mcp shot --pid 1234 --format jpeg --quality 90

# Check if the service is working
windows-screenshot-mcp health
```

### MCP Server

Run the MCP server for integration with MCP clients:

```bash
python -m mcp_windows_vision.server
```

### As a Library

```python
import asyncio
from mcp_windows_vision import HelperClient, ScreenshotWindowParams

async def main():
    async with HelperClient() as client:
        # List windows
        windows = await client.list_open_windows()
        for window in windows.windows:
            print(f"{window.title} (PID: {window.pid})")
        
        # Take screenshot
        if windows.windows:
            params = ScreenshotWindowParams(
                pid=windows.windows[0].pid,
                format="png"
            )
            result = await client.screenshot_window(params)
            print(f"Captured {result.image.width}x{result.image.height} image")

asyncio.run(main())
```

## MCP Tools

This package provides the following MCP tools:

### `list_open_windows`

Lists all visible top-level windows with detailed metadata.

**Parameters**: None

**Returns**: Array of window objects with:
- `hwnd`: Window handle (hex format)
- `pid`: Process ID
- `title`: Window title
- `rect`: Position and size `{x, y, width, height}`
- `is_visible`: Always true (only visible windows returned)
- `is_minimized`: Whether window is minimized
- `z_order`: Z-order (0 = topmost)
- `exe_path`: Executable path (if accessible)

### `screenshot_window`

Captures a screenshot of a specific window.

**Parameters**:
- `hwnd` (string, optional): Window handle in hex format (0x12345678)
- `pid` (integer, optional): Process ID
- `format` (string, optional): Image format ("png" or "jpeg", default: "png")
- `quality` (integer, optional): JPEG quality 1-100 (default: 90)

**Returns**: Base64-encoded image with metadata

### `screenshot_desktop`

*(Experimental)* Captures a screenshot of the desktop.

**Parameters**:
- `display` (integer, optional): Display index (default: 0)

## Claude Code MCP Integration

This package can be integrated with Claude Code via the Model Context Protocol (MCP) to provide screenshot and window management capabilities directly within your coding sessions.

### Installation for Claude Code

#### Option 1: Install from PyPI and Add to Claude Code

```bash
# Install the package
pip install windows-screenshot-mcp

# Add the MCP server to Claude Code
claude mcp add windows-screenshot-mcp -- python -m mcp_windows_vision.server
```

#### Option 2: Add from Source

```bash
# Clone and build the project
git clone https://github.com/mrowdy/windows-screenshot-mcp.git
cd windows-screenshot-mcp
scripts\build.bat  # or scripts\build.ps1 for PowerShell

# Add to Claude Code
claude mcp add windows-screenshot-mcp -- python -m mcp_windows_vision.server
```

#### Option 3: Add via JSON Configuration

```bash
claude mcp add-json windows-screenshot-mcp '{
  "type": "stdio",
  "command": "python",
  "args": ["-m", "mcp_windows_vision.server"],
  "env": {}
}'
```

### Verify Installation

```bash
# List configured MCP servers
claude mcp list

# Get details for this server
claude mcp get windows-screenshot-mcp

# Check server status within Claude Code
> /mcp
```

### Usage in Claude Code

Once installed, you can use the MCP tools directly in Claude Code:

- **List Windows**: Ask Claude to "list all open windows" or "show me the current windows"
- **Take Screenshots**: Request "take a screenshot of the active window" or "capture the Visual Studio Code window"
- **Window Analysis**: Ask Claude to "analyze the window layout" or "find windows by process name"

The MCP tools will be available as:
- `mcp__windows_screenshot_mcp__list_open_windows`
- `mcp__windows_screenshot_mcp__screenshot_window`
- `mcp__windows_screenshot_mcp__screenshot_desktop`

## Window Behavior

### Foreground Window Management

When capturing screenshots, this MCP server automatically brings the target window to the foreground to ensure successful capture. This behavior is necessary because:

1. **Windows Graphics Capture API Requirements**: The underlying Windows Graphics Capture API works most reliably when the target window is visible and in the foreground
2. **Accurate Content Capture**: Background windows may have stale or incomplete visual content, especially if they haven't been updated recently
3. **Consistent Results**: Foreground capture ensures that screenshots accurately represent the current state of the application

**Important Notes:**
- The target window will briefly appear on top of other windows during capture
- This may interrupt your current workflow momentarily
- The window focus is automatically restored after capture completes
- Minimized windows are automatically restored to their previous state after capture

### Window State Handling

- **Minimized Windows**: Temporarily restored for capture, then re-minimized
- **Hidden Windows**: May fail to capture or return empty images
- **Elevated Windows**: Cannot be captured due to security restrictions
- **Multi-Monitor Setup**: Works across all connected displays

## Configuration

Configure the service using environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `MCP_WV_HELPER_PATH` | Path to Rust helper binary | Auto-detected |
| `MCP_WV_LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | INFO |
| `MCP_WV_CAPTURE_FORMAT` | Default image format (png, jpeg) | png |
| `MCP_WV_REDACT_TITLES` | Hide window titles in responses (0, 1) | 0 |
| `MCP_WV_HELPER_TIMEOUT` | Helper process timeout in seconds | 30.0 |

## Examples

### Basic Window Listing

```bash
$ windows-screenshot-mcp list
Found 15 windows:

HWND         PID      Size         Position     Z-Order  Min   Title
--------------------------------------------------------------------------------
0x00123ABC   1234     1920x1080    (0,0)        0        No    Visual Studio Code
0x00456DEF   5678     800x600      (100,100)    1        No    Notepad
0x00789012   9012     1024x768     (200,200)    2        Yes   Calculator
```

### Screenshot with Different Formats

```bash
# PNG screenshot (default)
windows-screenshot-mcp shot --pid 1234 --out window.png

# High-quality JPEG
windows-screenshot-mcp shot --hwnd 0x123456 --format jpeg --quality 95 --out window.jpg

# Auto-generated filename
windows-screenshot-mcp shot --pid 1234
# Saves to: "Visual Studio Code_1234.png"
```


## Limitations

### Security Restrictions

- **Elevated Windows**: Cannot capture screenshots of windows running with higher privileges
- **Secure Desktop**: Cannot access UAC prompts, lock screen, or secure desktop
- **Protected Content**: Some applications may block screenshot capture

### Window State Limitations

- **Minimized Windows**: Screenshots may fail or return empty images
- **Occluded Windows**: Screenshots capture the current visual state (may be partially hidden)
- **Multi-Monitor**: Window coordinates are in physical pixels across all monitors

### Performance Considerations

- **First Screenshot**: May be slower due to Graphics Capture API initialization
- **Large Windows**: Memory usage scales with window size
- **Rapid Requests**: Helper process is reused for better performance

## Troubleshooting

### Helper Binary Not Found

```
FileNotFoundError: Helper binary not found
```

**Solutions**:
1. Ensure the package was installed correctly: `pip install --upgrade windows-screenshot-mcp`
2. Build from source: `cd rust_helper && cargo build --release`
3. Set custom path: `set MCP_WV_HELPER_PATH=C:\path\to\helper.exe`

### Access Denied Errors

```
WindowsVisionError: Access denied: Cannot capture elevated window
```

**Solutions**:
1. Run your application as Administrator (not recommended for security)
2. Use a different target window that's not elevated
3. Check if antivirus is blocking the helper binary

### Graphics Capture Failures

```
ServiceUnavailableError: Graphics capture not available
```

**Solutions**:
1. Ensure you're on Windows 10 1903+ or Windows 11
2. Update graphics drivers
3. The service will fall back to `PrintWindow` automatically

### DPI Scaling Issues

If screenshots appear the wrong size:

1. Set DPI awareness in your application manifest
2. Use physical pixel coordinates from window metadata
3. Check `GetDpiForWindow` results in logs with `MCP_WV_LOG_LEVEL=DEBUG`

### Performance Issues

If screenshots are slow:

1. Use PNG format for faster encoding
2. Reduce JPEG quality for smaller files
3. Keep the helper process running (use as context manager)
4. Monitor memory usage with large windows

## Development

### Building from Source

*Note: Build scripts and integration tests have been moved to `scripts/` and `tests/integration/` directories respectively for better organization.*

```bash
# Use provided build scripts (recommended)
scripts\build.bat            # Windows Command Prompt
scripts\build.ps1           # PowerShell

# Or manual build:
cd rust_helper && cargo build --release && cd ..
pip install -e .[dev]

# Run tests
pytest tests/ -v

# Run only unit tests
pytest tests/ -v -m "not windows"

# Run integration tests
pytest tests/integration/ -v

# Format and lint code
ruff format src_py/ tests/
ruff check src_py/ tests/
cargo fmt --all
```

### Project Structure

```
├── scripts/                 # Build and utility scripts
│   ├── build.bat           # Windows build script
│   ├── build.ps1           # PowerShell build script
│   └── setup.py            # Custom setup with Rust building
├── rust_helper/            # Rust helper binary
│   ├── src/
│   │   ├── main.rs         # Entry point and JSONL handling
│   │   ├── capture.rs      # Screenshot capture logic
│   │   ├── enumerate.rs    # Window enumeration
│   │   ├── encode.rs       # Image encoding
│   │   ├── errors.rs       # Error handling
│   │   ├── ipc.rs          # IPC protocol definitions
│   │   └── dpi.rs          # DPI awareness utilities
│   └── Cargo.toml
├── src_py/
│   └── mcp_windows_vision/
│       ├── __init__.py
│       ├── models.py       # Pydantic models
│       ├── server.py       # MCP server implementation
│       ├── helper_client.py # Helper process client
│       ├── cli.py          # Command-line interface
│       ├── config.py       # Configuration
│       ├── errors.py       # Exception classes
│       └── logging_conf.py # Logging setup
├── tests/                  # Unit tests
│   ├── test_helper_client.py
│   ├── test_models.py
│   ├── test_integration_windows.py
│   └── integration/        # Integration tests
│       ├── test_build.py   # Build verification
│       └── test_mcp_integration.py # MCP functionality
└── .github/workflows/      # CI/CD pipeline
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass: `pytest tests/`
6. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Development

### Setting up Development Environment

1. **Clone the repository**:
   ```bash
   git clone https://github.com/mrowdy/windows-screenshot-mcp.git
   cd windows-screenshot-mcp
   ```

2. **Install development dependencies**:
   ```bash
   pip install -e .[dev]
   ```

3. **Set up pre-commit hooks** (recommended):
   ```bash
   pre-commit install
   ```

4. **Build the Rust helper**:
   ```bash
   cd rust_helper
   cargo build --release
   ```

### Code Quality Tools

The project uses several tools to maintain code quality:

- **Formatting**: `ruff format src_py/ tests/`
- **Linting**: `ruff check src_py/ tests/`
- **Type checking**: `mypy src_py/`
- **Testing**: `pytest tests/ -v`

#### Running All CI Checks Locally

To ensure your code will pass CI before pushing, run:

**Windows (PowerShell):**
```powershell
./scripts/check-ci.ps1
```

**Unix/Linux/macOS:**
```bash
./scripts/check-ci.sh
```

This script runs all the same checks that CI does and provides clear feedback on any issues.

### Pre-commit Hooks

The repository includes pre-commit hooks that automatically:
- Format code with ruff
- Fix common linting issues
- Check for trailing whitespace and file endings
- Validate TOML and YAML files

Install them with:
```bash
pre-commit install
```

All code is automatically formatted and linted before commits when using pre-commit hooks.

## Security

### ⚠️ Important Security Considerations

This tool has powerful screenshot capabilities that can potentially capture sensitive information. Please be aware of the following security implications:

#### Sensitive Information Exposure

- **Password Fields**: Screenshots may capture visible passwords, even if they appear as dots/asterisks
- **Personal Data**: Any personal information displayed on screen will be captured
- **Financial Information**: Banking details, credit card numbers, and financial data in visible windows
- **Private Communications**: Chat messages, emails, and other private communications
- **API Keys and Tokens**: Development environments may expose sensitive credentials
- **Confidential Documents**: Any confidential or proprietary information displayed on screen

#### Recommended Security Practices

1. **Review Before Sharing**: Always review screenshots before sharing them with AI assistants or storing them
2. **Secure Storage**: Store captured screenshots in secure locations with appropriate access controls
3. **Temporary Files**: Be aware that screenshots are saved to disk and may persist after use
4. **Network Transmission**: Screenshots may be transmitted to AI services - ensure you trust the recipient
5. **Audit Access**: Regularly review what applications and windows are being captured
6. **Production Environments**: Exercise extreme caution when using this tool in production or enterprise environments

#### System Access Requirements

This tool requires access to:
- Window information and metadata for all running applications
- Screenshot capabilities for any visible window
- Ability to bring windows to the foreground
- File system access to save captured images

### Usage Responsibility

**Users are solely responsible for ensuring that captured screenshots do not contain sensitive, confidential, or personally identifiable information that should not be exposed.** Always verify the content of screenshots before sharing or transmitting them.

For security issues, please report them privately to the maintainers.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and release notes.