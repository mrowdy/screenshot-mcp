"""CLI interface for MCP Windows Vision."""

import argparse
import asyncio
import base64
import os
import sys
from pathlib import Path

from .config import get_default_capture_format, should_redact_titles
from .helper_client import HelperClient
from .logging_conf import setup_logging
from .models import ScreenshotWindowParams


async def list_windows() -> None:
    """List all open windows."""
    async with HelperClient() as client:
        result = await client.list_open_windows()

        print(f"Found {len(result.windows)} windows:\n")
        header = (
            f"{'HWND':<12} {'PID':<8} {'Size':<12} {'Position':<12} "
            f"{'Z-Order':<8} {'Min':<5} {'Title'}"
        )
        print(header)
        print("-" * 80)

        for window in result.windows:
            title = window.title if not should_redact_titles() else "[REDACTED]"
            print(
                f"{window.hwnd:<12} "
                f"{window.pid:<8} "
                f"{window.rect.width}x{window.rect.height:<12} "
                f"({window.rect.x},{window.rect.y})<-12 "
                f"{window.z_order:<8} "
                f"{'Yes' if window.is_minimized else 'No':<5} "
                f"{title}"
            )


async def screenshot_window(
    hwnd: str | None = None,
    pid: int | None = None,
    output_path: Path | None = None,
    img_format: str = "png",
    quality: int = 90,
) -> None:
    """Take a screenshot of a window."""
    if not hwnd and not pid:
        msg = "Error: Either --hwnd or --pid must be provided"
        print(msg, file=sys.stderr)
        sys.exit(1)

    params = ScreenshotWindowParams(
        hwnd=hwnd,
        pid=pid,
        format=img_format,
        quality=quality,
    )

    async with HelperClient() as client:
        result = await client.screenshot_window(params)

        image = result.image
        image_data = base64.b64decode(image.data_base64)

        if output_path:
            output_path.write_bytes(image_data)
            print(f"Screenshot saved to: {output_path}")
        else:
            # Generate default filename
            if image.window:
                safe_title = "".join(
                    c for c in image.window.title if c.isalnum() or c in (" ", "-", "_")
                ).strip()
                safe_title = safe_title[:50] if safe_title else "window"
                filename = f"{safe_title}_{image.window.pid}.{img_format}"
            else:
                filename = f"screenshot.{img_format}"

            output_path = Path(filename)
            output_path.write_bytes(image_data)
            print(f"Screenshot saved to: {output_path}")

        print(f"Image: {image.width}x{image.height} {image.mime_type}")
        if image.window and not should_redact_titles():
            print(f"Window: '{image.window.title}' (PID: {image.window.pid})")


async def health_check() -> None:
    """Check if the helper is working."""
    try:
        async with HelperClient() as client:
            is_healthy = await client.health_check()
            if is_healthy:
                print("[OK] Helper is healthy")
                sys.exit(0)
            else:
                print("[ERROR] Helper is not healthy", file=sys.stderr)
                sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Helper health check failed: {e}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="MCP Windows Vision CLI",
        prog="mcp-windows-vision",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # List command
    subparsers.add_parser("list", help="List all open windows")

    # Screenshot command
    shot_parser = subparsers.add_parser("shot", help="Take a screenshot of a window")

    shot_group = shot_parser.add_mutually_exclusive_group(required=True)
    shot_group.add_argument(
        "--hwnd",
        type=str,
        help="Window handle (hex format, e.g., 0x12345678)",
    )
    shot_group.add_argument(
        "--pid",
        type=int,
        help="Process ID",
    )

    shot_parser.add_argument(
        "--out",
        type=Path,
        help="Output file path (default: auto-generated)",
    )
    shot_parser.add_argument(
        "--format",
        choices=["png", "jpeg"],
        default=get_default_capture_format(),
        help="Image format (default: %(default)s)",
    )
    shot_parser.add_argument(
        "--quality",
        type=int,
        default=90,
        help="JPEG quality 1-100 (default: %(default)s)",
    )

    # Health command
    subparsers.add_parser("health", help="Check helper health")

    args = parser.parse_args()

    if args.verbose:
        os.environ["MCP_WV_LOG_LEVEL"] = "DEBUG"

    # Set up logging
    setup_logging(__package__)

    if args.command == "list":
        asyncio.run(list_windows())
    elif args.command == "shot":
        asyncio.run(
            screenshot_window(
                hwnd=args.hwnd,
                pid=args.pid,
                output_path=args.out,
                format=args.format,
                quality=args.quality,
            )
        )
    elif args.command == "health":
        asyncio.run(health_check())
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
