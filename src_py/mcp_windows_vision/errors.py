"""Exception classes for MCP Windows Vision."""

from enum import Enum


class HelperErrorCode(str, Enum):
    """Error codes from the Rust helper."""

    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    NOT_FOUND = "NOT_FOUND"
    ACCESS_DENIED = "ACCESS_DENIED"
    MINIMIZED = "MINIMIZED"
    TIMEOUT = "TIMEOUT"
    UNAVAILABLE = "UNAVAILABLE"
    INTERNAL = "INTERNAL"


class WindowsVisionError(Exception):
    """Base exception for Windows vision operations."""

    def __init__(self, message: str, code: HelperErrorCode | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class HelperProcessError(WindowsVisionError):
    """Error related to the helper process."""


class HelperCommunicationError(WindowsVisionError):
    """Error in communication with the helper process."""


class WindowNotFoundError(WindowsVisionError):
    """Window not found error."""

    def __init__(self, message: str) -> None:
        super().__init__(message, HelperErrorCode.NOT_FOUND)


class WindowAccessDeniedError(WindowsVisionError):
    """Access denied to window."""

    def __init__(self, message: str) -> None:
        super().__init__(message, HelperErrorCode.ACCESS_DENIED)


class WindowMinimizedError(WindowsVisionError):
    """Window is minimized."""

    def __init__(self, message: str) -> None:
        super().__init__(message, HelperErrorCode.MINIMIZED)


class OperationTimeoutError(WindowsVisionError):
    """Operation timed out."""

    def __init__(self, message: str) -> None:
        super().__init__(message, HelperErrorCode.TIMEOUT)


class ServiceUnavailableError(WindowsVisionError):
    """Service unavailable."""

    def __init__(self, message: str) -> None:
        super().__init__(message, HelperErrorCode.UNAVAILABLE)


class InternalError(WindowsVisionError):
    """Internal error."""

    def __init__(self, message: str) -> None:
        super().__init__(message, HelperErrorCode.INTERNAL)


def map_helper_error(error_data: dict) -> WindowsVisionError:
    """Map helper error to appropriate exception."""
    code = error_data.get("code", "INTERNAL")
    message = error_data.get("message", "Unknown error")

    if code == HelperErrorCode.INVALID_ARGUMENT:
        return WindowsVisionError(message, HelperErrorCode.INVALID_ARGUMENT)
    if code == HelperErrorCode.NOT_FOUND:
        return WindowNotFoundError(message)
    if code == HelperErrorCode.ACCESS_DENIED:
        return WindowAccessDeniedError(message)
    if code == HelperErrorCode.MINIMIZED:
        return WindowMinimizedError(message)
    if code == HelperErrorCode.TIMEOUT:
        return OperationTimeoutError(message)
    if code == HelperErrorCode.UNAVAILABLE:
        return ServiceUnavailableError(message)
    return InternalError(message)
