# ytstikman

Autonomous generator and publisher for **single continuous side-by-side stick-figure motivation Shorts** built around four human-concept themes:

- **Action vs Perfectionism** — rapid messy prototypes vs endless polishing until breakthrough.
- **Discipline vs Motivation** — relentless climbs and daily reps vs waiting for hype.
- **Compounding & Invisible Work** — stacking small iterations until altitude dwarfs hesitation.
- **Mindset & Comfort Zone** — stepping across risk while overthinking measures from shore.

Every video plays out in **one continuous side-by-side animated world** (no multi-scene hard cuts, no top/bottom headline or caption blocks, and no watermark). Each video features an atmospheric night sky, glowing Moon, distant city skyline, spotlight beams, hazard-striped launchpads, a glossy reflective floor, blank-head silhouette stickmen, dynamic camera tracking/shake, floating character labels, prop badges/countdowns, and a rotated background music track layered with frame-synced action SFX. Outputs are validated as 1080×1920, 30 fps, H.264 video with stereo AAC audio, 25–50 seconds long (typically 36 seconds), and are rendered with Remotion.

## Concept library

`concepts.py` ships **24 curated continuous-story concepts** across the four themes (six per theme), rotated one video per run starting with **Action Taker vs Perfectionist**. Each concept specifies one continuous scene (`scenes` length = 1) using one of four shared-aesthetic visual metaphor worlds in `remotion/src/worlds/`:

| World kind | Visual metaphor |
| --- | --- |
| `rocket_launchpad` | Action Taker iterates through 7 progressive rockets (crashes, riding, parachute eject, colossal multi-stage countdown launch to the Moon) while Perfectionist tweaks one giant grounded rocket |
| `tower_skyline` | Builder stacks progressive blocks through collapses until an illuminated skyscraper pierces the clouds while Perfectionist polishes stone `#1` |
| `bridge_canyon` | Doer lays progressive spans across a moonlit chasm until completing a glowing bridge to the summit while Overthinker measures the blueprint |
| `mountain_ascent` | Climber scales steep cliff ledges through slips and rope/parachute rescues to plant the summit flag while Fixed Mindset stays at base camp |

`storyboard.validate_storyboard()` enforces the single continuous format (ASCII English labels, exactly 1 continuous scene of 25–50 seconds, 5–8 attempts ending in `breakthrough`, 2–4 countdown labels) before anything is rendered.

## Pipeline

1. `creator.py` reads `series-state.json` (one-based `next_video` index) and picks a concept with `concept_for_index()`.
2. `storyboard.load_storyboard()` uses Gemini when `GEMINI_API_KEY` is configured and `--content-source` is `auto`/`gemini`, validates the single-scene JSON response, and retries with feedback on invalid output. If Gemini is unavailable or returns an error, the run falls back to the deterministic built-in concept (`library_fallback`). Dry-run previews default to the built-in library.
3. `storyboard.build_props()` computes exact per-attempt animation frames (`timeline`) and frame-locked SFX cues (`beats`: `pop`, `tick`, `riser`, `launch`, `whoosh`, `impact`), and `storyboard.build_youtube_metadata()` produces the YouTube title, description, and tags.
4. `render.render_video()` selects a background track from `music/` (rotating by video index, or pinned by `MUSIC_TRACK` / `--music-track`), mixes music + frame-locked SFX via `audio_synth.build_soundtrack()`, renders the Remotion composition `MotivationVideo`, and muxes the final H.264/AAC MP4 with ffmpeg plus loudness normalization. A thumbnail is extracted at 80% of the duration, and `inspect_video()` checks resolution, frame rate, codecs, stereo audio, duration, and non-silence.
5. In publish mode, `youtube_upload.py` refreshes the OAuth token preflight, uploads the video and custom thumbnail, and advances `series-state.json` only after YouTube confirms the upload. If `NTFY_TOPIC` is configured, an ntfy notification reports upload success or failure.

Generated files per run live under `output/videos/video-XXX-YYYY-MM-DD/`:

- `video.mp4`
- `thumbnail.png`
- `storyboard.json`
- `props.json`
- `audio/soundtrack.wav` and `audio/audio-info.json`
- `manifest.json` (concept, `video_type`, metaphor, source, audio mode, SFX count, validation metrics, and YouTube metadata)

## Local setup

Python 3.10+ and Node.js 22 are required. Python dependencies are `google-genai`, Google API client/auth libraries, Pillow, imageio-ffmpeg, and python-dotenv; system `ffmpeg` is used when available. Remotion 4.0.250 and React 18.3.1 are pinned in `remotion/package.json` / `package-lock.json`, and Inter / JetBrains Mono fonts are bundled locally under `remotion/public/fonts/`.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cd remotion
npm ci
npx remotion browser ensure
cd ..
cp .env.example .env
```

Run the unit tests and render a preview (no API calls, no upload):

```sh
python -m unittest discover -s tests -v
python creator.py --dry-run
```

Useful options:

```sh
# Render a preview from the deterministic built-in library
python creator.py --dry-run --content-source library

# Generate three previews restricted to one theme (action, discipline, compounding, mindset)
python creator.py --dry-run --count 3 --theme compounding

# Pin a specific background track from music/
python creator.py --dry-run --music-track "Aura Farming (Slowed)(MP3_320K).mp3"

# Publish through YouTube
python creator.py
```

The Docker image installs Node.js 22, Python dependencies, ffmpeg, Chromium libraries, and the Remotion-managed browser. If the Remotion browser download fails during the Docker build, the Dockerfile falls back to system Chromium and sets `REMOTION_SYSTEM_CHROMIUM_MARKER`, which `render.py` detects automatically.

## API setup

**Gemini (optional):** set `GEMINI_API_KEY` from Google AI Studio to let Gemini create fresh single-continuous-scene storyboards for the selected concept. `GEMINI_TEXT_MODEL` defaults to `gemini-3.5-flash-lite`. Leave the key empty to use the built-in concepts. Do not commit `.env`.

**YouTube:** enable YouTube Data API v3 in a Google Cloud project, configure an OAuth consent screen, and create a Desktop OAuth client. Download the client JSON locally and run:

```sh
python youtube_oauth.py /path/to/client_secret.json
```

Complete the consent flow in a browser; the script writes `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN` to the ignored `.env` without printing them. For headless shells, `python youtube_oauth.py --manual /path/to/client_secret.json` prints the authorization URL and prompts for the localhost redirect URL. Upload privacy comes from `YOUTUBE_PRIVACY_STATUS` (`public`, `private`, or `unlisted`; the example env and scheduled workflow default to `private`). A successful upload advances `series-state.json`.

## GitHub Actions

Three workflows are included:

- **Tests** (`.github/workflows/tests.yml`) runs `python -m unittest discover -s tests -v` on pushes and pull requests to `main`.
- **Publish motivation container** (`.github/workflows/publish-container.yml`) builds and pushes `ghcr.io/ghulam18-hub/<repo-name>:latest` whenever the Dockerfile, Python modules, music, or `remotion/**` change on `main`.
- **Daily stickman motivation short** (`.github/workflows/daily-motivation.yml`) runs daily at 15:00 UTC (8:00 PM Pakistan time) inside the published container. Scheduled runs publish; manual runs default to preview-only unless `publish` is selected. It runs tests, syncs `remotion/src` and `remotion/public` into `/app/remotion`, runs `creator.py`, uploads `output/videos/` as a 14-day artifact, and commits the updated `series-state.json` after confirmed uploads.

## Music & SFX

`music/` contains 13 bundled 55-second background clips rotated per video index. `MUSIC_TRACK` / `--music-track` pins one track; `series-state.json` keeps the rotation moving across runs. `audio_synth.py` also synthesizes a royalty-free fallback bed if no track file is available, and mixes frame-locked SFX (`tick`, `riser`, `launch`, `whoosh`, `impact`, `pop`) synchronized with each continuous story's timeline. Videos never include speech/voiceover. Keep credentials, `.env`, OAuth client JSON, `node_modules`, and rendered outputs out of version control.
