from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from api_retry import retry_api_call


def _credentials():
    try:
        from google.oauth2.credentials import Credentials
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: python -m pip install -r requirements.txt") from exc
    required = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing YouTube configuration: " + ", ".join(missing))
    return Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )


def validate_youtube_authorization() -> None:
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: python -m pip install -r requirements.txt") from exc
    credentials = _credentials()
    try:
        credentials.refresh(Request())
    except RefreshError as exc:
        if "invalid_grant" in str(exc):
            raise RuntimeError(
                "YouTube refresh token is invalid or revoked. Reauthorize with "
                "python3 youtube_oauth.py /path/to/client_secret.json, then retry."
            ) from exc
        raise RuntimeError(f"YouTube authorization refresh failed: {exc}") from exc


def upload_video_to_youtube(
    metadata: dict[str, Any],
    video: Path,
    thumbnail: Path | None = None,
    *,
    privacy_status: str | None = None,
) -> str:
    try:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: python -m pip install -r requirements.txt") from exc
    credentials = _credentials()
    youtube = retry_api_call(
        lambda: build("youtube", "v3", credentials=credentials, cache_discovery=False),
        "YouTube API client setup",
    )
    effective_privacy = privacy_status or os.getenv("YOUTUBE_PRIVACY_STATUS") or "public"
    if effective_privacy not in {"public", "private", "unlisted"}:
        raise ValueError("YOUTUBE_PRIVACY_STATUS must be public, private, or unlisted")
    response = retry_api_call(
        lambda: youtube.videos().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": metadata["title"][:100],
                    "description": metadata["description"][:5000],
                    "categoryId": "22",
                    "tags": metadata.get("tags", []),
                },
                "status": {
                    "privacyStatus": effective_privacy,
                    "selfDeclaredMadeForKids": False,
                },
            },
            media_body=MediaFileUpload(str(video), mimetype="video/mp4", resumable=True),
        ).execute(),
        "YouTube Shorts upload",
    )
    video_id = response.get("id")
    if not video_id:
        raise RuntimeError("YouTube upload completed without returning a video ID")
    confirmed_privacy = response.get("status", {}).get("privacyStatus")
    if confirmed_privacy != effective_privacy:
        raise RuntimeError("YouTube did not confirm the requested video privacy setting")
    print(f"YouTube confirmed privacy: {confirmed_privacy}.")
    if thumbnail and thumbnail.is_file():
        from googleapiclient.errors import HttpError

        try:
            retry_api_call(
                lambda: youtube.thumbnails().set(
                    videoId=video_id,
                    media_body=MediaFileUpload(str(thumbnail), mimetype="image/png"),
                ).execute(),
                "YouTube thumbnail upload",
            )
        except HttpError as exc:
            print(
                f"YouTube did not accept the custom thumbnail (HTTP {exc.resp.status}); "
                f"the PNG remains saved at {thumbnail}."
            )
    return f"https://youtu.be/{video_id}"
