from __future__ import annotations

import logging
import os
import urllib.request
from typing import Iterable


LOGGER = logging.getLogger(__name__)
DEFAULT_NTFY_SERVER = "https://ntfy.sh"


def _ntfy_endpoint(topic_env: str = "NTFY_TOPIC") -> tuple[str, str, str] | None:
    topic = os.getenv(topic_env, "").strip().strip("/")
    if not topic:
        return None
    server = (os.getenv("NTFY_SERVER", "").strip() or DEFAULT_NTFY_SERVER).rstrip("/")
    token = os.getenv("NTFY_TOKEN", "").strip()
    return server, topic, token


def send_ntfy_notification(
    message: str,
    *,
    title: str = "ytstikman Automation",
    priority: str = "default",
    tags: Iterable[str] = (),
    click_url: str | None = None,
    timeout: float = 10.0,
) -> bool:
    """Send a push notification to ntfy when NTFY_TOPIC is configured."""
    endpoint = _ntfy_endpoint()
    if endpoint is None:
        return False
    server, topic, token = endpoint
    url = f"{server}/{topic}"
    safe_title = title.encode("ascii", errors="ignore").decode("ascii").strip() or "ytstikman Automation"
    headers = {
        "Title": safe_title[:200],
        "Priority": priority,
        "Content-Type": "text/plain; charset=utf-8",
    }
    clean_tags = [tag.strip() for tag in tags if tag and tag.strip()]
    if clean_tags:
        headers["Tags"] = ",".join(clean_tags)
    if click_url:
        headers["Click"] = click_url
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        url,
        data=message.encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            response.read()
            return 200 <= status < 300
    except Exception as exc:
        LOGGER.warning("Failed to send ntfy notification: %s: %s", type(exc).__name__, exc)
        return False


def notify_upload_succeeded(
    video_index: int,
    title: str,
    theme: str,
    youtube_url: str,
    duration_seconds: float,
    next_video: int,
    privacy_status: str,
) -> bool:
    return send_ntfy_notification(
        (
            f"Video {video_index} uploaded!\n"
            f"Title: {title}\n"
            f"Theme: {theme}\n"
            f"Duration: {duration_seconds:.1f}s | Privacy: {privacy_status}\n"
            f"Next video index: {next_video}\n"
            f"Link: {youtube_url}"
        ),
        title=f"Video Uploaded - #{video_index}",
        tags=("white_check_mark", "tv"),
        click_url=youtube_url,
    )


def notify_automation_failed(
    error_message: str,
    *,
    video_index: int | None = None,
    title: str | None = None,
    theme: str | None = None,
) -> bool:
    lines: list[str] = []
    if video_index is not None:
        lines.append(f"Video index: {video_index}")
    if title:
        lines.append(f"Title: {title}")
    if theme:
        lines.append(f"Theme: {theme}")
    lines.append(f"Error: {error_message[:500]}")
    return send_ntfy_notification(
        "\n".join(lines),
        title=f"Video Not Uploaded{f' - #{video_index}' if video_index is not None else ''}",
        priority="high",
        tags=("rotating_light",),
    )
