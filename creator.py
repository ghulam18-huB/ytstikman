from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from concepts import CONCEPTS, THEMES, concept_for_index, theme_name
from notifications import notify_automation_failed, notify_upload_succeeded
from render import OUTPUT_ROOT, render_video
from storyboard import (
    STATE_FILE,
    DEFAULT_TEXT_MODEL,
    advance_state,
    build_props,
    build_youtube_metadata,
    load_storyboard,
    read_next_video,
    validate_storyboard,
)
from youtube_upload import upload_video_to_youtube, validate_youtube_authorization


ROOT = Path(__file__).resolve().parent


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(ROOT / ".env")


def _generate_one(
    *,
    video_index: int,
    target_date: date,
    output_root: Path,
    state_file: Path,
    dry_run: bool,
    content_source: str,
    theme: str,
    music_track: str | None,
) -> dict[str, Any]:
    concept = concept_for_index(video_index, theme)
    effective_source = "library" if dry_run and content_source == "auto" else content_source
    storyboard, storyboard_source = load_storyboard(
        concept,
        source=effective_source,
        model=os.getenv("GEMINI_TEXT_MODEL", DEFAULT_TEXT_MODEL),
        dry_run=dry_run,
    )
    storyboard = validate_storyboard(storyboard)
    props = build_props(storyboard, video_index)
    metadata = build_youtube_metadata(storyboard, video_index)

    output_dir = output_root / f"video-{video_index:03d}-{target_date.isoformat()}"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "storyboard.json").write_text(
        json.dumps(storyboard, indent=2) + "\n",
        encoding="utf-8",
    )

    video = output_dir / "video.mp4"
    thumbnail = output_dir / "thumbnail.png"
    audio_dir = output_dir / "audio"
    info = render_video(
        props,
        video,
        audio_dir,
        video_index=video_index,
        music_track=music_track,
        thumbnail_destination=thumbnail,
    )

    beats = props.get("beats") or []
    manifest = {
        "video_index": video_index,
        "library_size": len(CONCEPTS),
        "concept_id": concept["id"],
        "video_type": "single_continuous",
        "metaphor": storyboard["scenes"][0]["kind"],
        "theme": storyboard["theme"],
        "theme_id": concept["theme_id"],
        "title": storyboard["title"],
        "storyboard_source": storyboard_source,
        "audio_mode": info.get("audio_mode", "music_and_sfx" if beats else "music_only"),
        "voiceover": False,
        "sfx": bool(info.get("sfx", bool(beats))),
        "sfx_cues": len(beats),
        "background_music": info["music_track"],
        "duration_seconds": round(info["duration_seconds"], 2),
        "width": info["width"],
        "height": info["height"],
        "fps": info["fps"],
        "video_codec": info["video_codec"],
        "audio_codec": info["audio_codec"],
        "mean_volume_db": info["mean_volume_db"],
        "video": video.name,
        "thumbnail": thumbnail.name,
        "soundtrack": "audio/soundtrack.wav",
        "audio_info": "audio/audio-info.json",
        "props": "props.json",
        "storyboard": "storyboard.json",
        "youtube": metadata,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    if dry_run:
        print(f"Preview generated: {video} ({info['duration_seconds']:.1f} seconds, {manifest['audio_mode']})")
        return {"index": video_index, "title": storyboard["title"], "theme": storyboard["theme"], "video": str(video), "uploaded": False}

    privacy_status = os.getenv("YOUTUBE_PRIVACY_STATUS", "public")
    link = upload_video_to_youtube(
        metadata,
        video,
        thumbnail=thumbnail,
        privacy_status=privacy_status,
    )
    next_video = advance_state(state_file)
    notify_upload_succeeded(
        video_index,
        storyboard["title"],
        storyboard["theme"],
        link,
        info["duration_seconds"],
        next_video,
        privacy_status,
    )
    print(f"Published video index {video_index}: {link}; next index: {next_video}")
    return {"index": video_index, "title": storyboard["title"], "theme": storyboard["theme"], "link": link, "uploaded": True}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate and publish single continuous side-by-side stick-figure motivation Shorts.",
    )
    parser.add_argument("--date", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--state-file", type=Path, default=STATE_FILE)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--count", type=int, default=1, help="Number of videos to generate in this run (1-10)")
    parser.add_argument("--dry-run", action="store_true", help="Render preview(s) locally without uploading or advancing state")
    parser.add_argument(
        "--content-source",
        choices=("auto", "library", "gemini"),
        default="auto",
        help="auto uses Gemini when a key is configured, with built-in concepts as fallback; dry-run defaults to library",
    )
    parser.add_argument(
        "--theme",
        choices=("all", "action", "discipline", "compounding", "mindset"),
        default="all",
        help="Restrict selection to one theme (default rotates through all four themes)",
    )
    parser.add_argument("--music-track", default=os.getenv("MUSIC_TRACK") or None, help="Exact file name from music/ to use")
    args = parser.parse_args()

    if not 1 <= args.count <= 10:
        parser.error("--count must be between 1 and 10")
    if args.theme != "all":
        theme_ids = {theme["id"] for theme in THEMES}
        if args.theme not in theme_ids:
            parser.error(f"Unknown theme: {args.theme}")

    _load_dotenv()
    failure_marker = args.output_root / ".ntfy_failure_sent"
    if failure_marker.exists():
        failure_marker.unlink()

    current_index: int | None = None
    current_title: str | None = None
    current_theme: str | None = None
    try:
        if not args.dry_run:
            validate_youtube_authorization()
        start_index = read_next_video(args.state_file)
        results: list[dict[str, Any]] = []
        for offset in range(args.count):
            video_index = start_index + offset
            current_index = video_index
            preview = concept_for_index(video_index, args.theme)
            current_title = preview["title"]
            current_theme = theme_name(preview["theme_id"])
            result = _generate_one(
                video_index=video_index,
                target_date=args.date,
                output_root=args.output_root,
                state_file=args.state_file,
                dry_run=args.dry_run,
                content_source=args.content_source,
                theme=args.theme,
                music_track=args.music_track,
            )
            results.append(result)
        if args.theme != "all" and not args.dry_run:
            # State advances once per published video; store the next global index.
            pass
        print(json.dumps({"generated": len(results), "results": results}, indent=2))
        return 0
    except Exception as exc:
        if notify_automation_failed(
            str(exc),
            video_index=current_index,
            title=current_title,
            theme=current_theme,
        ):
            try:
                args.output_root.mkdir(parents=True, exist_ok=True)
                failure_marker.write_text("sent\n", encoding="utf-8")
            except OSError:
                pass
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
