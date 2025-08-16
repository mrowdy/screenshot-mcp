"""Integration tests for Windows-specific functionality."""

import base64
import platform
import subprocess
import time
from pathlib import Path

import pytest
from mcp_windows_vision.config import get_helper_path
from mcp_windows_vision.helper_client import HelperClient
from mcp_windows_vision.models import ScreenshotWindowParams

pytestmark = pytest.mark.windows


def is_windows() -> bool:
    """Check if running on Windows."""
    return platform.system() == "Windows"


def skip_if_not_windows() -> None:
    """Skip test if not running on Windows."""
    if not is_windows():
        pytest.skip("Windows-only test")


@pytest.fixture(scope="session")
def test_window_process():
    """Start a test window process for screenshots."""
    skip_if_not_windows()

    # Try to start notepad as a test window
    try:
        process = subprocess.Popen(["notepad.exe"])
        time.sleep(2)  # Give notepad time to start and render
        yield process
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
    except FileNotFoundError:
        pytest.skip("Notepad not available for testing")


@pytest.fixture
def helper_path():
    """Get the path to the helper binary."""
    try:
        return get_helper_path()
    except FileNotFoundError:
        pytest.skip(
            "Helper binary not found. Please build it first with: cargo build --release"
        )


class TestHelperBinaryExists:
    """Test that the helper binary exists and can be executed."""

    def test_helper_binary_exists(self, helper_path: Path) -> None:
        """Test that helper binary exists."""
        skip_if_not_windows()
        assert helper_path.exists(), f"Helper binary not found at {helper_path}"
        assert helper_path.is_file(), f"Helper path is not a file: {helper_path}"

    def test_helper_binary_executable(self, helper_path: Path) -> None:
        """Test that helper binary is executable."""
        skip_if_not_windows()

        # Try to run the helper with --help or invalid args to see if it responds
        try:
            result = subprocess.run(
                [str(helper_path)],
                check=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
            # The helper should exit with error code 1 when run without --stdio
            assert result.returncode == 1
        except subprocess.TimeoutExpired:
            pytest.fail("Helper binary did not respond within timeout")
        except Exception as e:
            pytest.fail(f"Could not execute helper binary: {e}")


class TestListWindows:
    """Test listing windows functionality."""

    @pytest.mark.asyncio
    async def test_list_windows_basic(self, helper_path: Path) -> None:
        """Test basic window listing."""
        skip_if_not_windows()

        async with HelperClient(helper_path=helper_path) as client:
            result = await client.list_open_windows()

            # Should have at least some windows
            assert len(result.windows) > 0

            # Check that each window has required fields
            for window in result.windows:
                assert window.hwnd.startswith("0x")
                assert len(window.hwnd) == 10  # 0x + 8 hex digits
                assert window.pid > 0
                assert isinstance(window.title, str)
                assert window.rect.width > 0
                assert window.rect.height > 0
                assert window.z_order >= 0
                assert window.is_visible is True  # We only get visible windows

    @pytest.mark.asyncio
    async def test_window_metadata_consistency(self, helper_path: Path) -> None:
        """Test that window metadata is consistent."""
        skip_if_not_windows()

        async with HelperClient(helper_path=helper_path) as client:
            result = await client.list_open_windows()

            # Check z_order is sequential and starts from 0
            z_orders = [w.z_order for w in result.windows]
            assert z_orders == list(range(len(z_orders)))

            # Check that HWNDs are unique
            hwnds = [w.hwnd for w in result.windows]
            assert len(hwnds) == len(set(hwnds))

            # Check that positions and sizes are reasonable
            for window in result.windows:
                # Positions can be negative (multi-monitor setups)
                assert abs(window.rect.x) < 10000
                assert abs(window.rect.y) < 10000

                # Sizes should be positive and reasonable
                assert 0 < window.rect.width < 10000
                assert 0 < window.rect.height < 10000


class TestScreenshotWindow:
    """Test window screenshot functionality."""

    @pytest.mark.asyncio
    async def test_screenshot_by_pid(
        self, helper_path: Path, test_window_process: subprocess.Popen
    ) -> None:
        """Test taking screenshot by PID."""
        skip_if_not_windows()

        pid = test_window_process.pid
        params = ScreenshotWindowParams(pid=pid, format="png")

        async with HelperClient(helper_path=helper_path) as client:
            result = await client.screenshot_window(params)

            image = result.image
            assert image.mime_type == "image/png"
            assert image.width > 0
            assert image.height > 0

            # Verify base64 decodes properly
            image_data = base64.b64decode(image.data_base64)
            assert len(image_data) > 0

            # Check that it starts with PNG signature
            assert image_data[:8] == b"\x89PNG\r\n\x1a\n"

            # Check window metadata
            assert image.window is not None
            assert image.window.pid == pid
            assert image.window.hwnd.startswith("0x")

    @pytest.mark.asyncio
    async def test_screenshot_by_hwnd(self, helper_path: Path) -> None:
        """Test taking screenshot by HWND."""
        skip_if_not_windows()

        # First get a list of windows to find a suitable target
        async with HelperClient(helper_path=helper_path) as client:
            windows_result = await client.list_open_windows()

            # Find a reasonably sized window that's not minimized
            target_window = None
            for window in windows_result.windows:
                if (
                    not window.is_minimized
                    and window.rect.width >= 100
                    and window.rect.height >= 100
                ):
                    target_window = window
                    break

            if target_window is None:
                pytest.skip("No suitable window found for screenshot test")

            # Take screenshot by HWND
            params = ScreenshotWindowParams(hwnd=target_window.hwnd, format="png")
            result = await client.screenshot_window(params)

            image = result.image
            assert image.mime_type == "image/png"
            assert image.width > 0
            assert image.height > 0

            # Dimensions should match or be close to the window size
            # (may differ due to borders, DPI scaling, etc.)
            assert abs(image.width - target_window.rect.width) <= 50
            assert abs(image.height - target_window.rect.height) <= 50

    @pytest.mark.asyncio
    async def test_screenshot_jpeg_format(
        self, helper_path: Path, test_window_process: subprocess.Popen
    ) -> None:
        """Test JPEG format screenshot."""
        skip_if_not_windows()

        pid = test_window_process.pid
        params = ScreenshotWindowParams(pid=pid, format="jpeg", quality=80)

        async with HelperClient(helper_path=helper_path) as client:
            result = await client.screenshot_window(params)

            image = result.image
            assert image.mime_type == "image/jpeg"

            # Verify JPEG signature
            image_data = base64.b64decode(image.data_base64)
            assert image_data[:2] == b"\xff\xd8"  # JPEG SOI marker

    @pytest.mark.asyncio
    async def test_screenshot_nonexistent_window(self, helper_path: Path) -> None:
        """Test screenshot of nonexistent window."""
        skip_if_not_windows()

        params = ScreenshotWindowParams(hwnd="0x99999999")

        async with HelperClient(helper_path=helper_path) as client:
            with pytest.raises(Exception):  # Should raise some kind of error
                await client.screenshot_window(params)

    @pytest.mark.asyncio
    async def test_screenshot_invalid_pid(self, helper_path: Path) -> None:
        """Test screenshot with invalid PID."""
        skip_if_not_windows()

        params = ScreenshotWindowParams(pid=99999)  # Very unlikely to exist

        async with HelperClient(helper_path=helper_path) as client:
            with pytest.raises(Exception):  # Should raise some kind of error
                await client.screenshot_window(params)


class TestErrorHandling:
    """Test error handling in various scenarios."""

    @pytest.mark.asyncio
    async def test_minimized_window_handling(self, helper_path: Path) -> None:
        """Test handling of minimized windows."""
        skip_if_not_windows()

        async with HelperClient(helper_path=helper_path) as client:
            # Get list of windows
            result = await client.list_open_windows()

            # Find a minimized window if any
            minimized_windows = [w for w in result.windows if w.is_minimized]

            if minimized_windows:
                window = minimized_windows[0]
                params = ScreenshotWindowParams(hwnd=window.hwnd)

                # Should handle minimized window gracefully
                # (either succeed or fail with appropriate error)
                try:
                    await client.screenshot_window(params)
                except Exception as e:
                    # Error message should indicate the issue
                    assert (
                        "minimized" in str(e).lower() or "not visible" in str(e).lower()
                    )
            else:
                pytest.skip("No minimized windows found for testing")


class TestPerformance:
    """Test performance characteristics."""

    @pytest.mark.asyncio
    async def test_list_windows_performance(self, helper_path: Path) -> None:
        """Test that listing windows completes in reasonable time."""
        skip_if_not_windows()

        async with HelperClient(helper_path=helper_path) as client:
            start_time = time.time()
            await client.list_open_windows()
            elapsed = time.time() - start_time

            # Should complete within 5 seconds even on slow systems
            assert elapsed < 5.0

    @pytest.mark.asyncio
    async def test_multiple_requests(self, helper_path: Path) -> None:
        """Test multiple requests in sequence."""
        skip_if_not_windows()

        async with HelperClient(helper_path=helper_path) as client:
            # Multiple list requests should all succeed
            for _ in range(3):
                result = await client.list_open_windows()
                assert len(result.windows) > 0
