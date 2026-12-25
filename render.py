from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from audio_synth import build_soundtrack, ensure_music_track, list_music_tracks
from concepts import VIDEO_FPS, MAX_VIDEO_SECONDS, MIN_VIDEO_SECONDS


ROOT = Path(__file__).resolve().parent
OUTPUT_ROOT = ROOT / "output" / "videos"


def default_music_directory(root: Path = ROOT) -> Path:
    """Prefer bundled short clips in music/, then optional full tracks in Music/."""
    for candidate in (root / "music", root / "Music"):
        if list_music_tracks(candidate):
            return candidate
    return root / "music"


MUSIC_DIR = default_music_directory()


def resolve_music_track(
    music_directory: Path = MUSIC_DIR,
    video_index: int = 1,
    configured_track: str | None = None,
) -> Path:
    if configured_track:
        if "/" in configured_track or "\\" in configured_track:
            raise ValueError("music_track must be a plain file name from the music directory")
        candidate = music_directory / configured_track
        if not candidate.is_file():
            raise RuntimeError(f"Configured music track was not found: {candidate}")
        if candidate.suffix.lower() not in {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".wav"}:
            raise ValueError("Configured music track must be an audio file")
        return candidate
    return ensure_music_track(music_directory, video_index, duration=55.0)


def _ffmpeg_binary() -> str:
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


_REMOTION_COMPOSITOR_SHIM = r"""#!/usr/bin/env node
const key = "remotion_buffer:";
function send(nonce, body = "") {
  process.stdout.write(key + nonce + ":" + body.length + ":0:" + body);
}
let buffer = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => {
  buffer += chunk;
  let newline;
  while ((newline = buffer.indexOf("\n")) !== -1) {
    const line = buffer.slice(0, newline).trim();
    buffer = buffer.slice(newline + 1);
    if (!line) continue;
    if (line === "EOF") process.exit(0);
    try {
      const message = JSON.parse(line);
      const type = message?.payload?.type;
      if (
        type === "CloseAllVideos" ||
        type === "ExtractFrame" ||
        type === "GetVideoMetadata" ||
        type === "ExtractAudio" ||
        type === "GetSilences"
      ) {
        send(message.nonce, "");
      }
    } catch (error) {}
  }
});
process.stdin.on("end", () => process.exit(0));
"""

_CPU_COUNT_SHIM = r"""const os = require("os");
const realCpus = os.cpus.bind(os);
os.cpus = () => {
  const cpus = realCpus();
  if (cpus && cpus.length > 0) return cpus;
  return Array.from({length: 8}, () => ({
    model: "android",
    speed: 2000,
    times: {user: 0, nice: 0, sys: 0, idle: 0, irq: 0},
  }));
};
"""

_FFMPEG_AAC_SHIM = r"""import os, sys
args = ["aac" if arg == "libfdk_aac" else arg for arg in sys.argv[1:]]
os.execv(FFMPEG_PATH, [FFMPEG_PATH, *args])
"""


def _remotion_needs_local_binaries(project: Path) -> bool:
    scope = project / "node_modules" / "@remotion"
    if not scope.is_dir():
        return False
    return not any(scope.glob("compositor-*"))


def _remotion_managed_browser_exists(project: Path) -> bool:
    cache = project / "node_modules" / ".remotion"
    return any((cache / name).is_dir() for name in ("chrome-headless-shell", "chrome"))


def _detect_system_browser() -> str | None:
    for name in ("headless_shell", "chromium", "chromium-browser", "google-chrome", "chrome"):
        candidate = shutil.which(name)
        if candidate:
            return candidate
    return None


def _write_local_remotion_binaries(directory: Path, node_binary: str, env: dict[str, str]) -> None:
    """Create small shims for platforms where Remotion's bundled tools are unavailable."""
    sh_binary = shutil.which("sh") or "/bin/sh"
    script = directory / "remotion-compositor-shim.cjs"
    script.write_text(_REMOTION_COMPOSITOR_SHIM, encoding="utf-8")
    compositor = directory / "remotion"
    compositor.write_text(
        f"#!{sh_binary}\nexec {shlex.quote(node_binary)} {shlex.quote(str(script))} \"$@\"\n",
        encoding="utf-8",
    )
    compositor.chmod(0o755)
    ffmpeg = _ffmpeg_binary()
    wrapper = directory / "ffmpeg"
    wrapper.write_text(
        f"#!{sys.executable}\n"
        + _FFMPEG_AAC_SHIM.replace("FFMPEG_PATH", repr(ffmpeg)),
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        probe_wrapper = directory / "ffprobe"
        probe_wrapper.write_text(
            f"#!{sh_binary}\nexec {shlex.quote(ffprobe)} \"$@\"\n",
            encoding="utf-8",
        )
        probe_wrapper.chmod(0o755)
    try:
        cores = subprocess.run(
            [node_binary, "-e", "process.stdout.write(String(require('os').cpus().length))"],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        cpu_count = int(cores.stdout.strip() or "0")
    except (OSError, ValueError, subprocess.SubprocessError):
        cpu_count = 1
    if cpu_count == 0:
        preload = directory / "cpu-count-shim.cjs"
        preload.write_text(_CPU_COUNT_SHIM, encoding="utf-8")
        existing = env.get("NODE_OPTIONS", "").strip()
        option = f"--require={preload}"
        env["NODE_OPTIONS"] = f"{existing} {option}".strip()


def render_remotion_scene(
    props_path: Path,
    destination: Path,
    frame_range: str | None = None,
) -> None:
    remotion_cli = Path(os.getenv(
        "REMOTION_CLI_PATH",
        str(ROOT / "remotion" / "node_modules" / ".bin" / "remotion"),
    ))
    remotion_project = Path(os.getenv("REMOTION_PROJECT_DIR", str(ROOT / "remotion")))
    node_binary = os.getenv("NODE_BINARY") or shutil.which("node") or "node"
    env = os.environ.copy()
    if remotion_cli.suffix == ".js" or not Path("/usr/bin/env").exists():
        prefix = [node_binary, str(remotion_cli)]
    else:
        prefix = [str(remotion_cli)]
    command = [
        *prefix, "render", "src/index.tsx", "MotivationVideo",
        str(destination), f"--props={props_path}", "--codec=h264", "--concurrency=1",
        "--log=error",
    ]
    marker = os.getenv("REMOTION_SYSTEM_CHROMIUM_MARKER")
    system_chromium = bool(marker and Path(marker).is_file())
    browser = (
        "/usr/bin/chromium"
        if system_chromium
        else os.getenv("REMOTION_BROWSER_EXECUTABLE") or os.getenv("CHROMIUM_PATH")
    )
    if not browser and not _remotion_managed_browser_exists(remotion_project):
        browser = _detect_system_browser()
    if browser:
        command.append(f"--browser-executable={browser}")
    chrome_mode = "chrome-for-testing" if system_chromium else os.getenv("REMOTION_CHROME_MODE")
    gl_backend = "swangle" if system_chromium else os.getenv("REMOTION_GL")
    if browser and not system_chromium and not os.getenv("REMOTION_BROWSER_EXECUTABLE") and not os.getenv("CHROMIUM_PATH"):
        chrome_mode = chrome_mode or "chrome-for-testing"
        gl_backend = gl_backend or ("swiftshader" if Path(browser).name == "headless_shell" else "swangle")
    if chrome_mode:
        command.append(f"--chrome-mode={chrome_mode}")
    if gl_backend:
        command.append(f"--gl={gl_backend}")
    if frame_range:
        command.append(f"--frames={frame_range}")
    binaries_directory = os.getenv("REMOTION_BINARIES_DIRECTORY")
    temp_binaries: tempfile.TemporaryDirectory[str] | None = None
    if not binaries_directory and _remotion_needs_local_binaries(remotion_project):
        temp_binaries = tempfile.TemporaryDirectory(prefix="remotion-local-binaries-")
        binaries_directory = temp_binaries.name
        _write_local_remotion_binaries(Path(binaries_directory), node_binary, env)
    if binaries_directory:
        command.append(f"--binaries-directory={binaries_directory}")
    timeout = 30 * 60 if os.getenv("CI", "").lower() == "true" and not frame_range else None
    started = time.monotonic()
    try:
        result = subprocess.run(
            command,
            cwd=remotion_project,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
            env=env,
        )
    finally:
        if temp_binaries is not None:
            temp_binaries.cleanup()
    elapsed = time.monotonic() - started
    if result.returncode or not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError(f"Remotion rendering failed: {result.stderr[-1600:]}")
    print(f"Remotion scene rendered in {elapsed:.1f} seconds.")


def inspect_video(video: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe is required to validate the final MP4")
    result = subprocess.run(
        [
            ffprobe, "-v", "error", "-show_entries",
            "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
            "-of", "json", str(video),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"Could not inspect the final MP4: {result.stderr[-800:]}")
    info = json.loads(result.stdout)
    streams = info.get("streams", [])
    video_stream = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    audio_stream = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
    duration = float(info.get("format", {}).get("duration", 0))
    if not video_stream or not audio_stream:
        raise RuntimeError("Final MP4 must contain both video and audio streams")
    if video_stream.get("codec_name") != "h264":
        raise RuntimeError("Final video codec must be H.264")
    if (video_stream.get("width"), video_stream.get("height")) != (1080, 1920):
        raise RuntimeError("Final video must be 1080x1920")
    if video_stream.get("r_frame_rate") != "30/1":
        raise RuntimeError("Final video must be 30 fps")
    if audio_stream.get("codec_name") != "aac":
        raise RuntimeError("Final audio codec must be AAC")
    if int(audio_stream.get("channels", 0)) != 2:
        raise RuntimeError("Final audio must be stereo")
    if not MIN_VIDEO_SECONDS - 0.25 <= duration <= MAX_VIDEO_SECONDS + 0.25:
        raise RuntimeError(
            f"Final video duration must be {MIN_VIDEO_SECONDS:.0f}-{MAX_VIDEO_SECONDS:.0f} seconds, got {duration:.2f}"
        )
    ffmpeg = _ffmpeg_binary()
    volume = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(video), "-af", "volumedetect", "-vn", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    mean_line = next((line for line in volume.stderr.splitlines() if "mean_volume:" in line), "")
    try:
        mean_volume = float(mean_line.split("mean_volume:")[1].split("dB")[0].strip())
    except (IndexError, ValueError):
        mean_volume = -99.0
    if mean_volume < -45.0:
        raise RuntimeError(f"Final video audio appears silent (mean volume {mean_volume:.1f} dB)")
    return {
        "duration_seconds": duration,
        "width": video_stream["width"],
        "height": video_stream["height"],
        "fps": 30,
        "video_codec": "h264",
        "audio_codec": "aac",
        "audio_channels": int(audio_stream["channels"]),
        "mean_volume_db": mean_volume,
    }


def render_video(
    props: dict[str, Any],
    destination: Path,
    audio_dir: Path,
    *,
    video_index: int = 1,
    music_directory: Path = MUSIC_DIR,
    music_track: str | None = None,
    thumbnail_destination: Path | None = None,
) -> dict[str, Any]:
    """Render a continuous animation to MP4 with background music and action-synced SFX."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    audio_dir = Path(audio_dir)
    audio_dir.mkdir(parents=True, exist_ok=True)
    duration = props["durationInFrames"] / VIDEO_FPS

    props_path = destination.parent / "props.json"
    props_path.write_text(json.dumps(props, indent=2) + "\n", encoding="utf-8")

    selected_music = resolve_music_track(music_directory, video_index, music_track)
    beats = props.get("beats") or []
    has_sfx = bool(beats)
    audio_mode = "music_and_sfx" if has_sfx else "music_only"
    soundtrack = audio_dir / "soundtrack.wav"
    build_soundtrack(
        soundtrack,
        duration=duration,
        beats=beats,
        music_path=selected_music,
        fps=VIDEO_FPS,
        sfx_gain=0.72 if has_sfx else 0.0,
        voice_segments=[],
        duck_music=False,
    )
    (audio_dir / "audio-info.json").write_text(
        json.dumps(
            {
                "audio_mode": audio_mode,
                "voiceover": False,
                "sfx": has_sfx,
                "sfx_cues": len(beats),
                "music_track": selected_music.name,
                "duration_seconds": round(duration, 3),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    ffmpeg = _ffmpeg_binary()
    with tempfile.TemporaryDirectory(prefix="ytstikman-render-") as temp_dir:
        temp_path = Path(temp_dir)
        animation = temp_path / "animation.mp4"
        render_remotion_scene(props_path, animation)
        video_command = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(animation),
            "-i", str(soundtrack),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", f"scale={props['width']}:{props['height']}:flags=lanczos",
            "-r", str(VIDEO_FPS), "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-movflags", "+faststart", str(destination),
        ]
        rendered = subprocess.run(video_command, capture_output=True, text=True, check=False)
        if rendered.returncode or not destination.is_file() or destination.stat().st_size == 0:
            raise RuntimeError(f"Video mux failed: {rendered.stderr[-1200:]}")

    thumbnail = thumbnail_destination or destination.with_name("thumbnail.png")
    thumbnail_time = max(1.0, duration * 0.80)
    thumbnail_result = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{thumbnail_time:.2f}",
         "-i", str(destination), "-frames:v", "1", str(thumbnail)],
        capture_output=True,
        text=True,
        check=False,
    )
    if thumbnail_result.returncode or not thumbnail.is_file() or thumbnail.stat().st_size == 0:
        raise RuntimeError(f"Could not extract the video thumbnail: {thumbnail_result.stderr[-800:]}")
    info = inspect_video(destination)
    info["music_track"] = selected_music.name
    info["audio_mode"] = audio_mode
    info["sfx"] = has_sfx
    return info
