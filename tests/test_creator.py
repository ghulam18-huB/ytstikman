import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import creator
from concepts import CONCEPTS, concept_for_index, theme_name


def fake_render_result(video_index: int = 1):
    return {
        "duration_seconds": 36.0,
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "video_codec": "h264",
        "audio_codec": "aac",
        "audio_channels": 2,
        "mean_volume_db": -12.5,
        "music_track": "track.mp3",
        "audio_mode": "music_and_sfx",
        "sfx": True,
    }


def make_fake_render():
    def fake_render(
        props,
        video,
        audio_dir,
        *,
        video_index=1,
        music_track=None,
        thumbnail_destination=None,
    ):
        video = Path(video)
        thumbnail = Path(thumbnail_destination) if thumbnail_destination else video.with_name("thumbnail.png")
        audio_dir = Path(audio_dir)
        video.parent.mkdir(parents=True, exist_ok=True)
        audio_dir.mkdir(parents=True, exist_ok=True)
        (video.parent / "props.json").write_text(json.dumps(props, indent=2), encoding="utf-8")
        video.write_bytes(b"fake-mp4")
        thumbnail.write_bytes(b"fake-png")
        (audio_dir / "soundtrack.wav").write_bytes(b"fake-wav")
        return fake_render_result(video_index)

    return fake_render


class GenerateOneTests(unittest.TestCase):
    def test_dry_run_generates_library_preview_and_manifest_without_upload(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state_file = root / "series-state.json"
            with (
                patch.object(creator, "render_video", side_effect=make_fake_render()),
                patch.object(creator, "upload_video_to_youtube", side_effect=AssertionError("must not upload")),
            ):
                result = creator._generate_one(
                    video_index=1,
                    target_date=date(2026, 12, 24),
                    output_root=root / "out",
                    state_file=state_file,
                    dry_run=True,
                    content_source="auto",
                    theme="all",
                    music_track=None,
                )

            output_dir = root / "out" / "video-001-2026-12-24"
            self.assertTrue((output_dir / "video.mp4").is_file())
            self.assertTrue((output_dir / "thumbnail.png").is_file())
            self.assertTrue((output_dir / "storyboard.json").is_file())
            self.assertTrue((output_dir / "props.json").is_file())
            self.assertTrue((output_dir / "audio" / "soundtrack.wav").is_file())
            manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["video_index"], 1)
            self.assertEqual(manifest["concept_id"], CONCEPTS[0]["id"])
            self.assertEqual(manifest["video_type"], "single_continuous")
            self.assertEqual(manifest["metaphor"], CONCEPTS[0]["scenes"][0]["kind"])
            self.assertEqual(manifest["storyboard_source"], "library")
            self.assertEqual(manifest["audio_mode"], "music_and_sfx")
            self.assertFalse(manifest["voiceover"])
            self.assertTrue(manifest["sfx"])
            self.assertGreater(manifest["sfx_cues"], 0)
            self.assertEqual(manifest["width"], 1080)
            self.assertEqual(manifest["height"], 1920)
            self.assertEqual(manifest["fps"], 30)
            self.assertEqual(manifest["youtube"]["title"], manifest["youtube"]["title"][:100])
            self.assertFalse(result["uploaded"])
            self.assertNotIn("link", result)
            self.assertFalse(state_file.exists())

    def test_theme_filter_selects_concept_from_that_theme(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with patch.object(creator, "render_video", side_effect=make_fake_render()):
                result = creator._generate_one(
                    video_index=2,
                    target_date=date(2026, 12, 24),
                    output_root=root / "out",
                    state_file=root / "state.json",
                    dry_run=True,
                    content_source="library",
                    theme="discipline",
                    music_track="custom.mp3",
                )
            manifest = json.loads((root / "out" / "video-002-2026-12-24" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["theme"], "Discipline vs Motivation")
            self.assertEqual(result["theme"], "Discipline vs Motivation")
            self.assertEqual(result["title"], concept_for_index(2, "discipline")["title"])
            self.assertTrue(manifest["concept_id"].startswith("discipline-"))


class CreatorMainTests(unittest.TestCase):
    def run_main(self, argv, **patches):
        defaults = {
            "_load_dotenv": patch.object(creator, "_load_dotenv"),
            "gemini_env": patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False),
            "render_video": patch.object(creator, "render_video", side_effect=make_fake_render()),
            "validate_youtube_authorization": patch.object(creator, "validate_youtube_authorization"),
            "upload_video_to_youtube": patch.object(creator, "upload_video_to_youtube", return_value="https://youtu.be/abc123"),
            "notify_upload_succeeded": patch.object(creator, "notify_upload_succeeded", return_value=True),
            "notify_automation_failed": patch.object(creator, "notify_automation_failed", return_value=True),
        }
        defaults.update(patches)
        stack = contextlib.ExitStack()
        entered = {}
        try:
            for name, patcher in defaults.items():
                entered[name] = stack.enter_context(patcher)
            with patch.object(sys, "argv", ["creator.py", *argv]):
                stdout = io.StringIO()
                stderr = io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    code = creator.main()
                return code, stdout.getvalue(), stderr.getvalue(), entered
        finally:
            stack.close()

    def test_main_dry_run_count_two_renders_previews_without_state_advance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state = root / "state.json"
            out = root / "out"
            code, stdout, _, mocks = self.run_main(
                [
                    "--dry-run",
                    "--count", "2",
                    "--date", "2026-12-24",
                    "--state-file", str(state),
                    "--output-root", str(out),
                    "--theme", "compounding",
                ]
            )
            self.assertEqual(code, 0)
            mocks["validate_youtube_authorization"].assert_not_called()
            mocks["upload_video_to_youtube"].assert_not_called()
            mocks["notify_upload_succeeded"].assert_not_called()
            self.assertEqual(mocks["render_video"].call_count, 2)
            payload = json.loads(stdout[stdout.index("{"):])
            self.assertEqual(payload["generated"], 2)
            self.assertTrue(all(item["uploaded"] is False for item in payload["results"]))
            for index in (1, 2):
                manifest = json.loads((out / f"video-{index:03d}-2026-12-24" / "manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["theme"], "Compounding & Invisible Work")
                self.assertTrue(manifest["concept_id"].startswith("compounding-"))
            self.assertFalse(state.exists())

    def test_main_publish_uploads_advances_state_and_notifies(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state = root / "state.json"
            out = root / "out"
            env = {"YOUTUBE_PRIVACY_STATUS": "public"}
            with patch.dict(os.environ, env, clear=False):
                code, stdout, _, mocks = self.run_main(
                    [
                        "--count", "2",
                        "--date", "2026-12-24",
                        "--state-file", str(state),
                        "--output-root", str(out),
                    ]
                )
            self.assertEqual(code, 0)
            mocks["validate_youtube_authorization"].assert_called_once()
            self.assertEqual(mocks["upload_video_to_youtube"].call_count, 2)
            self.assertEqual(mocks["notify_upload_succeeded"].call_count, 2)
            self.assertEqual(json.loads(state.read_text(encoding="utf-8")), {"next_video": 3})
            first_notification = mocks["notify_upload_succeeded"].call_args_list[0].args
            self.assertEqual(first_notification[0], 1)
            self.assertEqual(first_notification[1], CONCEPTS[0]["title"])
            self.assertEqual(first_notification[3], "https://youtu.be/abc123")
            self.assertEqual(first_notification[5], 2)
            self.assertEqual(first_notification[6], "public")
            payload = json.loads(stdout[stdout.index("{"):])
            self.assertTrue(all(item["uploaded"] for item in payload["results"]))
            self.assertTrue((out / "video-001-2026-12-24" / "manifest.json").is_file())
            self.assertTrue((out / "video-002-2026-12-24" / "manifest.json").is_file())

    def test_main_failure_sends_notification_marker_and_keeps_state(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state = root / "state.json"
            out = root / "out"
            code = None
            with (
                patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False),
                patch.object(creator, "_load_dotenv"),
                patch.object(creator, "validate_youtube_authorization"),
                patch.object(creator, "render_video", side_effect=RuntimeError("render exploded")),
                patch.object(creator, "notify_automation_failed", return_value=True) as notify_failed,
            ):
                with (
                    patch.object(sys, "argv", [
                        "creator.py", "--date", "2026-12-24", "--state-file", str(state), "--output-root", str(out),
                    ]),
                    contextlib.redirect_stderr(io.StringIO()),
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    with self.assertRaises(SystemExit) as raised:
                        creator.main()
                    code = raised.exception.code
            self.assertEqual(code, 1)
            self.assertEqual(notify_failed.call_count, 1)
            kwargs = notify_failed.call_args.kwargs
            self.assertEqual(kwargs["video_index"], 1)
            self.assertEqual(kwargs["title"], CONCEPTS[0]["title"])
            self.assertEqual(kwargs["theme"], theme_name(CONCEPTS[0]["theme_id"]))
            self.assertIn("render exploded", notify_failed.call_args.args[0])
            self.assertTrue((out / ".ntfy_failure_sent").is_file())
            self.assertFalse(state.exists())

    def test_main_upload_failure_does_not_advance_state(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state = root / "state.json"
            out = root / "out"
            with (
                patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False),
                patch.object(creator, "_load_dotenv"),
                patch.object(creator, "validate_youtube_authorization"),
                patch.object(creator, "render_video", side_effect=make_fake_render()),
                patch.object(creator, "upload_video_to_youtube", side_effect=RuntimeError("YouTube upload failed")),
                patch.object(creator, "notify_automation_failed", return_value=True) as notify_failed,
                patch.object(creator, "notify_upload_succeeded") as notify_ok,
            ):
                with (
                    patch.object(sys, "argv", [
                        "creator.py", "--date", "2026-12-24", "--state-file", str(state), "--output-root", str(out),
                    ]),
                    contextlib.redirect_stderr(io.StringIO()),
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    with self.assertRaises(SystemExit) as raised:
                        creator.main()
            self.assertEqual(raised.exception.code, 1)
            notify_ok.assert_not_called()
            self.assertEqual(notify_failed.call_count, 1)
            self.assertFalse(state.exists())

    def test_main_rejects_bad_count_and_theme(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for argv, message in (
                (["--count", "0"], "--count must be between 1 and 10"),
                (["--count", "11"], "--count must be between 1 and 10"),
                (["--theme", "unknown"], "invalid choice"),
            ):
                stderr = io.StringIO()
                with (
                    patch.object(sys, "argv", ["creator.py", *argv]),
                    patch.object(creator, "_load_dotenv"),
                    contextlib.redirect_stderr(stderr),
                ):
                    with self.assertRaises(SystemExit) as raised:
                        creator.main()
                self.assertEqual(raised.exception.code, 2)
                self.assertIn(message, stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
