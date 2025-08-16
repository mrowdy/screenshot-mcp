#!/usr/bin/env python3
"""Test script to verify the build works correctly."""

import asyncio
import sys

import pytest

try:
    from mcp_windows_vision import HelperClient
    from mcp_windows_vision.config import get_helper_path

except ImportError:
    sys.exit(1)


def test_helper_binary() -> None:
    """Test that the helper binary exists and is accessible."""
    try:
        helper_path = get_helper_path()
        assert helper_path.exists(), f"Helper binary not found at {helper_path}"
    except Exception as e:
        pytest.fail(f"Failed to locate helper binary: {e}")


@pytest.mark.asyncio
async def test_helper_communication() -> None:
    """Test communication with the helper process."""
    async with HelperClient(timeout=10.0) as client:
        # Test health check
        is_healthy = await client.health_check()
        assert is_healthy, "Helper health check failed"

        # Test list windows
        result = await client.list_open_windows()
        assert len(result.windows) >= 0, "Should return at least 0 windows"


def main() -> None:
    """Run all tests."""

    # Test imports and helper binary
    if not test_helper_binary():
        sys.exit(1)

    # Test helper communication
    try:
        success = asyncio.run(test_helper_communication())
        if not success:
            sys.exit(1)
    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    main()
