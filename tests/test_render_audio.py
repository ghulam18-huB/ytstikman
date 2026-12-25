import array
import json
import math
import os
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import render as render_module
from audio_synth import build_soundtrack
from render import (
    MUSIC_DIR,
    default_music_directory,
    inspect_video,
    render_remotion_scene,
    render_video,
    resolve_music_track,
)


def write_tone_wav(path: Path, duration: float = 1.0, sample_rate: int = 44100) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = array.array("h")
    for index in range(int(round(duration * sample_rate))):
        value = int(round(6000 * math.sin(2 * math.pi * 330 * index / sample_rate)))
        frames.extend((value, value))
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(2)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes(frames.tobytes())
    return path


class MusicSelectionTests(unittest.TestCase):
    def test_bundled_music_directory_contains_rotating_mp3_tracks(self):
        self.assertEqual(default_music_directory(), MUSIC_DIR)
        tracks = sorted(MUSIC_DIR.glob("*.mp3"))
        self.assertGreaterEqual(len(tracks), 10)
        self.assertEqual(resolve_music_track(MUSIC_DIR, 1), tracks[0])
        self.assertEqual(resolve_music_track(MUSIC_DIR, len(tracks) + 2), tracks[1])
        self.assertEqual(resolve_music_track(MUSIC_DIR, 1, tracks[2].name), tracks[2])

    def test_rejects_traversal_and_missing_configured_track(self):
        with self.assertRaisesRegex(ValueError, "plain file name"):
            resolve_music_track(MUSIC_DIR, 1, "../music.mp3")
        with self.assertRaisesRegex(ValueError, "plain file name"):
            resolve_music_track(MUSIC_DIR, 1, "folder/file.mp3")
        with self.assertRaisesRegex(RuntimeError, "was not found"):
            resolve_music_track(MUSIC_DIR, 1, "does-not-exist.mp3")
        with tempfile.TemporaryDirectory() as temp_dir:
            bad = Path(temp_dir) / "track.txt"
            bad.write_text("not audio", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "audio file"):
                resolve_music_track(Path(temp_dir), 1, "track.txt")


class SoundtrackTests(unittest.TestCase):
    def test_build_soundtrack_with_no_voice_or_beats_is_stereo_music_only(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            music = write_tone_wav(root / "music.wav", duration=1.2)
            destination = root / "soundtrack.wav"
            build_soundtrack(
                destination,
                duration=2.0,
                beats=[],
                music_path=music,
                fps=30,
                sfx_gain=0.0,
                voice_segments=[],
                duck_music=False,
            )
            with wave.open(str(destination), "rb") as audio:
                self.assertEqual(audio.getnchannels(), 2)
                self.assertEqual(audio.getframerate(), 44100)
                self.assertEqual(audio.getsampwidth(), 2)
                self.assertEqual(audio.getnframes(), 88200)
                samples = array.array("h")
                samples.frombytes(audio.readframes(audio.getnframes()))
            peak = max(abs(value) for value in samples)
            self.assertGreater(peak, 1000)

    def test_build_soundtrack_falls_back_to_synth_music_when_file_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "fallback.wav"
            build_soundtrack(
                destination,
                duration=0.5,
                beats=[],
                music_path=Path(temp_dir) / "missing.mp3",
                sfx_gain=0.0,
                voice_segments=[],
                duck_music=False,
            )
            self.assertTrue(destination.is_file())
            self.assertGreater(destination.stat().st_size, 44)

    def test_build_soundtrack_mixes_action_sfx_cues_including_launch(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            music = write_tone_wav(root / "music.wav", duration=2.0)
            destination = root / "soundtrack_sfx.wav"
            build_soundtrack(
                destination,
                duration=2.5,
                beats=[
                    {"startFrame": 0, "sfx": "tick", "gain": 0.9},
                    {"startFrame": 15, "sfx": "riser", "gain": 0.8},
                    {"startFrame": 30, "sfx": "launch", "gain": 1.1},
                    {"startFrame": 55, "sfx": "impact", "gain": 1.0},
                ],
                music_path=music,
                fps=30,
                sfx_gain=0.72,
                voice_segments=[],
                duck_music=False,
            )
            with wave.open(str(destination), "rb") as audio:
                self.assertEqual(audio.getnchannels(), 2)
                self.assertEqual(audio.getframerate(), 44100)
                self.assertEqual(audio.getnframes(), 110250)


class InspectVideoTests(unittest.TestCase):
    def _probe_payload(self, **overrides):
        video = {
            "codec_type": "video",
            "codec_name": "h264",
            "width": 1080,
            "height": 1920,
            "r_frame_rate": "30/1",
        }
        audio = {"codec_type": "audio", "codec_name": "aac", "channels": 2}
        payload = {"format": {"duration": "36.0"}, "streams": [video, audio]}
        for key, value in overrides.items():
            if key == "duration":
                payload["format"]["duration"] = value
            elif key in {"codec_name", "width", "height", "r_frame_rate"}:
                video[key] = value
            elif key == "drop_audio":
                payload["streams"] = [video]
            elif key == "audio_codec_name":
                audio["codec_name"] = value
            else:
                audio[key] = value
        return payload

    def _run_inspect(self, payload, mean_volume="-12.5"):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(command)
            if "ffprobe" in command[0]:
                return subprocess.CompletedProcess(command, 0, stdout=json.dumps(payload), stderr="")
            return subprocess.CompletedProcess(
                command,
                0,
                stdout="",
                stderr=f"[Parsed_volumedetect_0 @ 0x0] mean_volume: {mean_volume} dB\nmax_volume: -1.0 dB\n",
            )

        with (
            patch("render.shutil.which", return_value="/usr/bin/ffprobe"),
            patch("render._ffmpeg_binary", return_value="/usr/bin/ffmpeg"),
            patch("render.subprocess.run", side_effect=fake_run),
        ):
            info = inspect_video(Path("video.mp4"))
        return info, calls

    def test_accepts_valid_1080x1920_30fps_h264_aac_video(self):
        info, calls = self._run_inspect(self._probe_payload())
        self.assertEqual(info["width"], 1080)
        self.assertEqual(info["height"], 1920)
        self.assertEqual(info["fps"], 30)
        self.assertEqual(info["video_codec"], "h264")
        self.assertEqual(info["audio_codec"], "aac")
        self.assertEqual(info["audio_channels"], 2)
        self.assertAlmostEqual(info["duration_seconds"], 36.0)
        self.assertAlmostEqual(info["mean_volume_db"], -12.5)
        self.assertEqual(len(calls), 2)

    def test_rejects_wrong_format_or_silent_audio(self):
        cases = [
            ({"codec_name": "vp9"}, "H.264"),
            ({"width": 720, "height": 1280}, "1080x1920"),
            ({"r_frame_rate": "25/1"}, "30 fps"),
            ({"audio_codec_name": "opus"}, "AAC"),
            ({"channels": 1}, "stereo"),
            ({"drop_audio": True}, "both video and audio"),
            ({"duration": "12.0"}, "25-50 seconds"),
            ({"duration": "60.0"}, "25-50 seconds"),
        ]
        for overrides, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(RuntimeError, message):
                    self._run_inspect(self._probe_payload(**overrides))
        with self.assertRaisesRegex(RuntimeError, "appears silent"):
            self._run_inspect(self._probe_payload(), mean_volume="-70.0")


class RenderOrchestrationTests(unittest.TestCase):
    def test_render_video_renders_remotion_then_muxes_music_and_sfx(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            destination = root / "out" / "video.mp4"
            audio_dir = root / "audio"
            music = write_tone_wav(root / "music.wav", duration=0.4)
            beats = [
                {"startFrame": 30, "sfx": "launch", "gain": 1.0},
                {"startFrame": 120, "sfx": "impact", "gain": 0.9},
            ]
            props = {
                "width": 1080,
                "height": 1920,
                "fps": 30,
                "durationInFrames": 900,
                "episode": 1,
                "title": "Test",
                "theme": "Action vs Perfectionism",
                "scenes": [
                    {"kind": "rocket_launchpad", "startFrame": 0, "endFrame": 900, "frames": 900, "duration": 30}
                ],
                "beats": beats,
            }
            captured = {}
            audio_calls = {}
            mux_commands = []

            def fake_audio(dest, **kwargs):
                audio_calls.update(kwargs)
                Path(dest).write_bytes(b"RIFF-fake-wav")
                return Path(dest)

            def fake_render(props_path, video_destination, frame_range=None):
                captured["props"] = json.loads(Path(props_path).read_text(encoding="utf-8"))
                captured["frame_range"] = frame_range
                Path(video_destination).write_bytes(b"fake-mp4")

            def fake_run(command, **kwargs):
                mux_commands.append(command)
                Path(command[-1]).write_bytes(b"fake-output")
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            expected_info = {
                "duration_seconds": 30.0,
                "width": 1080,
                "height": 1920,
                "fps": 30,
                "video_codec": "h264",
                "audio_codec": "aac",
                "audio_channels": 2,
                "mean_volume_db": -12.0,
            }
            with (
                patch("render._ffmpeg_binary", return_value="/usr/bin/ffmpeg"),
                patch("render.resolve_music_track", return_value=music) as resolve_music,
                patch("render.build_soundtrack", side_effect=fake_audio),
                patch("render.render_remotion_scene", side_effect=fake_render),
                patch("render.subprocess.run", side_effect=fake_run),
                patch("render.inspect_video", return_value=dict(expected_info)) as inspect,
            ):
                info = render_video(
                    props,
                    destination,
                    audio_dir,
                    video_index=4,
                    thumbnail_destination=root / "out" / "thumb.png",
                )

            resolve_music.assert_called_once_with(render_module.MUSIC_DIR, 4, None)
            self.assertEqual(audio_calls["duration"], 30.0)
            self.assertEqual(audio_calls["beats"], beats)
            self.assertEqual(audio_calls["voice_segments"], [])
            self.assertGreater(audio_calls["sfx_gain"], 0.0)
            self.assertFalse(audio_calls["duck_music"])
            self.assertEqual(audio_calls["music_path"], music)
            self.assertEqual(captured["props"], props)
            self.assertIsNone(captured["frame_range"])
            info_json = json.loads((audio_dir / "audio-info.json").read_text(encoding="utf-8"))
            self.assertEqual(info_json["audio_mode"], "music_and_sfx")
            self.assertFalse(info_json["voiceover"])
            self.assertTrue(info_json["sfx"])
            self.assertEqual(info_json["sfx_cues"], 2)
            self.assertEqual(info_json["music_track"], "music.wav")
            self.assertEqual(info_json["duration_seconds"], 30.0)

            self.assertEqual(len(mux_commands), 2)
            mux = mux_commands[0]
            self.assertIn("libx264", mux)
            self.assertIn("aac", mux)
            self.assertIn("scale=1080:1920:flags=lanczos", mux)
            self.assertIn("loudnorm=I=-14:TP=-1.5:LRA=11", mux)
            self.assertEqual(mux[-1], str(destination))
            self.assertEqual(mux_commands[1][-1], str(root / "out" / "thumb.png"))
            self.assertEqual(info["music_track"], "music.wav")
            self.assertEqual(info["audio_mode"], "music_and_sfx")
            self.assertTrue(info["sfx"])
            self.assertEqual(info["width"], 1080)
            inspect.assert_called_once_with(destination)

    def test_render_remotion_scene_builds_cli_command_and_checks_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = root / "remotion"
            project.mkdir()
            cli = root / "remotion-cli.js"
            cli.write_text("// fake", encoding="utf-8")
            props_path = root / "props.json"
            props_path.write_text("{}", encoding="utf-8")
            destination = root / "animation.mp4"
            captured = {}

            def fake_run(command, **kwargs):
                captured["command"] = command
                captured["cwd"] = kwargs["cwd"]
                Path(destination).write_bytes(b"video")
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            env = {
                "REMOTION_CLI_PATH": str(cli),
                "REMOTION_PROJECT_DIR": str(project),
                "NODE_BINARY": "/usr/bin/node",
                "REMOTION_BROWSER_EXECUTABLE": "/usr/bin/chromium",
                "REMOTION_CHROME_MODE": "chrome-for-testing",
            }
            with (
                patch.dict(os.environ, env, clear=False),
                patch("render._remotion_needs_local_binaries", return_value=False),
                patch("render.subprocess.run", side_effect=fake_run),
            ):
                render_remotion_scene(props_path, destination, frame_range="0-29")

            command = captured["command"]
            self.assertEqual(command[:5], ["/usr/bin/node", str(cli), "render", "src/index.tsx", "MotivationVideo"])
            self.assertEqual(command[5], str(destination))
            self.assertIn(f"--props={props_path}", command)
            self.assertIn("--codec=h264", command)
            self.assertIn("--concurrency=1", command)
            self.assertIn("--frames=0-29", command)
            self.assertIn("--browser-executable=/usr/bin/chromium", command)
            self.assertIn("--chrome-mode=chrome-for-testing", command)
            self.assertEqual(captured["cwd"], project)

            def failing_run(command, **kwargs):
                return subprocess.CompletedProcess(command, 1, stdout="", stderr="compositor crashed")

            with (
                patch.dict(os.environ, env, clear=False),
                patch("render._remotion_needs_local_binaries", return_value=False),
                patch("render.subprocess.run", side_effect=failing_run),
            ):
                with self.assertRaisesRegex(RuntimeError, "Remotion rendering failed"):
                    render_remotion_scene(props_path, root / "missing.mp4")


if __name__ == "__main__":
    unittest.main()
