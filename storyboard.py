from __future__ import annotations

import json
import logging
import math
import os
from copy import deepcopy
from pathlib import Path
from typing import Any

from api_retry import retry_api_call
from concepts import (
    ATTEMPT_COLORS,
    ATTEMPT_OUTCOMES,
    CONCEPTS,
    DEFAULT_COUNTDOWN_LABELS,
    MAX_VIDEO_SECONDS,
    MIN_VIDEO_SECONDS,
    RIGHT_PROP_STYLES,
    SCENE_KINDS,
    SKY_MOODS,
    THEMES,
    VIDEO_FPS,
    concept_for_index,
    theme_name,
)


ROOT = Path(__file__).resolve().parent
STATE_FILE = ROOT / "series-state.json"
DEFAULT_TEXT_MODEL = "gemini-3.5-flash-lite"
LOGGER = logging.getLogger(__name__)

ACCENT_COLORS = ("yellow", "red", "blue", "green")
_DEFAULT_PROP_BY_KIND = {
    "rocket_launchpad": "mega_rocket",
    "tower_skyline": "polished_stone",
    "bridge_canyon": "giant_blueprint",
    "mountain_ascent": "pristine_gear",
}


def _clean_ascii(value: Any, field: str, *, max_length: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError(f"{field} cannot be empty")
    if not cleaned.isascii():
        raise ValueError(f"{field} must use ASCII English text")
    if len(cleaned) > max_length:
        raise ValueError(f"{field} must be at most {max_length} characters")
    return cleaned


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    return float(value)


def _validate_label(value: Any, field: str, *, max_length: int = 22, required: bool = False) -> str | None:
    if value is None or value == "":
        if required:
            raise ValueError(f"{field} is required")
        return None
    return _clean_ascii(value, field, max_length=max_length)


def validate_attempt(raw: Any, index: int, total: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"scenes[0].attempts[{index}] must be an object")
    prefix = f"scenes[0].attempts[{index}]."
    badge = _clean_ascii(raw.get("badge"), f"{prefix}badge", max_length=10)
    outcome = raw.get("outcome")
    if outcome not in ATTEMPT_OUTCOMES:
        raise ValueError(f"{prefix}outcome must be one of: {', '.join(ATTEMPT_OUTCOMES)}")
    is_final = index == total - 1
    if is_final and outcome != "breakthrough":
        raise ValueError(f"{prefix}outcome on the final attempt must be 'breakthrough'")
    if not is_final and outcome == "breakthrough":
        raise ValueError(f"{prefix}outcome can only be 'breakthrough' on the final attempt")

    ride = raw.get("ride", False)
    if not isinstance(ride, bool):
        raise ValueError(f"{prefix}ride must be a boolean")

    scale = _number(raw.get("scale", 0.7), f"{prefix}scale")
    if not 0.25 <= scale <= 1.6:
        raise ValueError(f"{prefix}scale must be between 0.25 and 1.6")

    color = raw.get("color", "red")
    if color not in ATTEMPT_COLORS:
        raise ValueError(f"{prefix}color must be one of: {', '.join(ATTEMPT_COLORS)}")

    return {
        "badge": badge,
        "outcome": outcome,
        "ride": ride,
        "scale": round(scale, 2),
        "color": color,
    }


def validate_scene(raw: Any, index: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"scenes[{index}] must be an object")
    prefix = f"scenes[{index}]."
    kind = raw.get("kind")
    if kind not in SCENE_KINDS:
        raise ValueError(f"{prefix}kind must be one of: {', '.join(SCENE_KINDS)}")

    duration = _number(raw.get("duration"), f"{prefix}duration")
    if not MIN_VIDEO_SECONDS <= duration <= MAX_VIDEO_SECONDS:
        raise ValueError(
            f"{prefix}duration must be between {MIN_VIDEO_SECONDS:.0f} and {MAX_VIDEO_SECONDS:.0f} seconds"
        )

    left_label = _validate_label(raw.get("left_label"), f"{prefix}left_label", max_length=22, required=True)
    right_label = _validate_label(raw.get("right_label"), f"{prefix}right_label", max_length=22, required=True)

    accent_color = raw.get("accent_color", "yellow")
    if accent_color not in ACCENT_COLORS:
        raise ValueError(f"{prefix}accent_color must be one of: {', '.join(ACCENT_COLORS)}")

    sky_mood = raw.get("sky_mood", "midnight")
    if sky_mood not in SKY_MOODS:
        raise ValueError(f"{prefix}sky_mood must be one of: {', '.join(SKY_MOODS)}")

    right_prop_style = raw.get("right_prop_style") or _DEFAULT_PROP_BY_KIND[kind]
    if right_prop_style not in RIGHT_PROP_STYLES:
        raise ValueError(f"{prefix}right_prop_style must be one of: {', '.join(RIGHT_PROP_STYLES)}")

    raw_attempts = raw.get("attempts")
    if not isinstance(raw_attempts, list) or not 5 <= len(raw_attempts) <= 8:
        raise ValueError(f"{prefix}attempts must contain 5 to 8 attempts")
    attempts = [validate_attempt(item, idx, len(raw_attempts)) for idx, item in enumerate(raw_attempts)]

    raw_countdown = raw.get("countdown_labels", DEFAULT_COUNTDOWN_LABELS)
    if not isinstance(raw_countdown, list) or not 2 <= len(raw_countdown) <= 4:
        raise ValueError(f"{prefix}countdown_labels must contain 2 to 4 short labels")
    countdown_labels = [
        _clean_ascii(item, f"{prefix}countdown_labels[{idx}]", max_length=10)
        for idx, item in enumerate(raw_countdown)
    ]

    scene: dict[str, Any] = {
        "kind": kind,
        "duration": duration,
        "left_label": left_label,
        "right_label": right_label,
        "accent_color": accent_color,
        "sky_mood": sky_mood,
        "right_prop_style": right_prop_style,
        "attempts": attempts,
        "countdown_labels": countdown_labels,
    }

    target_label = _validate_label(raw.get("target_label"), f"{prefix}target_label", max_length=14)
    if target_label:
        scene["target_label"] = target_label

    return scene


def validate_storyboard(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("Storyboard must be a JSON object")
    title = _clean_ascii(raw.get("title"), "title", max_length=70)
    theme = _clean_ascii(raw.get("theme"), "theme", max_length=50)

    raw_scenes = raw.get("scenes")
    if not isinstance(raw_scenes, list) or len(raw_scenes) != 1:
        raise ValueError("Single continuous video format requires exactly 1 scene in scenes")
    scenes = [validate_scene(raw_scenes[0], 0)]
    total_duration = sum(scene["duration"] for scene in scenes)
    if not MIN_VIDEO_SECONDS <= total_duration <= MAX_VIDEO_SECONDS:
        raise ValueError(
            f"Total duration must be {MIN_VIDEO_SECONDS:.0f}-{MAX_VIDEO_SECONDS:.0f} seconds, "
            f"got {total_duration:.1f}"
        )

    lesson_raw = raw.get("lesson_summary")
    lesson_summary = (
        _clean_ascii(lesson_raw, "lesson_summary", max_length=160)
        if lesson_raw not in (None, "")
        else f"{scenes[0]['left_label']} keeps iterating until breakthrough while {scenes[0]['right_label']} stays stalled."
    )

    return {
        "title": title,
        "theme": theme,
        "lesson_summary": lesson_summary,
        "scenes": scenes,
    }


def _attempt_weight(attempt: dict[str, Any]) -> float:
    outcome = attempt["outcome"]
    if outcome == "breakthrough":
        return 2.4
    if outcome == "eject_parachute":
        return 1.65
    if outcome == "blast_back":
        return 1.35
    if outcome == "crash_mid":
        return 1.4 if attempt.get("ride") else 1.1
    if outcome == "near_miss":
        return 1.15
    return 1.0


def build_timeline_and_beats(
    scene: dict[str, Any],
    total_frames: int,
    fps: int = VIDEO_FPS,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Compute exact per-attempt animation frames and frame-locked SFX cues."""
    attempts = scene["attempts"]
    countdown_labels = scene.get("countdown_labels", DEFAULT_COUNTDOWN_LABELS)
    weights = [_attempt_weight(attempt) for attempt in attempts]
    total_weight = sum(weights)

    timed_attempts: list[dict[str, Any]] = []
    beats: list[dict[str, Any]] = []
    countdown_frames: list[int] = []

    cursor = 0
    accumulated = 0.0
    for idx, (attempt, weight) in enumerate(zip(attempts, weights)):
        accumulated += weight
        end_frame = (
            total_frames
            if idx == len(attempts) - 1
            else min(total_frames - (len(attempts) - 1 - idx), int(round(total_frames * accumulated / total_weight)))
        )
        end_frame = max(cursor + 12, end_frame)
        span = end_frame - cursor
        is_final = idx == len(attempts) - 1
        outcome = attempt["outcome"]

        build_end = cursor + max(2, int(round(span * (0.24 if is_final else 0.16))))
        launch_frame = cursor + max(build_end - cursor + 2, int(round(span * (0.48 if is_final else 0.25))))
        if is_final:
            event_frame = cursor + int(round(span * 0.84))
            recover_frame = end_frame - 2
        elif outcome == "eject_parachute":
            event_frame = cursor + int(round(span * 0.54))
            recover_frame = cursor + int(round(span * 0.86))
        elif outcome == "blast_back":
            event_frame = cursor + int(round(span * 0.62))
            recover_frame = cursor + int(round(span * 0.88))
        else:
            event_frame = cursor + int(round(span * 0.58))
            recover_frame = cursor + int(round(span * 0.86))

        timed = {
            **attempt,
            "index": idx,
            "startFrame": cursor,
            "buildEndFrame": build_end,
            "launchFrame": launch_frame,
            "eventFrame": event_frame,
            "recoverFrame": recover_frame,
            "endFrame": end_frame,
        }
        timed_attempts.append(timed)

        if attempt.get("scale", 0) >= 0.68 or attempt.get("ride") or is_final:
            beats.append({"startFrame": cursor + 2, "sfx": "pop", "gain": 0.72})

        if is_final:
            cd_count = len(countdown_labels)
            cd_window = max(cd_count, launch_frame - build_end)
            for cd_idx in range(cd_count):
                cd_frame = build_end + int(round((cd_idx / cd_count) * cd_window))
                countdown_frames.append(cd_frame)
                if cd_idx < cd_count - 1:
                    beats.append({"startFrame": cd_frame, "sfx": "tick", "gain": 0.88})
            riser_frame = max(build_end, launch_frame - int(round(0.75 * fps)))
            beats.append({"startFrame": riser_frame, "sfx": "riser", "gain": 0.82})
            beats.append({"startFrame": launch_frame, "sfx": "launch", "gain": 1.15})
            beats.append({"startFrame": event_frame, "sfx": "impact", "gain": 0.78})
            beats.append({"startFrame": min(end_frame - 6, event_frame + 6), "sfx": "pop", "gain": 0.85})
        else:
            launch_sfx = "launch" if attempt.get("scale", 0) >= 0.7 else "whoosh"
            beats.append({"startFrame": launch_frame, "sfx": launch_sfx, "gain": 0.82})
            if outcome in {"crash_low", "crash_mid", "blast_back"}:
                beats.append({
                    "startFrame": event_frame,
                    "sfx": "impact",
                    "gain": 1.05 if outcome == "blast_back" else 0.85,
                })
            elif outcome == "eject_parachute":
                beats.append({"startFrame": event_frame, "sfx": "whoosh", "gain": 0.88})
                beats.append({"startFrame": recover_frame, "sfx": "impact", "gain": 0.58})
            elif outcome == "near_miss":
                beats.append({"startFrame": event_frame, "sfx": "whoosh", "gain": 0.72})

        cursor = end_frame

    beats.sort(key=lambda item: item["startFrame"])
    timeline = {
        "attempts": timed_attempts,
        "countdownFrames": countdown_frames,
    }
    return timeline, beats


def build_props(storyboard: dict[str, Any], episode: int, *, width: int = 1080, height: int = 1920) -> dict[str, Any]:
    storyboard = validate_storyboard(storyboard)
    scene = storyboard["scenes"][0]
    total_frames = max(1, int(round(scene["duration"] * VIDEO_FPS)))
    timeline, beats = build_timeline_and_beats(scene, total_frames, VIDEO_FPS)

    scene_item = deepcopy(scene)
    scene_item["startFrame"] = 0
    scene_item["endFrame"] = total_frames
    scene_item["frames"] = total_frames
    scene_item["timeline"] = timeline

    props = {
        "width": width,
        "height": height,
        "fps": VIDEO_FPS,
        "durationInFrames": total_frames,
        "episode": episode,
        "title": storyboard["title"],
        "theme": storyboard["theme"],
        "videoType": "single_continuous",
        "scenes": [scene_item],
        "beats": beats,
    }
    validate_props(props)
    return props


def validate_props(props: dict[str, Any]) -> None:
    if props.get("width") != 1080 or props.get("height") != 1920:
        raise ValueError("Rendered video must be 1080x1920")
    if props.get("fps") != VIDEO_FPS:
        raise ValueError("Rendered video must be 30 fps")
    frames = props.get("durationInFrames")
    if not isinstance(frames, int) or isinstance(frames, bool):
        raise ValueError("durationInFrames must be an integer")
    seconds = frames / VIDEO_FPS
    if not MIN_VIDEO_SECONDS - 0.05 <= seconds <= MAX_VIDEO_SECONDS + 0.05:
        raise ValueError("Video duration must be 25-50 seconds")
    scenes = props.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != 1:
        raise ValueError("props.scenes must contain exactly 1 continuous scene")
    scene = scenes[0]
    if scene.get("startFrame") != 0:
        raise ValueError("Continuous scene must start at frame 0")
    if not isinstance(scene.get("frames"), int) or scene["frames"] <= 0:
        raise ValueError("Continuous scene must have positive frames")
    if scene.get("endFrame") != frames or scene.get("frames") != frames:
        raise ValueError("Continuous scene frames must equal durationInFrames")
    beats = props.get("beats", [])
    if not isinstance(beats, list):
        raise ValueError("props.beats must be a list")
    for beat in beats:
        if not isinstance(beat, dict) or not isinstance(beat.get("startFrame"), int):
            raise ValueError("Each beat must have an integer startFrame")
        if not 0 <= beat["startFrame"] <= frames:
            raise ValueError("Beat startFrame out of video range")


def read_next_video(state_path: Path = STATE_FILE) -> int:
    if not state_path.exists():
        return 1
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
        value = payload.get("next_video", 1)
    except (json.JSONDecodeError, AttributeError) as exc:
        raise RuntimeError(f"Invalid series state file: {state_path}") from exc
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise RuntimeError(f"Invalid next_video value in {state_path}")
    return value


def advance_state(state_path: Path = STATE_FILE) -> int:
    current = read_next_video(state_path)
    next_video = current + 1
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = state_path.with_suffix(state_path.suffix + ".tmp")
    temporary.write_text(json.dumps({"next_video": next_video}, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, state_path)
    return next_video


_CONTINUOUS_SCENE_GUIDE = """
Single continuous side-by-side scene schema (scenes array MUST contain exactly 1 object):
- kind: one of "rocket_launchpad", "tower_skyline", "bridge_canyon", "mountain_ascent"
- duration: 32 to 40 seconds (typically 36)
- left_label: uppercase label floating above the persistent/iterating character (<=20 chars, e.g. "ACTION TAKER")
- right_label: uppercase label floating above the stalled/perfectionist character (<=20 chars, e.g. "PERFECTIONIST")
- accent_color: one of "yellow", "red", "blue", "green"
- sky_mood: one of "midnight", "deep_navy", "twilight", "obsidian"
- right_prop_style: one of "mega_rocket", "giant_blueprint", "polished_stone", "pristine_gear"
- attempts: array of 5 to 7 sequential attempts by the left character, growing from small/crude to huge:
  Each attempt object has:
  - badge (<=8 chars, e.g. "1", "2", "3", "4", "5", "6", "7")
  - outcome: earlier attempts use "crash_low", "crash_mid", "blast_back", "eject_parachute", or "near_miss"; FINAL attempt MUST be "breakthrough"
  - ride: boolean (true when character rides/climbs onto the build)
  - scale: number rising progressively from ~0.36 to ~1.38
  - color: one of "red", "orange", "green", "blue", "white"
- countdown_labels: 3 or 4 short labels for the final breakthrough (e.g. ["T-03", "T-02", "T-01", "GO!"])
- optional target_label (<=12 chars, omit or keep blank for clean sky)
DO NOT include headlines, captions, watermarks, or multiple scenes. Everything plays out visually in one continuous world.
"""


def _build_gemini_prompt(concept: dict[str, Any], feedback: str = "") -> str:
    theme = theme_name(concept["theme_id"])
    preferred_kind = concept["scenes"][0]["kind"]
    return f"""Create one original vertical motivational animation storyboard in a single continuous side-by-side comparison world (Just Animated style, no top/bottom captions, no voiceover).
Theme: {theme}
Creative angle: {concept['title']}
Preferred world kind: {preferred_kind}

Visual style: atmospheric dark night skyline with moon, spotlights, hazard platforms, glossy reflection floor, blank-head white silhouette stickmen, ONLY floating character labels and prop numbers/countdowns. Left character iterates fast through messy failing attempts until achieving a colossal breakthrough; right character stays stalled endlessly inspecting one polished plan/prop.
{_CONTINUOUS_SCENE_GUIDE}
Return ONLY valid JSON with keys:
- title (<=65 chars)
- theme (exactly "{theme}")
- lesson_summary (<=140 chars, ASCII summary for YouTube description only)
- scenes (array with EXACTLY 1 continuous scene object)
Do not use Markdown fences or commentary.{feedback}"""


def generate_gemini_storyboard(
    concept: dict[str, Any],
    *,
    model: str | None = None,
    max_attempts: int = 3,
) -> dict[str, Any]:
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: python -m pip install -r requirements.txt") from exc
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required for Gemini storyboard generation")
    client = genai.Client(api_key=api_key)
    text_model = model or os.getenv("GEMINI_TEXT_MODEL", DEFAULT_TEXT_MODEL)
    prompt = _build_gemini_prompt(concept)
    feedback = ""
    failures: list[str] = []
    for attempt in range(1, max_attempts + 1):
        response = retry_api_call(
            lambda: client.models.generate_content(
                model=text_model,
                contents=prompt + feedback,
                config={"response_mime_type": "application/json"},
            ),
            "Gemini storyboard generation",
        )
        raw_text = getattr(response, "text", "") or ""
        try:
            payload = json.loads(raw_text)
            storyboard = validate_storyboard(payload)
            storyboard["theme"] = theme_name(concept["theme_id"])
            return storyboard
        except (json.JSONDecodeError, ValueError) as exc:
            failures.append(f"attempt {attempt}: {exc}")
            if attempt == max_attempts:
                snippet = " ".join(raw_text.split())[:400]
                raise ValueError(
                    "Gemini storyboard failed validation after "
                    f"{max_attempts} attempts: " + "; ".join(failures) + f" | last response: {snippet}"
                ) from exc
            previous = " ".join(raw_text.split())[:2500]
            feedback = (
                f"\n\nYour previous JSON failed validation: {exc}\n"
                f"Previous response:\n{previous}\n"
                "Return a completely corrected JSON object that follows every rule above."
            )
    raise AssertionError("unreachable")


def load_storyboard(
    concept: dict[str, Any],
    *,
    source: str = "auto",
    model: str | None = None,
    dry_run: bool = False,
) -> tuple[dict[str, Any], str]:
    """Return (storyboard, source_label). Built-in concepts are always the safe fallback."""
    if source not in {"auto", "library", "gemini"}:
        raise ValueError("content_source must be auto, library, or gemini")
    library = validate_storyboard(
        {
            "title": concept["title"],
            "theme": theme_name(concept["theme_id"]),
            "lesson_summary": concept.get("lesson_summary", ""),
            "scenes": concept["scenes"],
        }
    )
    if source == "library" or (source == "auto" and (dry_run or not os.getenv("GEMINI_API_KEY", "").strip())):
        return library, "library"
    try:
        generated = generate_gemini_storyboard(concept, model=model)
        return generated, "gemini"
    except Exception as exc:
        if source == "gemini":
            raise
        LOGGER.warning("Gemini storyboard unavailable; using built-in concept (%s).", exc)
        return library, "library_fallback"


def collect_captions(storyboard: dict[str, Any]) -> list[str]:
    """Return concise story beats for metadata without requiring on-screen captions."""
    scene = storyboard["scenes"][0]
    badges = " -> ".join(item["badge"] for item in scene["attempts"])
    return [
        storyboard.get("lesson_summary", ""),
        f"{scene['left_label']} vs {scene['right_label']} ({badges})",
    ]


def build_youtube_metadata(storyboard: dict[str, Any], video_index: int) -> dict[str, Any]:
    theme = storyboard["theme"]
    scene = storyboard["scenes"][0]
    title = f"{storyboard['title']} | {theme} #shorts"[:100]
    lessons = [line for line in collect_captions(storyboard) if line]
    description_lines = [
        storyboard["title"],
        "",
        f"Theme: {theme}",
        f"Contrast: {scene['left_label']} vs {scene['right_label']}",
        "",
        "Story takeaway:",
        *[f"- {line}" for line in lessons],
        "",
        "Music & sound effects. Visual stickman storytelling with no voiceover.",
        "#Shorts #Motivation #Discipline #Mindset #Consistency #Action",
    ]
    description = "\n".join(description_lines)[:5000]
    tags_by_theme = {
        "Action vs Perfectionism": ["motivation", "perfectionism", "action taker", "consistency", "stickman", "shorts"],
        "Discipline vs Motivation": ["discipline", "motivation", "routine", "consistency", "stickman", "shorts"],
        "Compounding & Invisible Work": ["compounding", "habits", "consistency", "patience", "growth", "shorts"],
        "Mindset & Comfort Zone": ["mindset", "comfort zone", "fear", "courage", "self belief", "shorts"],
    }
    tags = tags_by_theme.get(theme, ["motivation", "mindset", "discipline", "shorts"])
    return {"title": title, "description": description, "tags": tags}


def describe_library() -> str:
    return f"{len(CONCEPTS)} curated continuous-story concepts across {len(THEMES)} themes"
