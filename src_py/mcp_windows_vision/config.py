"""Configuration for MCP Windows Vision."""

import os
from pathlib import Path


def get_helper_path() -> Path:
    """Get path to the Rust helper binary."""
    # Check for override environment variable
    if helper_path := os.environ.get("MCP_WV_HELPER_PATH"):
        return Path(helper_path)

    # Default to bundled helper in package
    try:
        import importlib.resources

        # Python 3.12+ traversable API
        if hasattr(importlib.resources, "files"):
            package = importlib.resources.files("mcp_windows_vision")
            helper_path = package / "_vendor" / "helper" / "helper.exe"
            if helper_path.is_file():
                return Path(str(helper_path))

        # Fallback for older Python
        with importlib.resources.path(
            "mcp_windows_vision._vendor.helper", "helper.exe"
        ) as p:
            if p.exists():
                return p

    except (ImportError, FileNotFoundError):
        pass

    # Fallback to local development path
    current_dir = Path(__file__).parent.parent.parent
    dev_path = current_dir / "rust_helper" / "target" / "release" / "helper.exe"
    if dev_path.exists():
        return dev_path

    msg = (
        "Helper binary not found. Please build the Rust helper or set "
        "MCP_WV_HELPER_PATH"
    )
    raise FileNotFoundError(msg)


def get_log_level() -> str:
    """Get log level from environment."""
    return os.environ.get("MCP_WV_LOG_LEVEL", "INFO").upper()


def get_default_capture_format() -> str:
    """Get default capture format."""
    return os.environ.get("MCP_WV_CAPTURE_FORMAT", "png").lower()


def should_redact_titles() -> bool:
    """Whether to redact window titles in responses."""
    return os.environ.get("MCP_WV_REDACT_TITLES", "0") == "1"


def get_helper_timeout() -> float:
    """Get helper process timeout in seconds."""
    try:
        return float(os.environ.get("MCP_WV_HELPER_TIMEOUT", "30.0"))
    except ValueError:
        return 30.0
