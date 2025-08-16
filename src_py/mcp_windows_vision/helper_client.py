"""Client for communicating with the Rust helper via JSONL over stdio."""

import asyncio
import json
import subprocess
import uuid
from pathlib import Path
from typing import Any

from .config import get_helper_path, get_helper_timeout
from .errors import HelperCommunicationError, HelperProcessError, map_helper_error
from .logging_conf import setup_logging
from .models import (
    ListWindowsResult,
    ScreenshotDesktopParams,
    ScreenshotDesktopResult,
    ScreenshotWindowParams,
    ScreenshotWindowResult,
)


class HelperClient:
    """Client for communicating with the Rust helper process."""

    def __init__(
        self, helper_path: Path | None = None, timeout: float | None = None
    ) -> None:
        self.helper_path = helper_path or get_helper_path()
        self.timeout = timeout or get_helper_timeout()
        self.process: subprocess.Popen | None = None
        self.logger = setup_logging(f"{__package__}.helper_client")
        self._ready = False

    async def __aenter__(self) -> "HelperClient":
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(
        self, exc_type: type | None, exc_val: Exception | None, exc_tb: Any | None
    ) -> None:
        """Async context manager exit."""
        await self.stop()

    async def start(self) -> None:
        """Start the helper process."""
        if self.process is not None:
            return

        if not self.helper_path.exists():
            msg = f"Helper binary not found: {self.helper_path}"
            raise HelperProcessError(msg)

        self.logger.info(f"Starting helper process: {self.helper_path}")

        try:
            self.process = subprocess.Popen(
                [str(self.helper_path), "--stdio"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=0,
            )
        except Exception as e:
            msg = f"Failed to start helper process: {e}"
            raise HelperProcessError(msg)

        # Wait for ready message
        try:
            ready_line = await asyncio.wait_for(self._read_line(), timeout=self.timeout)
            ready_msg = json.loads(ready_line)

            if ready_msg.get("type") != "ready":
                msg = f"Unexpected ready message: {ready_msg}"
                raise HelperProcessError(msg)

            self.logger.info(
                f"Helper ready, version: {ready_msg.get('version', 'unknown')}"
            )
            self._ready = True

        except TimeoutError:
            await self.stop()
            msg = "Helper process did not send ready message in time"
            raise HelperProcessError(msg)
        except Exception as e:
            await self.stop()
            msg = f"Failed to parse ready message: {e}"
            raise HelperProcessError(msg)

    async def stop(self) -> None:
        """Stop the helper process."""
        if self.process is None:
            return

        self.logger.info("Stopping helper process")

        try:
            if self.process.stdin:
                self.process.stdin.close()

            # Give process time to shutdown gracefully
            try:
                await asyncio.wait_for(
                    asyncio.create_task(self._wait_for_process()), timeout=5.0
                )
            except TimeoutError:
                self.logger.warning(
                    "Helper process did not stop gracefully, terminating"
                )
                self.process.terminate()

                try:
                    await asyncio.wait_for(
                        asyncio.create_task(self._wait_for_process()), timeout=2.0
                    )
                except TimeoutError:
                    self.logger.exception("Helper process did not terminate, killing")
                    self.process.kill()

        except Exception as e:
            self.logger.exception(f"Error stopping helper process: {e}")

        finally:
            self.process = None
            self._ready = False

    async def _wait_for_process(self) -> None:
        """Wait for process to exit."""
        if self.process:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.process.wait)

    async def _read_line(self) -> str:
        """Read a line from the helper process."""
        if not self.process or not self.process.stdout:
            msg = "Helper process not running"
            raise HelperCommunicationError(msg)

        loop = asyncio.get_event_loop()
        line = await loop.run_in_executor(None, self.process.stdout.readline)

        if not line:
            msg = "Helper process closed stdout"
            raise HelperCommunicationError(msg)

        return line.strip()

    async def _write_line(self, data: str) -> None:
        """Write a line to the helper process."""
        if not self.process or not self.process.stdin:
            msg = "Helper process not running"
            raise HelperCommunicationError(msg)

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self.process.stdin.write(data + "\n")
            and self.process.stdin.flush(),
        )

    async def _send_request(
        self, method: str, params: dict[str, Any]
    ) -> dict[str, Any]:
        """Send a request to the helper and wait for response."""
        if not self._ready:
            msg = "Helper process not ready"
            raise HelperCommunicationError(msg)

        request_id = str(uuid.uuid4())
        request = {
            "id": request_id,
            "method": method,
            "params": params,
        }

        request_json = json.dumps(request)
        self.logger.debug(f"Sending request: {request_json}")

        try:
            await self._write_line(request_json)

            response_line = await asyncio.wait_for(
                self._read_line(), timeout=self.timeout
            )

            response = json.loads(response_line)
            self.logger.debug(f"Received response: {response}")

            if response.get("id") != request_id:
                msg = f"Response ID mismatch: {response}"
                raise HelperCommunicationError(msg)

            if "error" in response:
                error = map_helper_error(response["error"])
                raise error

            if "result" not in response:
                msg = f"Invalid response format: {response}"
                raise HelperCommunicationError(msg)

            return response["result"]

        except TimeoutError:
            msg = f"Request timed out after {self.timeout}s"
            raise HelperCommunicationError(msg)
        except json.JSONDecodeError as e:
            msg = f"Invalid JSON response: {e}"
            raise HelperCommunicationError(msg)

    async def list_open_windows(self) -> ListWindowsResult:
        """List all open windows."""
        result = await self._send_request("list_open_windows", {})
        return ListWindowsResult.model_validate(result)

    async def screenshot_window(
        self, params: ScreenshotWindowParams
    ) -> ScreenshotWindowResult:
        """Take a screenshot of a window."""
        result = await self._send_request(
            "screenshot_window", params.model_dump(exclude_none=True)
        )
        return ScreenshotWindowResult.model_validate(result)

    async def screenshot_desktop(
        self, params: ScreenshotDesktopParams
    ) -> ScreenshotDesktopResult:
        """Take a screenshot of the desktop."""
        result = await self._send_request(
            "screenshot_desktop", params.model_dump(exclude_none=True)
        )
        return ScreenshotDesktopResult.model_validate(result)

    async def health_check(self) -> bool:
        """Check if the helper process is healthy."""
        if not self.process:
            return False

        # Check if process is still running
        if self.process.poll() is not None:
            return False

        # Try a simple request
        try:
            await self.list_open_windows()
            return True
        except Exception:
            return False
