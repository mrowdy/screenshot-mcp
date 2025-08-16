"""Windows Screenshot MCP package."""

from .helper_client import HelperClient
from .models import ScreenshotDesktopParams, ScreenshotWindowParams

__version__ = "0.1.0"
__author__ = "mrowdy"
__description__ = (
    "Windows screenshot service for MCP with window enumeration and "
    "screenshot capabilities"
)

__all__ = ["HelperClient", "ScreenshotDesktopParams", "ScreenshotWindowParams"]
