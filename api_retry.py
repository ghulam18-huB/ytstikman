from __future__ import annotations

import logging
import socket
import time
from typing import Any, Callable, TypeVar
from urllib.error import URLError


T = TypeVar("T")
RETRY_INTERVAL_SECONDS = 5 * 60
LOGGER = logging.getLogger(__name__)

_STATUS_NAME_CODES = {
    "CANCELLED": 499,
    "UNKNOWN": 500,
    "INVALID_ARGUMENT": 400,
    "DEADLINE_EXCEEDED": 504,
    "NOT_FOUND": 404,
    "ALREADY_EXISTS": 409,
    "PERMISSION_DENIED": 403,
    "RESOURCE_EXHAUSTED": 429,
    "FAILED_PRECONDITION": 400,
    "ABORTED": 409,
    "OUT_OF_RANGE": 400,
    "UNIMPLEMENTED": 501,
    "INTERNAL": 500,
    "UNAVAILABLE": 503,
    "DATA_LOSS": 500,
    "UNAUTHENTICATED": 401,
}


def _coerce_status(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned.isdigit():
            return int(cleaned)
        return _STATUS_NAME_CODES.get(cleaned.upper())
    return None


def _status_code(error: Exception) -> int | None:
    candidates = [
        getattr(error, "status_code", None),
        getattr(error, "code", None),
        getattr(error, "status", None),
    ]
    response = getattr(error, "resp", None) or getattr(error, "response", None)
    if response is not None:
        candidates.extend([
            getattr(response, "status", None),
            getattr(response, "status_code", None),
        ])
    for candidate in candidates:
        status = _coerce_status(candidate)
        if status is not None:
            return status
    return None


def _is_retryable(error: Exception) -> bool:
    current: BaseException | None = error
    visited: set[int] = set()
    while current is not None and id(current) not in visited:
        visited.add(id(current))
        status = _status_code(current) if isinstance(current, Exception) else None
        if status is not None:
            return status in {408, 425, 429} or status >= 500
        if isinstance(current, (ConnectionError, TimeoutError, socket.timeout, URLError)):
            return True
        module = type(current).__module__.split(".", 1)[0]
        class_name = type(current).__name__
        if module in {"httpx", "requests", "urllib3"}:
            return class_name not in {"InvalidURL", "MissingSchema", "InvalidSchema"}
        if type(current).__module__.startswith("google.auth") and class_name == "TransportError":
            return True
        cause = getattr(current, "cause", None)
        current = current.__cause__ or current.__context__ or (cause if isinstance(cause, BaseException) else None)
    return False


def retry_api_call(
    operation: Callable[[], T],
    description: str,
    *,
    sleep: Callable[[float], Any] = time.sleep,
    max_attempts: int | None = None,
) -> T:
    """Retry transient provider/network errors every five minutes until success.

    Permanent client errors fail immediately. A finite max_attempts is available
    for tests and explicitly bounded local callers; production defaults to retrying
    indefinitely so temporary outages do not terminate generation.
    """
    attempt = 0
    while True:
        attempt += 1
        try:
            return operation()
        except Exception as error:
            if not _is_retryable(error) or (max_attempts is not None and attempt >= max_attempts):
                raise
            LOGGER.warning(
                "%s failed on attempt %d (%s); retrying in %d seconds",
                description,
                attempt,
                type(error).__name__,
                RETRY_INTERVAL_SECONDS,
            )
            sleep(RETRY_INTERVAL_SECONDS)