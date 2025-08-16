"""Tests for helper client."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from mcp_windows_vision.errors import HelperCommunicationError, HelperProcessError
from mcp_windows_vision.helper_client import HelperClient
from mcp_windows_vision.models import ScreenshotWindowParams


class MockProcess:
    """Mock subprocess for testing."""

    def __init__(
        self, ready_msg: str | None = None, responses: list[str] | None = None
    ) -> None:
        self.stdin = MagicMock()
        self.stdout = MagicMock()
        self.stderr = MagicMock()

        self.ready_msg = ready_msg or '{"type": "ready", "version": "0.1.0"}'
        self.responses = responses or []
        self.response_index = 0
        self.sent_ready = False
        self.requests = []  # Track requests

        # Set up stdout.readline to return ready message first, then responses
        def readline():
            if not self.sent_ready:
                self.sent_ready = True
                return self.ready_msg + "\n"
            if self.response_index < len(self.responses):
                response = self.responses[self.response_index]
                self.response_index += 1
                return response + "\n"
            return ""

        self.stdout.readline.side_effect = readline

        # Set up stdin.write to capture requests
        def write_and_flush(data: str) -> int:
            if data.strip():
                try:
                    request = json.loads(data.strip())
                    self.requests.append(request)
                    # Auto-generate response if needed
                    if hasattr(self, "auto_respond") and self.auto_respond:
                        self._generate_response(request)
                except json.JSONDecodeError:
                    pass
            return len(data)

        self.stdin.write.side_effect = write_and_flush
        self.stdin.flush.side_effect = lambda: None

    def _generate_response(self, request: dict) -> None:
        """Auto-generate a response for a request."""
        request_id = request.get("id", "unknown")
        method = request.get("method", "unknown")

        if method == "list_open_windows":
            response = {
                "id": request_id,
                "result": {
                    "windows": [
                        {
                            "hwnd": "0x12345678",
                            "pid": 1234,
                            "title": "Test Window",
                            "rect": {"x": 0, "y": 0, "width": 800, "height": 600},
                            "is_visible": True,
                            "is_minimized": False,
                            "z_order": 0,
                            "exe_path": "C:\\test.exe",
                        }
                    ]
                },
            }
        elif method == "screenshot_window":
            response = {
                "id": request_id,
                "result": {
                    "image": {
                        "mime_type": "image/png",
                        "width": 100,
                        "height": 50,
                        "data_base64": "ZmFrZSBpbWFnZSBkYXRh",
                        "window": {
                            "hwnd": "0x12345678",
                            "pid": 1234,
                            "title": "Test Window",
                            "rect": {"x": 0, "y": 0, "width": 100, "height": 50},
                            "is_visible": True,
                            "is_minimized": False,
                            "z_order": 0,
                            "exe_path": None,
                        },
                    }
                },
            }
        elif method == "health_check":
            response = {"id": request_id, "result": {"status": "ok"}}
        else:
            response = {
                "id": request_id,
                "error": {
                    "code": "UNKNOWN_METHOD",
                    "message": f"Unknown method: {method}",
                },
            }

        self.responses.append(json.dumps(response))

    def poll(self) -> None:
        """Mock poll method."""
        return  # Process is running

    def wait(self) -> int:
        """Mock wait method."""
        return 0

    def terminate(self) -> None:
        """Mock terminate method."""

    def kill(self) -> None:
        """Mock kill method."""


class TestHelperClient:
    """Tests for HelperClient."""

    @pytest.fixture
    def mock_helper_path(self, tmp_path: Path) -> Path:
        """Create a mock helper executable."""
        helper_path = tmp_path / "helper.exe"
        helper_path.write_text("fake helper")
        return helper_path

    @pytest.mark.asyncio
    async def test_start_and_stop(self, mock_helper_path: Path) -> None:
        """Test starting and stopping the helper."""
        mock_process = MockProcess()

        with patch("subprocess.Popen", return_value=mock_process):
            client = HelperClient(helper_path=mock_helper_path, timeout=1.0)

            await client.start()
            assert client._ready is True

            await client.stop()
            assert client.process is None
            assert client._ready is False

    @pytest.mark.asyncio
    async def test_context_manager(self, mock_helper_path: Path) -> None:
        """Test using client as async context manager."""
        mock_process = MockProcess()

        with patch("subprocess.Popen", return_value=mock_process):
            async with HelperClient(
                helper_path=mock_helper_path, timeout=1.0
            ) as client:
                assert client._ready is True

            assert client.process is None
            assert client._ready is False

    @pytest.mark.asyncio
    async def test_helper_not_found(self, tmp_path: Path) -> None:
        """Test error when helper binary not found."""
        nonexistent_path = tmp_path / "nonexistent.exe"

        client = HelperClient(helper_path=nonexistent_path)

        with pytest.raises(HelperProcessError, match="Helper binary not found"):
            await client.start()

    @pytest.mark.asyncio
    async def test_invalid_ready_message(self, mock_helper_path: Path) -> None:
        """Test error with invalid ready message."""
        mock_process = MockProcess(ready_msg='{"type": "error"}')

        with patch("subprocess.Popen", return_value=mock_process):
            client = HelperClient(helper_path=mock_helper_path, timeout=1.0)

            with pytest.raises(HelperProcessError, match="Unexpected ready message"):
                await client.start()

    @pytest.mark.asyncio
    async def test_ready_timeout(self, mock_helper_path: Path) -> None:
        """Test timeout waiting for ready message."""
        mock_process = MockProcess()
        mock_process.stdout.readline.side_effect = lambda: ""  # EOF

        with patch("subprocess.Popen", return_value=mock_process):
            client = HelperClient(helper_path=mock_helper_path, timeout=0.1)

            with pytest.raises(HelperProcessError, match="ready message"):
                await client.start()

    @pytest.mark.asyncio
    async def test_list_windows_request(self, mock_helper_path: Path) -> None:
        """Test list_windows request."""
        mock_process = MockProcess()
        mock_process.auto_respond = True  # Enable auto-response generation

        with patch("subprocess.Popen", return_value=mock_process):
            async with HelperClient(
                helper_path=mock_helper_path, timeout=1.0
            ) as client:
                # Mock the UUID generation to match our response
                with patch("uuid.uuid4") as mock_uuid:
                    mock_uuid.return_value.hex = "test-id"
                    result = await client.list_open_windows()

                    assert len(result.windows) == 1
                    window = result.windows[0]
                    assert window.hwnd == "0x12345678"
                    assert window.pid == 1234
                    assert window.title == "Test Window"

    @pytest.mark.asyncio
    async def test_screenshot_window_request(self, mock_helper_path: Path) -> None:
        """Test screenshot_window request."""
        mock_process = MockProcess()
        mock_process.auto_respond = True  # Enable auto-response generation

        with patch("subprocess.Popen", return_value=mock_process):
            async with HelperClient(
                helper_path=mock_helper_path, timeout=1.0
            ) as client:
                params = ScreenshotWindowParams(hwnd="0x12345678")

                with patch("uuid.uuid4") as mock_uuid:
                    mock_uuid.return_value.hex = "test-id"
                    result = await client.screenshot_window(params)

                    image = result.image
                    assert image.mime_type == "image/png"
                    assert image.width == 100
                    assert image.height == 50
                    assert image.data_base64 == "ZmFrZSBpbWFnZSBkYXRh"
                    assert image.window is not None
                    assert image.window.hwnd == "0x12345678"

    @pytest.mark.asyncio
    async def test_error_response(self, mock_helper_path: Path) -> None:
        """Test handling of error response."""
        error_response = {
            "id": "test-id",
            "error": {"code": "NOT_FOUND", "message": "Window not found"},
        }

        mock_process = MockProcess(responses=[json.dumps(error_response)])

        with patch("subprocess.Popen", return_value=mock_process):
            async with HelperClient(
                helper_path=mock_helper_path, timeout=1.0
            ) as client:
                with patch("uuid.uuid4") as mock_uuid:
                    mock_uuid.return_value.hex = "test-id"
                    with pytest.raises(Exception, match="Window not found"):
                        await client.list_open_windows()

    @pytest.mark.asyncio
    async def test_request_timeout(self, mock_helper_path: Path) -> None:
        """Test request timeout."""
        mock_process = MockProcess(responses=[])  # No responses

        # Override readline to simulate no response after ready message
        def timeout_readline():
            if not mock_process.sent_ready:
                mock_process.sent_ready = True
                return '{"type": "ready", "version": "0.1.0"}\n'
            # Simulate hanging - never return
            import time

            time.sleep(1)
            return ""

        mock_process.stdout.readline.side_effect = timeout_readline

        with patch("subprocess.Popen", return_value=mock_process):
            async with HelperClient(
                helper_path=mock_helper_path, timeout=0.1
            ) as client:
                with pytest.raises(HelperCommunicationError, match="timed out"):
                    await client.list_open_windows()

    @pytest.mark.asyncio
    async def test_health_check_healthy(self, mock_helper_path: Path) -> None:
        """Test health check when healthy."""
        mock_process = MockProcess()
        mock_process.auto_respond = True  # Enable auto-response generation

        with patch("subprocess.Popen", return_value=mock_process):
            async with HelperClient(
                helper_path=mock_helper_path, timeout=1.0
            ) as client:
                with patch("uuid.uuid4") as mock_uuid:
                    mock_uuid.return_value.hex = "test-id"
                    is_healthy = await client.health_check()
                    assert is_healthy is True

    @pytest.mark.asyncio
    async def test_health_check_unhealthy(self, mock_helper_path: Path) -> None:
        """Test health check when unhealthy."""
        mock_process = MockProcess()
        mock_process.poll = MagicMock(return_value=1)  # Process exited

        with patch("subprocess.Popen", return_value=mock_process):
            async with HelperClient(
                helper_path=mock_helper_path, timeout=1.0
            ) as client:
                is_healthy = await client.health_check()
                assert is_healthy is False
