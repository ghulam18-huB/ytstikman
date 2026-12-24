import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from concepts import (
    CONCEPTS,
    SCENE_KINDS,
    THEMES,
    concept_for_index,
    theme_name,
)
from storyboard import (
    MAX_VIDEO_SECONDS,
    MIN_VIDEO_SECONDS,
    advance_state,
    build_props,
    build_youtube_metadata,
    collect_captions,
    describe_library,
    generate_gemini_storyboard,
    load_storyboard,
    read_next_video,
    validate_props,
    validate_storyboard,
)


def raw_storyboard(concept_index: int = 0) -> dict:
    concept = copy.deepcopy(CONCEPTS[concept_index])
    return {
        "title": concept["title"],
        "theme": theme_name(concept["theme_id"]),
        "scenes": concept["scenes"],
    }


class ConceptLibraryTests(unittest.TestCase):
    def test_library_covers_all_four_themes_and_every_scene_kind(self):
        self.assertEqual(len(THEMES), 4)
        self.assertEqual([theme["id"] for theme in THEMES], ["action", "discipline", "compounding", "mindset"])
        self.assertEqual(len(CONCEPTS), 24)
        self.assertEqual(len({concept["id"] for concept in CONCEPTS}), 24)
        theme_counts = {theme["id"]: 0 for theme in THEMES}
        seen_kinds = set()
        seen_variants = set()
        for index, concept in enumerate(CONCEPTS, 1):
            theme_counts[concept["theme_id"]] += 1
            storyboard = validate_storyboard(raw_storyboard(index - 1))
            self.assertEqual(storyboard["title"], concept["title"])
            self.assertEqual(len(storyboard["scenes"]), 4)
            duration = sum(scene["duration"] for scene in storyboard["scenes"])
            self.assertGreaterEqual(duration, MIN_VIDEO_SECONDS)
            self.assertLessEqual(duration, MAX_VIDEO_SECONDS)
            for scene in storyboard["scenes"]:
                seen_kinds.add(scene["kind"])
                if scene["kind"] == "split_race":
                    seen_variants.add(scene["variant"])
                self.assertIn(scene["headline_accent"].lower(), scene["headline"].lower())
                self.assertIn(scene["caption_accent"].lower(), scene["caption"].lower())
        self.assertEqual(theme_counts, {"action": 6, "discipline": 6, "compounding": 6, "mindset": 6})
        self.assertEqual(seen_kinds, set(SCENE_KINDS))
        self.assertEqual(seen_variants, {"painters", "pullups"})
        self.assertIn("24 curated concepts across 4 themes", describe_library())

    def test_concept_for_index_rotates_filters_and_returns_copies(self):
        first = concept_for_index(1)
        self.assertEqual(first["id"], CONCEPTS[0]["id"])
        wrapped = concept_for_index(len(CONCEPTS) + 1)
        self.assertEqual(wrapped["id"], CONCEPTS[0]["id"])
        wrapped["title"] = "MUTATED"
        self.assertNotEqual(CONCEPTS[0]["title"], "MUTATED")

        for theme in THEMES:
            picks = [concept_for_index(index, theme["id"]) for index in range(1, 8)]
            self.assertEqual(len({pick["id"] for pick in picks[:6]}), 6)
            self.assertTrue(all(pick["theme_id"] == theme["id"] for pick in picks))
            self.assertEqual(picks[6]["id"], picks[0]["id"])

        with self.assertRaisesRegex(ValueError, "at least 1"):
            concept_for_index(0)
        with self.assertRaisesRegex(ValueError, "Unknown theme"):
            concept_for_index(1, "unknown")


class StoryboardValidationTests(unittest.TestCase):
    def test_valid_storyboard_is_normalized(self):
        raw = raw_storyboard(0)
        raw["title"] = "  Dream   Big. Act Small.  "
        result = validate_storyboard(raw)
        self.assertEqual(result["title"], "Dream Big. Act Small.")
        self.assertEqual(len(result["scenes"]), 4)
        self.assertEqual(result["scenes"][0]["variant"], "painters")
        self.assertEqual(result["scenes"][2]["step_labels"], ["ROUGH", "DONE", "BETTER", "AGAIN"])

    def test_rejects_bad_accent_ascii_and_durations(self):
        raw = raw_storyboard(0)
        raw["scenes"][0]["headline_accent"] = "NOT IN HEADLINE"
        with self.assertRaisesRegex(ValueError, "exact phrase"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["headline"] = "ONE WAITED FOR PERFECT. ONE JUST STARTED!"
        raw["scenes"][0]["headline_accent"] = "PERFECT"
        raw["title"] = "Caf\u00e9 mindset"
        with self.assertRaisesRegex(ValueError, "ASCII"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        for scene in raw["scenes"]:
            scene["duration"] = 5
        with self.assertRaisesRegex(ValueError, "Total duration"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["duration"] = 4
        with self.assertRaisesRegex(ValueError, "between 5 and 12"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"] = raw["scenes"][:2]
        with self.assertRaisesRegex(ValueError, "3 to 6 animated scenes"):
            validate_storyboard(raw)

    def test_rejects_bad_kind_and_missing_scene_fields(self):
        raw = raw_storyboard(0)
        raw["scenes"][0]["kind"] = "explosion"
        with self.assertRaisesRegex(ValueError, "kind must be one of"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        del raw["scenes"][0]["left_label"]
        with self.assertRaisesRegex(ValueError, "left_label is required"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["variant"] = "dance"
        with self.assertRaisesRegex(ValueError, "variant must be one of"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][2]["step_labels"] = ["ONE", "TWO"]
        with self.assertRaisesRegex(ValueError, "3 to 5"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][2]["step_labels"] = ["TOO", "MANY", "WORDS", "IN", "ONE", "LABEL"]
        with self.assertRaisesRegex(ValueError, "3 to 5"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][1]["goal_label"] = None
        with self.assertRaisesRegex(ValueError, "goal_label is required"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][3]["slip_label"] = "X" * 30
        with self.assertRaisesRegex(ValueError, "at most 22"):
            validate_storyboard(raw)

    def test_validates_alternate_caption_and_scene_specific_labels(self):
        raw = raw_storyboard(0)
        raw["scenes"][0]["caption_alt"] = "START SCARED ANYWAY."
        raw["scenes"][0]["caption_alt_accent"] = "SCARED"
        raw["scenes"][0]["caption_switch"] = 0.5
        raw["scenes"][1]["accent_color"] = "red"
        raw["scenes"][1]["caption_alt_accent"] = "START"
        result = validate_storyboard(raw)
        self.assertEqual(result["scenes"][0]["caption_alt_accent"], "SCARED")
        self.assertEqual(result["scenes"][0]["caption_switch"], 0.5)
        self.assertEqual(result["scenes"][1]["accent_color"], "red")

        raw = raw_storyboard(0)
        raw["scenes"][0]["caption_alt"] = "ALT"
        raw["scenes"][0]["caption_alt_accent"] = "MISSING"
        with self.assertRaisesRegex(ValueError, "exact phrase"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["caption_alt"] = "ALT"
        raw["scenes"][0]["caption_alt_accent"] = "ALT"
        raw["scenes"][0]["caption_switch"] = 0.95
        with self.assertRaisesRegex(ValueError, "between 0.25 and 0.8"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["accent_color"] = "purple"
        with self.assertRaisesRegex(ValueError, "accent_color must be one of"):
            validate_storyboard(raw)


class RemotionPropsTests(unittest.TestCase):
    def test_build_props_makes_contiguous_30fps_frames(self):
        storyboard = validate_storyboard(raw_storyboard(0))
        props = build_props(storyboard, 7)
        self.assertEqual((props["width"], props["height"], props["fps"]), (1080, 1920, 30))
        self.assertEqual(props["episode"], 7)
        self.assertEqual(len(props["scenes"]), 4)
        cursor = 0
        for scene in props["scenes"]:
            self.assertEqual(scene["startFrame"], cursor)
            self.assertEqual(scene["frames"], scene["endFrame"] - scene["startFrame"])
            self.assertGreater(scene["frames"], 0)
            self.assertEqual(scene["endFrame"], cursor + scene["frames"])
            cursor = scene["endFrame"]
        self.assertEqual(cursor, props["durationInFrames"])
        self.assertEqual(props["durationInFrames"], 36 * 30)
        validate_props(props)

        bad = copy.deepcopy(props)
        bad["durationInFrames"] += 1
        with self.assertRaisesRegex(ValueError, "add up"):
            validate_props(bad)

        bad = copy.deepcopy(props)
        bad["width"] = 720
        with self.assertRaisesRegex(ValueError, "1080x1920"):
            validate_props(bad)

        bad = copy.deepcopy(props)
        bad["fps"] = 60
        with self.assertRaisesRegex(ValueError, "30 fps"):
            validate_props(bad)


class StateAndMetadataTests(unittest.TestCase):
    def test_state_rotation_round_trip_and_validation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            state = Path(temp_dir) / "series-state.json"
            self.assertEqual(read_next_video(state), 1)
            self.assertEqual(advance_state(state), 2)
            self.assertEqual(json.loads(state.read_text(encoding="utf-8")), {"next_video": 2})
            self.assertEqual(advance_state(state), 3)
            self.assertEqual(read_next_video(state), 3)

            state.write_text("{not json", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "Invalid series state"):
                read_next_video(state)

            for bad_value in (0, -1, True, "2"):
                state.write_text(json.dumps({"next_video": bad_value}), encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "Invalid next_video"):
                    read_next_video(state)

    def test_youtube_metadata_uses_storyboard_lessons_and_theme(self):
        storyboard = validate_storyboard(raw_storyboard(0))
        storyboard["scenes"][0]["caption_alt"] = "START SCARED ANYWAY."
        captions = collect_captions(storyboard)
        self.assertEqual(len(captions), 6)
        self.assertIn("START SCARED ANYWAY.", captions)

        metadata = build_youtube_metadata(storyboard, 1)
        self.assertLessEqual(len(metadata["title"]), 100)
        self.assertIn("Action vs Perfectionism", metadata["title"])
        self.assertIn("#shorts", metadata["title"])
        self.assertIn("Lessons in this short:", metadata["description"])
        self.assertIn("Music only. No voiceover.", metadata["description"])
        self.assertIn(captions[0], metadata["description"])
        self.assertIn("perfectionism", metadata["tags"])

        for concept_index in (6, 12, 18):
            other = validate_storyboard(raw_storyboard(concept_index))
            meta = build_youtube_metadata(other, concept_index + 1)
            self.assertIn(other["theme"], meta["title"])
            self.assertGreaterEqual(len(meta["tags"]), 4)


class GeminiStoryboardTests(unittest.TestCase):
    def test_generate_gemini_storyboard_retries_invalid_json_then_accepts(self):
        raw = raw_storyboard(0)
        responses = ["not-json", json.dumps(raw)]
        calls = []

        class FakeResponse:
            def __init__(self, text):
                self.text = text

        class FakeModels:
            def generate_content(self, **kwargs):
                calls.append(kwargs)
                return FakeResponse(responses[len(calls) - 1])

        class FakeClient:
            def __init__(self, api_key):
                self.api_key = api_key
                self.models = FakeModels()

        concept = CONCEPTS[0]
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("google.genai.Client", FakeClient),
        ):
            storyboard = generate_gemini_storyboard(concept, model="gemini-3.5-flash-lite")

        self.assertEqual(storyboard["theme"], theme_name(concept["theme_id"]))
        self.assertEqual(storyboard["title"], concept["title"])
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["model"], "gemini-3.5-flash-lite")
        self.assertEqual(calls[0]["config"]["response_mime_type"], "application/json")
        self.assertIn("failed validation", calls[1]["contents"])

    def test_generate_gemini_storyboard_fails_after_all_attempts(self):
        calls = []

        class FakeResponse:
            text = "{\"title\": \"x\"}"

        class FakeModels:
            def generate_content(self, **kwargs):
                calls.append(kwargs)
                return FakeResponse()

        class FakeClient:
            def __init__(self, api_key):
                self.models = FakeModels()

        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("google.genai.Client", FakeClient),
        ):
            with self.assertRaisesRegex(ValueError, "failed validation after 2 attempts"):
                generate_gemini_storyboard(CONCEPTS[0], max_attempts=2)
        self.assertEqual(len(calls), 2)

    def test_load_storyboard_uses_library_or_gemini_with_fallback(self):
        concept = CONCEPTS[0]
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            loaded, source = load_storyboard(concept, source="auto")
        self.assertEqual(source, "library")
        self.assertEqual(loaded["title"], concept["title"])

        generated = validate_storyboard(raw_storyboard(0))
        generated["title"] = "GENERATED TITLE"
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("storyboard.generate_gemini_storyboard", return_value=generated) as generator,
        ):
            loaded, source = load_storyboard(concept, source="auto")
        self.assertEqual(source, "gemini")
        self.assertEqual(loaded["title"], "GENERATED TITLE")
        generator.assert_called_once()

        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("storyboard.generate_gemini_storyboard", side_effect=RuntimeError("503 UNAVAILABLE")),
        ):
            loaded, source = load_storyboard(concept, source="auto")
        self.assertEqual(source, "library_fallback")
        self.assertEqual(loaded["title"], concept["title"])
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("storyboard.generate_gemini_storyboard", side_effect=RuntimeError("503 UNAVAILABLE")),
        ):
            with self.assertRaisesRegex(RuntimeError, "503 UNAVAILABLE"):
                load_storyboard(concept, source="gemini")

        with self.assertRaisesRegex(ValueError, "content_source"):
            load_storyboard(concept, source="other")


if __name__ == "__main__":
    unittest.main()
