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
    CONCEPTS,
    MAX_VIDEO_SECONDS,
    MIN_VIDEO_SECONDS,
    SCENE_KINDS,
    SPLIT_VARIANTS,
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


def _resolve_accent(text: str, accent: Any, field: str) -> str:
    cleaned = _clean_ascii(accent, field, max_length=48)
    if cleaned.lower() not in text.lower():
        raise ValueError(f"{field} must be an exact phrase from its text")
    start = text.lower().index(cleaned.lower())
    return text[start:start + len(cleaned)]


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    return float(value)


def _validate_label(value: Any, field: str, *, max_length: int = 26, required: bool = False) -> str | None:
    if value is None or value == "":
        if required:
            raise ValueError(f"{field} is required")
        return None
    return _clean_ascii(value, field, max_length=max_length)


def validate_scene(raw: Any, index: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"scenes[{index}] must be an object")
    prefix = f"scenes[{index}]."
    kind = raw.get("kind")
    if kind not in SCENE_KINDS:
        raise ValueError(f"{prefix}kind must be one of: {', '.join(SCENE_KINDS)}")
    duration = _number(raw.get("duration"), f"{prefix}duration")
    if not 5.0 <= duration <= 12.0:
        raise ValueError(f"{prefix}duration must be between 5 and 12 seconds")

    headline = _clean_ascii(raw.get("headline"), f"{prefix}headline", max_length=88)
    headline_accent = _resolve_accent(headline, raw.get("headline_accent"), f"{prefix}headline_accent")
    caption = _clean_ascii(raw.get("caption"), f"{prefix}caption", max_length=108)
    caption_accent = _resolve_accent(caption, raw.get("caption_accent"), f"{prefix}caption_accent")

    scene: dict[str, Any] = {
        "kind": kind,
        "duration": duration,
        "headline": headline,
        "headline_accent": headline_accent,
        "caption": caption,
        "caption_accent": caption_accent,
    }

    caption_alt_raw = raw.get("caption_alt")
    if caption_alt_raw is not None:
        caption_alt = _clean_ascii(caption_alt_raw, f"{prefix}caption_alt", max_length=108)
        scene["caption_alt"] = caption_alt
        scene["caption_alt_accent"] = _resolve_accent(
            caption_alt,
            raw.get("caption_alt_accent", caption_alt.split()[0]),
            f"{prefix}caption_alt_accent",
        )
        switch = raw.get("caption_switch", 0.55)
        switch_value = _number(switch, f"{prefix}caption_switch")
        if not 0.25 <= switch_value <= 0.8:
            raise ValueError(f"{prefix}caption_switch must be between 0.25 and 0.8")
        scene["caption_switch"] = switch_value

    accent_color = raw.get("accent_color")
    if accent_color is not None:
        if accent_color not in ACCENT_COLORS:
            raise ValueError(f"{prefix}accent_color must be one of: {', '.join(ACCENT_COLORS)}")
        scene["accent_color"] = accent_color

    if kind == "split_race":
        variant = raw.get("variant", "painters")
        if variant not in SPLIT_VARIANTS:
            raise ValueError(f"{prefix}variant must be one of: {', '.join(SPLIT_VARIANTS)}")
        scene["variant"] = variant
        scene["left_label"] = _validate_label(raw.get("left_label"), f"{prefix}left_label", required=True)
        scene["right_label"] = _validate_label(raw.get("right_label"), f"{prefix}right_label", required=True)
        left_counter = _validate_label(raw.get("left_counter"), f"{prefix}left_counter", max_length=10)
        right_counter = _validate_label(raw.get("right_counter"), f"{prefix}right_counter", max_length=10)
        if variant == "painters":
            scene["left_counter"] = left_counter or "#1"
            scene["right_counter"] = right_counter or "#20"
        elif left_counter:
            scene["left_counter"] = left_counter
        if variant == "pullups" and right_counter:
            scene["right_counter"] = right_counter

    elif kind == "staircase":
        labels = raw.get("step_labels")
        if not isinstance(labels, list) or not 3 <= len(labels) <= 5:
            raise ValueError(f"{prefix}step_labels must contain 3 to 5 short labels")
        cleaned_labels = []
        for label_index, label in enumerate(labels):
            cleaned = _clean_ascii(label, f"{prefix}step_labels[{label_index}]", max_length=16)
            if len(cleaned.split()) > 3:
                raise ValueError(f"{prefix}step_labels entries must be at most 3 words")
            cleaned_labels.append(cleaned)
        scene["step_labels"] = cleaned_labels

    elif kind == "wall":
        scene["obstacle_label"] = _validate_label(
            raw.get("obstacle_label"), f"{prefix}obstacle_label", max_length=36, required=True
        )
        scene["goal_label"] = _validate_label(
            raw.get("goal_label"), f"{prefix}goal_label", max_length=36, required=True
        )

    elif kind == "mirror":
        scene["mirror_label"] = _validate_label(
            raw.get("mirror_label"), f"{prefix}mirror_label", max_length=28, required=True
        )

    elif kind == "seed_tree":
        scene["seen_label"] = _validate_label(
            raw.get("seen_label", "WHAT PEOPLE SEE"), f"{prefix}seen_label", max_length=30
        )
        scene["unseen_label"] = _validate_label(
            raw.get("unseen_label", "WHAT PEOPLE DON'T SEE"), f"{prefix}unseen_label", max_length=30
        )

    elif kind == "climb":
        scene["slip_label"] = _validate_label(
            raw.get("slip_label", "AGAIN"), f"{prefix}slip_label", max_length=22
        )

    elif kind == "comfort_zone":
        scene["comfort_label"] = _validate_label(
            raw.get("comfort_label"), f"{prefix}comfort_label", max_length=26, required=True
        )
        scene["risk_label"] = _validate_label(
            raw.get("risk_label"), f"{prefix}risk_label", max_length=26, required=True
        )
        scene["plant_label"] = _validate_label(
            raw.get("plant_label"), f"{prefix}plant_label", max_length=26
        )

    elif kind == "compound":
        scene["curve_label"] = _validate_label(
            raw.get("curve_label"), f"{prefix}curve_label", max_length=32, required=True
        )
        scene["result_label"] = _validate_label(
            raw.get("result_label"), f"{prefix}result_label", max_length=12, required=True
        )

    elif kind == "mindset":
        scene["before_text"] = _validate_label(
            raw.get("before_text"), f"{prefix}before_text", max_length=32, required=True
        )
        scene["after_text"] = _validate_label(
            raw.get("after_text"), f"{prefix}after_text", max_length=32, required=True
        )

    return scene


def validate_storyboard(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("Storyboard must be a JSON object")
    title = _clean_ascii(raw.get("title"), "title", max_length=70)
    theme = _clean_ascii(raw.get("theme"), "theme", max_length=50)

    raw_scenes = raw.get("scenes")
    if not isinstance(raw_scenes, list) or not 3 <= len(raw_scenes) <= 6:
        raise ValueError("scenes must contain 3 to 6 animated scenes")
    scenes = [validate_scene(scene, index) for index, scene in enumerate(raw_scenes)]
    total_duration = sum(scene["duration"] for scene in scenes)
    if not MIN_VIDEO_SECONDS <= total_duration <= MAX_VIDEO_SECONDS:
        raise ValueError(
            f"Total duration must be {MIN_VIDEO_SECONDS:.0f}-{MAX_VIDEO_SECONDS:.0f} seconds, "
            f"got {total_duration:.1f}"
        )
    return {
        "title": title,
        "theme": theme,
        "scenes": scenes,
    }


def build_props(storyboard: dict[str, Any], episode: int, *, width: int = 1080, height: int = 1920) -> dict[str, Any]:
    storyboard = validate_storyboard(storyboard)
    total_duration = sum(scene["duration"] for scene in storyboard["scenes"])
    total_frames = int(round(total_duration * VIDEO_FPS))
    props_scenes: list[dict[str, Any]] = []
    elapsed = 0.0
    previous_end = 0
    for scene in storyboard["scenes"]:
        elapsed += scene["duration"]
        end_frame = int(round(elapsed * VIDEO_FPS))
        end_frame = max(end_frame, previous_end + 1)
        item = deepcopy(scene)
        item["startFrame"] = previous_end
        item["endFrame"] = end_frame
        item["frames"] = end_frame - previous_end
        props_scenes.append(item)
        previous_end = end_frame
    total_frames = previous_end
    props = {
        "width": width,
        "height": height,
        "fps": VIDEO_FPS,
        "durationInFrames": total_frames,
        "episode": episode,
        "title": storyboard["title"],
        "theme": storyboard["theme"],
        "scenes": props_scenes,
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
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("props.scenes must not be empty")
    cursor = 0
    for scene in scenes:
        if scene.get("startFrame") != cursor:
            raise ValueError("Scene frames must be contiguous")
        if not isinstance(scene.get("frames"), int) or scene["frames"] <= 0:
            raise ValueError("Every scene must have positive frames")
        if scene.get("endFrame") != cursor + scene["frames"]:
            raise ValueError("Scene endFrame does not match its frames")
        cursor = scene["endFrame"]
    if cursor != frames:
        raise ValueError("Scene frames must add up to durationInFrames")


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


_SCENE_FIELD_GUIDE = """
Scene kinds and their required fields (include all common fields plus the listed fields):
- Common fields: kind, duration (5-12 seconds), headline (<=80 chars), headline_accent, caption (<=100 chars), caption_accent,
  optional caption_alt (<=100 chars), caption_alt_accent, caption_switch (0.25-0.8).
- split_race: variant ("painters" or "pullups"), left_label, right_label, optional left_counter, right_counter.
- staircase: step_labels (3-5 short labels, each <=16 chars).
- wall: obstacle_label, goal_label.
- mirror: mirror_label.
- seed_tree: optional seen_label, unseen_label.
- climb: optional slip_label.
- comfort_zone: comfort_label, risk_label, optional plant_label.
- compound: curve_label, result_label.
- mindset: before_text, after_text.
Every *_accent field must be an exact phrase copied from its matching headline/caption text.
"""


def _build_gemini_prompt(concept: dict[str, Any], feedback: str = "") -> str:
    theme = theme_name(concept["theme_id"])
    return f"""Create one original vertical motivational animation storyboard for a music-only YouTube Short (no voiceover).
Theme: {theme}
Creative angle: {concept['title']}

Visual style: pure black background, white flat stick-figure characters, simple bold geometric props, one bright accent color (yellow), bold uppercase kinetic captions, clean hard scene cuts like a "simply animated" motivational short.
Format: 4 or 5 scenes, each 7-10 seconds, total 30-42 seconds.
Use 3 to 5 different scene kinds across the video so the visuals stay varied. Tell a clear mini-story with a strong hook, tension and payoff.
Text rules: ASCII English only; uppercase-punchy, short, human, specific; no emojis, no hashtags, no voiceover/SFX mentions.
{_SCENE_FIELD_GUIDE}
Return ONLY valid JSON with keys: title (<=65 chars), theme (exactly "{theme}"), scenes (array).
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
            if storyboard["title"].lower() != concept["title"].lower():
                # A fresh Gemini angle may keep or vary the title; accept any title but fix theme label.
                pass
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
    lines: list[str] = []
    for scene in storyboard["scenes"]:
        lines.append(scene["caption"])
        if scene.get("caption_alt"):
            lines.append(scene["caption_alt"])
    return lines


def build_youtube_metadata(storyboard: dict[str, Any], video_index: int) -> dict[str, Any]:
    theme = storyboard["theme"]
    title = f"{storyboard['title']} | {theme} #shorts"[:100]
    lessons = collect_captions(storyboard)
    description_lines = [
        storyboard["title"],
        "",
        f"Theme: {theme}",
        "",
        "Lessons in this short:",
        *[f"- {line}" for line in lessons[:8]],
        "",
        "Music only. No voiceover. Animated human-concept motivation.",
        "#Shorts #Motivation #Discipline #Mindset #Consistency #Growth",
    ]
    description = "\n".join(description_lines)[:5000]
    tags_by_theme = {
        "Action vs Perfectionism": ["motivation", "perfectionism", "action", "start before ready", "mindset", "shorts"],
        "Discipline vs Motivation": ["discipline", "motivation", "routine", "habits", "consistency", "shorts"],
        "Compounding & Invisible Work": ["compounding", "habits", "invisible work", "patience", "growth", "shorts"],
        "Mindset & Comfort Zone": ["mindset", "comfort zone", "fear", "confidence", "self belief", "shorts"],
    }
    tags = tags_by_theme.get(theme, ["motivation", "mindset", "discipline", "shorts"])
    return {"title": title, "description": description, "tags": tags}


def describe_library() -> str:
    return f"{len(CONCEPTS)} curated concepts across {len(THEMES)} themes"
