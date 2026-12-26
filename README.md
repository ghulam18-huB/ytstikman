# ytstikman

Autonomous generator and publisher for **music-only stick-figure motivation Shorts** built around four human-concept themes:

- **Action vs Perfectionism** — starting before you feel ready and finishing instead of overthinking.
- **Discipline vs Motivation** — routine, repetition, and obsession beating mood and hype.
- **Compounding & Invisible Work** — the roots and daily reps people never see, and the results that arrive with time.
- **Mindset & Comfort Zone** — facing fear, taking risk, and acting like the person you are becoming.

Every video uses a pure black background, white solid stick figures, one bright accent color per scene (yellow, red, blue, or green), flat geometric props, large uppercase kinetic headlines, and fast hard cuts between four animated scenes. There is **no voiceover and no sound effects**: the MP4 contains only a rotated background music track. Outputs are validated as 1080×1920, 30 fps, H.264 video with stereo AAC audio, 25–50 seconds long (typically 36 seconds), and are rendered with Remotion.

## Concept library

`concepts.py` ships **24 curated concepts** across the four themes (six per theme), rotated one video per run. Each concept defines a title, four scenes, accents, and tight on-screen copy. The built-in library is complete on its own, so the pipeline works with no API keys at all.

The nine reusable SVG scene templates in `remotion/src/scenes.tsx` are:

| Scene kind | Visual |
| --- | --- |
| `split_race` | Two stick figures racing side by side (`painters` or `pullups` variant) with counters |
| `staircase` | Figure climbing labeled steps toward a flag |
| `wall` | Figure pushing through a labeled obstacle toward a goal |
| `mirror` | Figure facing a stronger reflection |
| `seed_tree` | Tree, roots, and soil cross-section showing seen vs unseen work |
| `climb` | Figure climbing ledges, slipping, and getting back up |
| `comfort_zone` | Figure leaving a comfort-zone chair for a risk/growth platform |
| `compound` | Rising exponential curve with compounding daily reps |
| `mindset` | Figure replacing a limiting speech bubble with a stronger one |

`storyboard.validate_storyboard()` validates every storyboard (ASCII English text, exact accent phrases, required per-kind labels, 3–6 scenes of 5–12 seconds each, 25–50 seconds total) before anything is rendered.

## Pipeline

1. `creator.py` reads `series-state.json` (one-based `next_video` index) and picks a concept with `concept_for_index()`.
2. `storyboard.load_storyboard()` uses Gemini when `GEMINI_API_KEY` is configured and `--content-source` is `auto`/`gemini`, validates the JSON response, and retries with feedback on invalid output. If Gemini is unavailable or returns an error, the run falls back to the deterministic built-in concept (`library_fallback`). Dry-run previews default to the built-in library.
3. `storyboard.build_props()` converts the validated storyboard into frame-accurate Remotion props at 30 fps, and `storyboard.build_youtube_metadata()` produces the YouTube title, description, and tags.
4. `render.render_video()` selects a background track from `music/` (rotating by video index, or pinned by `MUSIC_TRACK` / `--music-track`), calls `audio_synth.build_soundtrack()` with `beats=[]`, `voice_segments=[]`, `sfx_gain=0`, and `duck_music=False` to build a music-only WAV, renders the Remotion composition `MotivationVideo`, and muxes the final H.264/AAC MP4 with ffmpeg plus loudness normalization. A thumbnail is extracted at about 30% of the duration, and `inspect_video()` checks resolution, frame rate, codecs, stereo audio, duration, and non-silence.
5. In publish mode, `youtube_upload.py` refreshes the OAuth token preflight, uploads the video and custom thumbnail, and advances `series-state.json` only after YouTube confirms the upload. If `NTFY_TOPIC` is configured, an ntfy notification reports upload success or failure.

Generated files per run live under `output/videos/video-XXX-YYYY-MM-DD/`:

- `video.mp4`
- `thumbnail.png`
- `storyboard.json`
- `props.json`
- `audio/soundtrack.wav` and `audio/audio-info.json`
- `manifest.json` (concept, source, audio mode, validation metrics, and YouTube metadata)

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

**Gemini (optional):** set `GEMINI_API_KEY` from Google AI Studio to let Gemini create fresh storyboards for the selected concept. `GEMINI_TEXT_MODEL` defaults to `gemini-3.5-flash-lite`. Leave the key empty to use the built-in concepts. Do not commit `.env`.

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

Configure these repository Actions secrets (all optional unless publishing to YouTube without falling back to the library):

- `GEMINI_API_KEY` (optional — fresh storyboards via Gemini; empty uses built-ins)
- `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` (required for publishing)
- `YOUTUBE_PRIVACY_STATUS` (optional; scheduled uploads default to `private`)
- `NTFY_SERVER`, `NTFY_TOPIC`, `NTFY_TOKEN` (optional ntfy upload notifications)

Optional repository variables: `GEMINI_TEXT_MODEL` (defaults to `gemini-3.5-flash-lite`) and `MUSIC_TRACK` (exact file name in `music/` to pin a track).

### First deployment after a push

1. Push to `main` and let **Publish motivation container** finish so the GHCR `latest` image exists.
2. Run **Daily stickman motivation short** manually with `publish=false` to verify the preview render.
3. Configure the YouTube and ntfy secrets, then allow the daily schedule or run manually with `publish=true`.

## ntfy notifications

When `NTFY_TOPIC` is set, only upload result notifications are sent:

1. **Video Uploaded - #N** — sent after YouTube confirms the upload and state advances; includes title, theme, duration, privacy, next video index, and a click-through link.
2. **Video Not Uploaded - #N** — sent on generation, render, or upload failure with error details and high priority.

`NTFY_SERVER` defaults to `https://ntfy.sh`; set `NTFY_TOKEN` only if the topic requires authentication.

## Music

`music/` contains 13 bundled 55-second background clips trimmed from the reference-style soundtrack and rotated per video index. `MUSIC_TRACK` / `--music-track` pins one track; `series-state.json` keeps the rotation moving across runs. `audio_synth.py` can also synthesize a royalty-free fallback bed if no track file is available. Videos never include speech or generated sound effects. Keep credentials, `.env`, OAuth client JSON, `node_modules`, and rendered outputs out of version control.
