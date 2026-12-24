import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import youtube_upload
from notifications import notify_automation_failed, notify_upload_succeeded, send_ntfy_notification
from youtube_upload import upload_video_to_youtube, validate_youtube_authorization


class FakeUrlopenResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b""


class NotificationTests(unittest.TestCase):
    def _capture_action(self, env, action):
        captured = []

        def fake_urlopen(request, timeout=0):
            captured.append((request.full_url, dict(request.headers), request.data.decode("utf-8")))
            return FakeUrlopenResponse()

        with (
            patch.dict(os.environ, env, clear=False),
            patch("notifications.urllib.request.urlopen", side_effect=fake_urlopen),
        ):
            result = action()
        return result, captured

    def test_no_op_when_topic_missing(self):
        with patch.dict(os.environ, {"NTFY_TOPIC": "", "NTFY_SERVER": "https://ntfy.sh"}, clear=False):
            self.assertFalse(send_ntfy_notification("hello"))

    def test_upload_success_notification_contains_link_theme_and_duration(self):
        ok, captured = self._capture_action(
            {
                "NTFY_SERVER": "https://ntfy.sh/",
                "NTFY_TOPIC": "my_ai_bot",
                "NTFY_TOKEN": "tk_secret",
            },
            lambda: notify_upload_succeeded(
                5,
                "Dream Big. Act Small.",
                "Action vs Perfectionism",
                "https://youtu.be/abc123",
                36.2,
                6,
                "private",
            ),
        )
        self.assertTrue(ok)
        self.assertEqual(len(captured), 1)
        url, headers, body = captured[0]
        self.assertEqual(url, "https://ntfy.sh/my_ai_bot")
        self.assertEqual(headers["Title"], "Video Uploaded - #5")
        self.assertEqual(headers["Click"], "https://youtu.be/abc123")
        self.assertEqual(headers["Authorization"], "Bearer tk_secret")
        self.assertIn("white_check_mark", headers["Tags"])
        self.assertIn("Dream Big. Act Small.", body)
        self.assertIn("Action vs Perfectionism", body)
        self.assertIn("36.2s", body)
        self.assertIn("Next video index: 6", body)
        self.assertIn("Privacy: private", body)

    def test_failure_notification_has_high_priority_and_error_context(self):
        ok, captured = self._capture_action(
            {"NTFY_SERVER": "https://ntfy.sh", "NTFY_TOPIC": "my_ai_bot"},
            lambda: notify_automation_failed(
                "Render crashed",
                video_index=8,
                title="Comfort Zone Kills Potential",
                theme="Mindset & Comfort Zone",
            ),
        )
        self.assertTrue(ok)
        _, headers, body = captured[0]
        self.assertEqual(headers["Title"], "Video Not Uploaded - #8")
        self.assertEqual(headers["Priority"], "high")
        self.assertIn("rotating_light", headers["Tags"])
        self.assertIn("Video index: 8", body)
        self.assertIn("Title: Comfort Zone Kills Potential", body)
        self.assertIn("Theme: Mindset & Comfort Zone", body)
        self.assertIn("Error: Render crashed", body)

    def test_network_error_returns_false_instead_of_raising(self):
        with (
            patch.dict(os.environ, {"NTFY_SERVER": "https://ntfy.sh", "NTFY_TOPIC": "my_ai_bot"}, clear=False),
            patch("notifications.urllib.request.urlopen", side_effect=OSError("offline")),
        ):
            self.assertFalse(send_ntfy_notification("hello"))


class YouTubeConfigTests(unittest.TestCase):
    def test_missing_credentials_are_reported_together(self):
        with patch.dict(
            os.environ,
            {"YOUTUBE_CLIENT_ID": "", "YOUTUBE_CLIENT_SECRET": "", "YOUTUBE_REFRESH_TOKEN": ""},
            clear=False,
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN",
            ):
                youtube_upload._credentials()

    def test_credentials_are_built_from_refresh_token_without_printing_secrets(self):
        env = {
            "YOUTUBE_CLIENT_ID": "client-id",
            "YOUTUBE_CLIENT_SECRET": "client-secret",
            "YOUTUBE_REFRESH_TOKEN": "refresh-token",
        }
        with patch.dict(os.environ, env, clear=False):
            credentials = youtube_upload._credentials()
        self.assertEqual(credentials.client_id, "client-id")
        self.assertEqual(credentials.client_secret, "client-secret")
        self.assertEqual(credentials.refresh_token, "refresh-token")
        self.assertEqual(credentials.token_uri, "https://oauth2.googleapis.com/token")
        self.assertEqual(credentials.scopes, ["https://www.googleapis.com/auth/youtube.upload"])

    def test_preflight_reports_reauthorization_for_invalid_grant(self):
        from google.auth.exceptions import RefreshError

        class FakeCredentials:
            def refresh(self, request):
                raise RefreshError("invalid_grant: Token has been expired or revoked.")

        with (
            patch.object(youtube_upload, "_credentials", return_value=FakeCredentials()),
            patch("google.auth.transport.requests.Request", return_value=object()),
        ):
            with self.assertRaisesRegex(RuntimeError, "python3 youtube_oauth.py"):
                validate_youtube_authorization()

    def test_preflight_succeeds_with_valid_credentials(self):
        calls = []

        class FakeCredentials:
            def refresh(self, request):
                calls.append(request)

        with (
            patch.object(youtube_upload, "_credentials", return_value=FakeCredentials()),
            patch("google.auth.transport.requests.Request", side_effect=lambda: "request-sentinel"),
        ):
            validate_youtube_authorization()
        self.assertEqual(calls, ["request-sentinel"])


class FakeRequest:
    def __init__(self, result):
        self.result = result

    def execute(self):
        return self.result


class YouTubeUploadTests(unittest.TestCase):
    def _upload(self, video, insert_result, *, privacy="public", thumbnail=None, extra_env=None):
        captured = {"insert": [], "thumbnails": []}

        class FakeVideos:
            def insert(self, **kwargs):
                captured["insert"].append(kwargs)
                return FakeRequest(insert_result)

        class FakeThumbnails:
            def set(self, **kwargs):
                captured["thumbnails"].append(kwargs)
                return FakeRequest({})

        class FakeYouTube:
            def videos(self):
                return FakeVideos()

            def thumbnails(self):
                return FakeThumbnails()

        env = {} if extra_env is None else extra_env
        with (
            patch.dict(os.environ, env, clear=False),
            patch.object(youtube_upload, "_credentials", return_value=object()),
            patch("googleapiclient.discovery.build", return_value=FakeYouTube()),
            patch.object(youtube_upload, "retry_api_call", side_effect=lambda operation, description: operation()),
        ):
            link = upload_video_to_youtube(
                {
                    "title": "Dream Big. Act Small. | Action vs Perfectionism #shorts",
                    "description": "Music only. No voiceover.",
                    "tags": ["motivation", "shorts"],
                },
                video,
                thumbnail=thumbnail,
                privacy_status=privacy,
            )
        return link, captured

    def test_uploads_metadata_with_requested_privacy_and_thumbnail(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            video = root / "video.mp4"
            thumb = root / "thumbnail.png"
            video.write_bytes(b"mp4")
            thumb.write_bytes(b"png")
            link, captured = self._upload(
                video,
                {"id": "abc123", "status": {"privacyStatus": "unlisted"}},
                privacy="unlisted",
                thumbnail=thumb,
            )
        self.assertEqual(link, "https://youtu.be/abc123")
        self.assertEqual(len(captured["insert"]), 1)
        body = captured["insert"][0]["body"]
        self.assertEqual(body["snippet"]["categoryId"], "22")
        self.assertEqual(body["snippet"]["tags"], ["motivation", "shorts"])
        self.assertEqual(body["status"], {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False})
        self.assertEqual(len(captured["thumbnails"]), 1)
        self.assertEqual(captured["thumbnails"][0]["videoId"], "abc123")

    def test_uses_private_default_and_rejects_unconfirmed_privacy(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "video.mp4"
            video.write_bytes(b"mp4")
            link, captured = self._upload(
                video,
                {"id": "xyz789", "status": {"privacyStatus": "private"}},
                privacy=None,
                extra_env={"YOUTUBE_PRIVACY_STATUS": "private", "YOUTUBE_CLIENT_ID": "id", "YOUTUBE_CLIENT_SECRET": "secret", "YOUTUBE_REFRESH_TOKEN": "refresh"},
            )
            self.assertEqual(link, "https://youtu.be/xyz789")
            self.assertEqual(captured["insert"][0]["body"]["status"]["privacyStatus"], "private")
            self.assertEqual(captured["thumbnails"], [])

            with self.assertRaisesRegex(RuntimeError, "confirm"):
                self._upload(video, {"id": "abc", "status": {"privacyStatus": "private"}}, privacy="public")

            with self.assertRaisesRegex(RuntimeError, "without returning a video ID"):
                self._upload(video, {"status": {"privacyStatus": "public"}}, privacy="public")

            with self.assertRaisesRegex(ValueError, "public, private, or unlisted"):
                self._upload(video, {"id": "abc", "status": {"privacyStatus": "public"}}, privacy="secret")


if __name__ == "__main__":
    unittest.main()
