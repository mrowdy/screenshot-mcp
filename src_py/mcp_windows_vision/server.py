"""MCP Server for Windows Vision service."""

import asyncio
from typing import Any

import mcp.server.stdio
from mcp import types
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions

from .config import get_default_capture_format, should_redact_titles
from .errors import WindowsVisionError
from .helper_client import HelperClient
from .logging_conf import setup_logging
from .models import ScreenshotWindowParams


class WindowsVisionServer:
    """MCP Server for Windows Vision operations."""

    def __init__(self) -> None:
        self.server = Server("mcp-windows-vision")
        self.helper_client: HelperClient | None = None
        self.logger = setup_logging(f"{__package__}.server")
        self._setup_handlers()

    def _setup_handlers(self) -> None:
        """Set up MCP server handlers."""

        @self.server.list_tools()
        async def handle_list_tools() -> list[types.Tool]:
            """List available tools."""
            return [
                types.Tool(
                    name="list_open_windows",
                    description=(
                        "List all visible top-level windows with metadata "
                        "including PID, title, and position"
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False,
                    },
                ),
                types.Tool(
                    name="screenshot_window",
                    description=(
                        "Capture a screenshot of a specific window by HWND or PID"
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "hwnd": {
                                "type": "string",
                                "description": (
                                    "Window handle in hex format (0x12345678)"
                                ),
                                "pattern": "^0x[0-9A-Fa-f]{8}$",
                            },
                            "pid": {
                                "type": "integer",
                                "description": "Process ID",
                                "minimum": 1,
                            },
                            "format": {
                                "type": "string",
                                "enum": ["png", "jpeg"],
                                "description": "Image format",
                                "default": "png",
                            },
                            "quality": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 100,
                                "description": (
                                    "JPEG quality (1-100, only applies to jpeg format)"
                                ),
                                "default": 90,
                            },
                        },
                        "additionalProperties": False,
                        "anyOf": [
                            {"required": ["hwnd"]},
                            {"required": ["pid"]},
                        ],
                    },
                ),
                types.Tool(
                    name="screenshot_desktop",
                    description="Capture a screenshot of the desktop (experimental)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "display": {
                                "type": "integer",
                                "description": "Display index (0 for primary)",
                                "minimum": 0,
                                "default": 0,
                            },
                        },
                        "additionalProperties": False,
                    },
                ),
            ]

        @self.server.call_tool()
        async def handle_call_tool(
            name: str,
            arguments: dict[str, Any] | None,
        ) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
            """Handle tool calls."""
            if not self.helper_client:
                msg = "Helper client not initialized"
                raise RuntimeError(msg)

            arguments = arguments or {}

            try:
                if name == "list_open_windows":
                    return await self._handle_list_windows()
                if name == "screenshot_window":
                    return await self._handle_screenshot_window(arguments)
                if name == "screenshot_desktop":
                    return await self._handle_screenshot_desktop(arguments)
                msg = f"Unknown tool: {name}"
                raise ValueError(msg)

            except WindowsVisionError as e:
                self.logger.exception(f"Windows vision error in {name}: {e}")
                return [
                    types.TextContent(
                        type="text",
                        text=f"Error: {e.message}",
                    )
                ]
            except Exception as e:
                self.logger.exception(f"Unexpected error in {name}: {e}")
                return [
                    types.TextContent(
                        type="text",
                        text=f"Internal error: {e!s}",
                    )
                ]

    async def _handle_list_windows(self) -> list[types.TextContent]:
        """Handle list_open_windows tool call."""
        assert self.helper_client is not None

        result = await self.helper_client.list_open_windows()

        # Optionally redact titles
        if should_redact_titles():
            for window in result.windows:
                window.title = "[REDACTED]"

        windows_data = []
        for window in result.windows:
            windows_data.append(
                {
                    "hwnd": window.hwnd,
                    "pid": window.pid,
                    "title": window.title,
                    "rect": {
                        "x": window.rect.x,
                        "y": window.rect.y,
                        "width": window.rect.width,
                        "height": window.rect.height,
                    },
                    "is_visible": window.is_visible,
                    "is_minimized": window.is_minimized,
                    "z_order": window.z_order,
                    "exe_path": window.exe_path,
                }
            )

        return [
            types.TextContent(
                type="text",
                text=f"Found {len(windows_data)} windows:\n\n"
                + "\n".join(
                    [
                        f"HWND: {w['hwnd']}, PID: {w['pid']}, Title: '{w['title']}', "
                        f"Size: {w['rect']['width']}x{w['rect']['height']}, "
                        f"Position: ({w['rect']['x']}, {w['rect']['y']}), "
                        f"Z-Order: {w['z_order']}, "
                        f"Minimized: {w['is_minimized']}"
                        for w in windows_data
                    ]
                ),
            )
        ]

    async def _handle_screenshot_window(
        self, arguments: dict[str, Any]
    ) -> list[types.TextContent | types.ImageContent]:
        """Handle screenshot_window tool call."""
        assert self.helper_client is not None

        # Set default format if not provided
        if "format" not in arguments:
            arguments["format"] = get_default_capture_format()

        params = ScreenshotWindowParams.model_validate(arguments)
        result = await self.helper_client.screenshot_window(params)

        image = result.image

        return [
            types.ImageContent(
                type="image",
                data=image.data_base64,
                mimeType=image.mime_type,
            ),
            types.TextContent(
                type="text",
                text=(
                    f"Screenshot captured: {image.width}x{image.height} "
                    f"{image.mime_type}"
                )
                + (
                    f" of window '{image.window.title}' (PID: {image.window.pid})"
                    if image.window and not should_redact_titles()
                    else ""
                ),
            ),
        ]

    async def _handle_screenshot_desktop(
        self, arguments: dict[str, Any]
    ) -> list[types.TextContent]:
        """Handle screenshot_desktop tool call."""
        return [
            types.TextContent(
                type="text", text="Desktop screenshot is not implemented yet"
            )
        ]

    async def run(self) -> None:
        """Run the MCP server."""
        self.logger.info("Starting Windows Vision MCP server")

        # Initialize helper client
        self.helper_client = HelperClient()

        try:
            await self.helper_client.start()
            self.logger.info("Helper client started successfully")

            # Run MCP server
            async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    InitializationOptions(
                        server_name="mcp-windows-vision",
                        server_version="0.1.0",
                        capabilities=self.server.get_capabilities(
                            notification_options=NotificationOptions(
                                prompts_changed=False,
                                resources_changed=False,
                                tools_changed=False,
                            ),
                            experimental_capabilities={},
                        ),
                    ),
                )

        finally:
            if self.helper_client:
                await self.helper_client.stop()
                self.logger.info("Helper client stopped")


async def main() -> None:
    """Main entry point for the MCP server."""
    server = WindowsVisionServer()
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
