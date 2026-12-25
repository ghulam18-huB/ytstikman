import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from audio_synth import SFX_TYPES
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
        "lesson_summary": concept["lesson_summary"],
        "scenes": concept["scenes"],
    }


class ConceptLibraryTests(unittest.TestCase):
    def test_library_uses_single_continuous_type_across_all_four_themes(self):
        self.assertEqual(len(THEMES), 4)
        self.assertEqual([theme["id"] for theme in THEMES], ["action", "discipline", "compounding", "mindset"])
        self.assertEqual(len(CONCEPTS), 24)
        self.assertEqual(len({concept["id"] for concept in CONCEPTS}), 24)
        self.assertEqual(CONCEPTS[0]["id"], "action-taker-vs-perfectionist")
        self.assertEqual(CONCEPTS[0]["scenes"][0]["kind"], "rocket_launchpad")

        theme_counts = {theme["id"]: 0 for theme in THEMES}
        seen_kinds = set()
        for index, concept in enumerate(CONCEPTS, 1):
            theme_counts[concept["theme_id"]] += 1
            storyboard = validate_storyboard(raw_storyboard(index - 1))
            self.assertEqual(storyboard["title"], concept["title"])
            self.assertEqual(len(storyboard["scenes"]), 1)
            scene = storyboard["scenes"][0]
            seen_kinds.add(scene["kind"])
            self.assertGreaterEqual(scene["duration"], MIN_VIDEO_SECONDS)
            self.assertLessEqual(scene["duration"], MAX_VIDEO_SECONDS)
            self.assertGreaterEqual(len(scene["attempts"]), 5)
            self.assertEqual(scene["attempts"][-1]["outcome"], "breakthrough")
        self.assertEqual(theme_counts, {"action": 6, "discipline": 6, "compounding": 6, "mindset": 6})
        self.assertEqual(seen_kinds, set(SCENE_KINDS))
        self.assertIn("24 curated continuous-story concepts across 4 themes", describe_library())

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
        raw["title"] = "  Action   Taker vs Perfectionist  "
        raw["scenes"][0]["left_label"] = "  ACTION   TAKER  "
        result = validate_storyboard(raw)
        self.assertEqual(result["title"], "Action Taker vs Perfectionist")
        self.assertEqual(len(result["scenes"]), 1)
        self.assertEqual(result["scenes"][0]["left_label"], "ACTION TAKER")
        self.assertEqual(result["scenes"][0]["right_label"], "PERFECTIONIST")
        self.assertEqual(len(result["scenes"][0]["attempts"]), 7)

    def test_rejects_multi_scene_and_invalid_fields(self):
        raw = raw_storyboard(0)
        raw["scenes"].append(copy.deepcopy(raw["scenes"][0]))
        with self.assertRaisesRegex(ValueError, "exactly 1 scene"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["title"] = "Caf\u00e9 mindset"
        with self.assertRaisesRegex(ValueError, "ASCII"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["duration"] = 18
        with self.assertRaisesRegex(ValueError, "between 25 and 50"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["kind"] = "split_race"
        with self.assertRaisesRegex(ValueError, "kind must be one of"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        del raw["scenes"][0]["left_label"]
        with self.assertRaisesRegex(ValueError, "left_label is required"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["sky_mood"] = "neon"
        with self.assertRaisesRegex(ValueError, "sky_mood must be one of"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["accent_color"] = "purple"
        with self.assertRaisesRegex(ValueError, "accent_color must be one of"):
            validate_storyboard(raw)

    def test_rejects_invalid_attempt_sequences(self):
        raw = raw_storyboard(0)
        raw["scenes"][0]["attempts"] = raw["scenes"][0]["attempts"][:3]
        with self.assertRaisesRegex(ValueError, "5 to 8 attempts"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["attempts"][-1]["outcome"] = "crash_mid"
        with self.assertRaisesRegex(ValueError, "final attempt must be 'breakthrough'"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["attempts"][0]["outcome"] = "breakthrough"
        with self.assertRaisesRegex(ValueError, "only be 'breakthrough' on the final attempt"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["attempts"][0]["scale"] = 3.5
        with self.assertRaisesRegex(ValueError, "between 0.25 and 1.6"):
            validate_storyboard(raw)

        raw = raw_storyboard(0)
        raw["scenes"][0]["countdown_labels"] = ["ONLY_ONE"]
        with self.assertRaisesRegex(ValueError, "2 to 4"):
            validate_storyboard(raw)


class RemotionPropsTests(unittest.TestCase):
    def test_build_props_builds_single_continuous_timeline_and_sfx_beats(self):
        storyboard = validate_storyboard(raw_storyboard(0))
        props = build_props(storyboard, 7)
        self.assertEqual((props["width"], props["height"], props["fps"]), (1080, 1920, 30))
        self.assertEqual(props["episode"], 7)
        self.assertEqual(props["videoType"], "single_continuous")
        self.assertEqual(len(props["scenes"]), 1)

        scene = props["scenes"][0]
        self.assertEqual(scene["startFrame"], 0)
        self.assertEqual(scene["frames"], props["durationInFrames"])
        self.assertEqual(scene["endFrame"], props["durationInFrames"])
        self.assertEqual(props["durationInFrames"], 36 * 30)

        timeline = scene["timeline"]
        self.assertEqual(len(timeline["attempts"]), 7)
        cursor = 0
        for item in timeline["attempts"]:
            self.assertEqual(item["startFrame"], cursor)
            self.assertLess(item["startFrame"], item["buildEndFrame"])
            self.assertLess(item["buildEndFrame"], item["launchFrame"])
            self.assertLess(item["launchFrame"], item["eventFrame"])
            self.assertLessEqual(item["eventFrame"], item["endFrame"])
            cursor = item["endFrame"]
        self.assertEqual(cursor, props["durationInFrames"])
        self.assertEqual(len(timeline["countdownFrames"]), 4)

        beats = props["beats"]
        self.assertGreaterEqual(len(beats), 10)
        sfx_used = {beat["sfx"] for beat in beats}
        self.assertTrue(sfx_used.issubset(set(SFX_TYPES)))
        self.assertIn("launch", sfx_used)
        self.assertIn("impact", sfx_used)
        self.assertIn("tick", sfx_used)
        self.assertIn("riser", sfx_used)

        validate_props(props)

        bad = copy.deepcopy(props)
        bad["durationInFrames"] += 1
        with self.assertRaisesRegex(ValueError, "must equal durationInFrames"):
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

    def test_youtube_metadata_uses_contrast_labels_and_summary(self):
        storyboard = validate_storyboard(raw_storyboard(0))
        captions = collect_captions(storyboard)
        self.assertEqual(len(captions), 2)
        self.assertIn("ACTION TAKER vs PERFECTIONIST", captions[1])

        metadata = build_youtube_metadata(storyboard, 1)
        self.assertLessEqual(len(metadata["title"]), 100)
        self.assertIn("Action vs Perfectionism", metadata["title"])
        self.assertIn("#shorts", metadata["title"])
        self.assertIn("Contrast: ACTION TAKER vs PERFECTIONIST", metadata["description"])
        self.assertIn("Music & sound effects.", metadata["description"])
        self.assertIn("perfectionism", metadata["tags"])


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
