"""Pydantic models for MCP Windows Vision."""

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class WindowRect(BaseModel):
    """Window rectangle coordinates in physical pixels."""

    x: int = Field(..., description="Left coordinate")
    y: int = Field(..., description="Top coordinate")
    width: int = Field(..., gt=0, description="Width in pixels")
    height: int = Field(..., gt=0, description="Height in pixels")


class Window(BaseModel):
    """Window metadata."""

    hwnd: str = Field(..., description="Window handle in hex format (0x12345678)")
    pid: int = Field(..., gt=0, description="Process ID")
    title: str = Field(..., description="Window title")
    rect: WindowRect = Field(..., description="Window rectangle")
    is_visible: bool = Field(..., description="Whether window is visible")
    is_minimized: bool = Field(..., description="Whether window is minimized")
    z_order: int = Field(..., ge=0, description="Z-order (0 = topmost)")
    exe_path: str | None = Field(None, description="Executable path")

    @field_validator("hwnd")
    @classmethod
    def validate_hwnd(cls, v: str) -> str:
        """Validate HWND format."""
        if not re.match(r"^0x[0-9A-Fa-f]{8}$", v):
            msg = "HWND must be in format 0x12345678"
            raise ValueError(msg)
        return v


class Image(BaseModel):
    """Encoded image data."""

    mime_type: Literal["image/png", "image/jpeg"] = Field(
        ..., description="MIME type of the image"
    )
    width: int = Field(..., gt=0, description="Image width in pixels")
    height: int = Field(..., gt=0, description="Image height in pixels")
    data_base64: str = Field(..., description="Base64-encoded image data")
    window: Window | None = Field(None, description="Associated window metadata")

    @field_validator("data_base64")
    @classmethod
    def validate_base64(cls, v: str) -> str:
        """Validate base64 format."""
        import base64

        try:
            base64.b64decode(v, validate=True)
        except Exception as e:
            msg = f"Invalid base64 data: {e}"
            raise ValueError(msg)
        return v


class ListWindowsResult(BaseModel):
    """Result of list_open_windows operation."""

    windows: list[Window] = Field(..., description="List of windows")


class ScreenshotWindowParams(BaseModel):
    """Parameters for screenshot_window operation."""

    hwnd: str | None = Field(None, description="Window handle (hex format)")
    pid: int | None = Field(None, gt=0, description="Process ID")
    format: Literal["png", "jpeg"] | None = Field("png", description="Image format")
    quality: int | None = Field(90, ge=1, le=100, description="JPEG quality (1-100)")

    @field_validator("hwnd")
    @classmethod
    def validate_hwnd(cls, v: str | None) -> str | None:
        """Validate HWND format if provided."""
        if v is not None and not re.match(r"^0x[0-9A-Fa-f]{8}$", v):
            msg = "HWND must be in format 0x12345678"
            raise ValueError(msg)
        return v

    def model_post_init(self, __context) -> None:
        """Ensure either hwnd or pid is provided."""
        if self.hwnd is None and self.pid is None:
            msg = "Either hwnd or pid must be provided"
            raise ValueError(msg)


class ScreenshotWindowResult(BaseModel):
    """Result of screenshot_window operation."""

    image: Image = Field(..., description="Captured image")


class ScreenshotDesktopParams(BaseModel):
    """Parameters for screenshot_desktop operation."""

    display: int | None = Field(None, ge=0, description="Display index")


class ScreenshotDesktopResult(BaseModel):
    """Result of screenshot_desktop operation."""

    image: Image = Field(..., description="Captured image")
