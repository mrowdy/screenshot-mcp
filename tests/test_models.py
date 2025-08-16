"""Tests for Pydantic models."""

import base64

import pytest
from mcp_windows_vision.models import (
    Image,
    ScreenshotWindowParams,
    Window,
    WindowRect,
)
from pydantic import ValidationError


class TestWindowRect:
    """Tests for WindowRect model."""

    def test_valid_rect(self) -> None:
        """Test valid rectangle."""
        rect = WindowRect(x=100, y=200, width=800, height=600)
        assert rect.x == 100
        assert rect.y == 200
        assert rect.width == 800
        assert rect.height == 600

    def test_negative_coordinates_allowed(self) -> None:
        """Test that negative coordinates are allowed."""
        rect = WindowRect(x=-100, y=-200, width=800, height=600)
        assert rect.x == -100
        assert rect.y == -200

    def test_zero_size_not_allowed(self) -> None:
        """Test that zero or negative size is not allowed."""
        with pytest.raises(ValidationError):
            WindowRect(x=0, y=0, width=0, height=600)

        with pytest.raises(ValidationError):
            WindowRect(x=0, y=0, width=800, height=0)

        with pytest.raises(ValidationError):
            WindowRect(x=0, y=0, width=-100, height=600)


class TestWindow:
    """Tests for Window model."""

    def test_valid_window(self) -> None:
        """Test valid window."""
        window = Window(
            hwnd="0x12345678",
            pid=1234,
            title="Test Window",
            rect=WindowRect(x=100, y=200, width=800, height=600),
            is_visible=True,
            is_minimized=False,
            z_order=0,
            exe_path="C:\\test.exe",
        )

        assert window.hwnd == "0x12345678"
        assert window.pid == 1234
        assert window.title == "Test Window"
        assert window.exe_path == "C:\\test.exe"

    def test_hwnd_validation(self) -> None:
        """Test HWND format validation."""
        # Valid formats
        valid_hwnds = ["0x12345678", "0xABCDEF01", "0x00000001"]
        for hwnd in valid_hwnds:
            window = Window(
                hwnd=hwnd,
                pid=1234,
                title="Test",
                rect=WindowRect(x=0, y=0, width=100, height=100),
                is_visible=True,
                is_minimized=False,
                z_order=0,
            )
            assert window.hwnd == hwnd

        # Invalid formats
        invalid_hwnds = [
            "12345678",  # Missing 0x
            "0x123",  # Too short
            "0x123456789",  # Too long
            "0xGHIJKLMN",  # Invalid hex
            "0X12345678",  # Wrong case for x
        ]

        for hwnd in invalid_hwnds:
            with pytest.raises(ValidationError):
                Window(
                    hwnd=hwnd,
                    pid=1234,
                    title="Test",
                    rect=WindowRect(x=0, y=0, width=100, height=100),
                    is_visible=True,
                    is_minimized=False,
                    z_order=0,
                )

    def test_optional_exe_path(self) -> None:
        """Test that exe_path is optional."""
        window = Window(
            hwnd="0x12345678",
            pid=1234,
            title="Test Window",
            rect=WindowRect(x=100, y=200, width=800, height=600),
            is_visible=True,
            is_minimized=False,
            z_order=0,
        )

        assert window.exe_path is None


class TestImage:
    """Tests for Image model."""

    def test_valid_image(self) -> None:
        """Test valid image."""
        # Create a simple base64-encoded PNG
        test_data = b"test image data"
        base64_data = base64.b64encode(test_data).decode()

        image = Image(
            mime_type="image/png",
            width=100,
            height=50,
            data_base64=base64_data,
        )

        assert image.mime_type == "image/png"
        assert image.width == 100
        assert image.height == 50
        assert image.data_base64 == base64_data
        assert image.window is None

    def test_invalid_base64(self) -> None:
        """Test invalid base64 data."""
        with pytest.raises(ValidationError):
            Image(
                mime_type="image/png",
                width=100,
                height=50,
                data_base64="not valid base64!@#",
            )

    def test_invalid_mime_type(self) -> None:
        """Test invalid MIME type."""
        base64_data = base64.b64encode(b"test").decode()

        with pytest.raises(ValidationError):
            Image(
                mime_type="image/gif",  # Not allowed
                width=100,
                height=50,
                data_base64=base64_data,
            )

    def test_zero_dimensions_not_allowed(self) -> None:
        """Test that zero dimensions are not allowed."""
        base64_data = base64.b64encode(b"test").decode()

        with pytest.raises(ValidationError):
            Image(
                mime_type="image/png",
                width=0,
                height=50,
                data_base64=base64_data,
            )


class TestScreenshotWindowParams:
    """Tests for ScreenshotWindowParams model."""

    def test_valid_params_with_hwnd(self) -> None:
        """Test valid parameters with HWND."""
        params = ScreenshotWindowParams(
            hwnd="0x12345678",
            format="png",
            quality=90,
        )

        assert params.hwnd == "0x12345678"
        assert params.pid is None
        assert params.format == "png"
        assert params.quality == 90

    def test_valid_params_with_pid(self) -> None:
        """Test valid parameters with PID."""
        params = ScreenshotWindowParams(
            pid=1234,
            format="jpeg",
            quality=80,
        )

        assert params.pid == 1234
        assert params.hwnd is None
        assert params.format == "jpeg"
        assert params.quality == 80

    def test_neither_hwnd_nor_pid(self) -> None:
        """Test that either HWND or PID must be provided."""
        with pytest.raises(ValidationError):
            ScreenshotWindowParams()

    def test_defaults(self) -> None:
        """Test default values."""
        params = ScreenshotWindowParams(hwnd="0x12345678")

        assert params.format == "png"
        assert params.quality == 90

    def test_invalid_quality(self) -> None:
        """Test invalid quality values."""
        with pytest.raises(ValidationError):
            ScreenshotWindowParams(hwnd="0x12345678", quality=0)

        with pytest.raises(ValidationError):
            ScreenshotWindowParams(hwnd="0x12345678", quality=101)

    def test_invalid_format(self) -> None:
        """Test invalid format."""
        with pytest.raises(ValidationError):
            ScreenshotWindowParams(hwnd="0x12345678", format="gif")
