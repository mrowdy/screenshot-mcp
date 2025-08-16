#!/usr/bin/env python3
"""Quick test of MCP server functionality."""

import asyncio

import pytest
from mcp_windows_vision.helper_client import HelperClient
from mcp_windows_vision.models import ScreenshotWindowParams


@pytest.mark.asyncio
async def test_mcp_functionality() -> None:
    """Test the core MCP functionality without running the full server."""

    async with HelperClient() as client:
        windows_result = await client.list_open_windows()

        if windows_result.windows:
            for _i, window in enumerate(windows_result.windows[:3]):
                pass

        if windows_result.windows:
            # Find a reasonably sized window for testing
            test_window = None
            for window in windows_result.windows:
                if (
                    window.rect.width >= 100
                    and window.rect.height >= 100
                    and not window.is_minimized
                    and window.title.strip()
                ):
                    test_window = window
                    break

            if test_window:
                params = ScreenshotWindowParams(hwnd=test_window.hwnd, format="png")

                screenshot_result = await client.screenshot_window(params)
                image = screenshot_result.image

                # Save a test screenshot
                import base64
                import tempfile
                from pathlib import Path

                image_data = base64.b64decode(image.data_base64)
                with tempfile.TemporaryDirectory() as temp_dir:
                    test_path = Path(temp_dir) / "test_integration.png"
                    test_path.write_bytes(image_data)

                    # Verify the file was created and is valid
                    assert test_path.exists()
                    assert test_path.stat().st_size > 0

            else:
                pass

        try:
            # Try to screenshot a non-existent window
            bad_params = ScreenshotWindowParams(hwnd="0x99999999")
            await client.screenshot_window(bad_params)
        except Exception:
            pass


if __name__ == "__main__":
    asyncio.run(test_mcp_functionality())
