from __future__ import annotations

import argparse
import math
import random
import shutil
import subprocess
import tempfile
import wave
from array import array
from pathlib import Path
from typing import Any, Iterable

SAMPLE_RATE = 44100
CHANNELS = 2
DEFAULT_BPM = 96.0
DEFAULT_MUSIC_SECONDS = 55.0
DEFAULT_SFX = "none"
SFX_TYPES = ("none", "whoosh", "impact", "pop", "tick", "riser", "launch")
AUDIO_EXTENSIONS = {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".wav"}
SYNTH_MUSIC_FILENAME = "background-bed.wav"
# Keep mastered tracks as background below voiceover and beat-synced action SFX.
MUSIC_GAIN = 0.45
MUSIC_TARGET_RMS_DBFS = -13.0
SFX_GAIN = 0.9
VOICE_GAIN = 1.0
VOICE_DUCKING = 0.4
VOICE_DUCK_RAMP_SECONDS = 0.12

_TWO_PI = 2.0 * math.pi
_TABLE_SIZE = 2048
_SINE_TABLE = tuple(math.sin(_TWO_PI * index / _TABLE_SIZE) for index in range(_TABLE_SIZE))


def _mix_mono(
    left: array,
    right: array,
    start_index: int,
    samples: Iterable[float],
    gain: float = 1.0,
    pan: float = 0.0,
) -> None:
    """Add a mono float sample stream into a stereo float buffer."""
    total = len(left)
    left_gain = gain * (1.0 - max(0.0, pan))
    right_gain = gain * (1.0 + min(0.0, pan))
    index = start_index
    for sample in samples:
        if 0 <= index < total:
            left[index] += sample * left_gain
            right[index] += sample * right_gain
        index += 1


def _kick() -> array:
    duration = 0.36
    count = int(duration * SAMPLE_RATE)
    samples = array("f", [0.0]) * count
    phase = 0.0
    decay = math.exp(-1.0 / (0.075 * SAMPLE_RATE))
    envelope = 1.0
    for index in range(count):
        t = index / SAMPLE_RATE
        frequency = 46.0 + 95.0 * math.exp(-t * 28.0)
        phase = (phase + frequency * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        tone = _SINE_TABLE[int(phase)]
        samples[index] = tone * envelope * 0.95
        envelope *= decay
    return samples


def _snare(seed: int = 0) -> array:
    duration = 0.24
    count = int(duration * SAMPLE_RATE)
    samples = array("f", [0.0]) * count
    rng = random.Random(seed)
    previous = 0.0
    envelope = 1.0
    decay = math.exp(-1.0 / (0.055 * SAMPLE_RATE))
    phase = 0.0
    for index in range(count):
        noise = rng.uniform(-1.0, 1.0)
        high_passed = noise - previous * 0.72
        previous = noise
        phase = (phase + 185.0 * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        samples[index] = (high_passed * 0.55 + _SINE_TABLE[int(phase)] * 0.25) * envelope
        envelope *= decay
    return samples


def _hat(open_hat: bool = False, seed: int = 1) -> array:
    duration = 0.16 if open_hat else 0.055
    count = int(duration * SAMPLE_RATE)
    samples = array("f", [0.0]) * count
    rng = random.Random(seed + (11 if open_hat else 0))
    previous = 0.0
    decay_seconds = 0.075 if open_hat else 0.017
    decay = math.exp(-1.0 / (decay_seconds * SAMPLE_RATE))
    envelope = 1.0
    for index in range(count):
        noise = rng.uniform(-1.0, 1.0)
        high_passed = noise - previous
        previous = noise
        samples[index] = high_passed * envelope * 0.55
        envelope *= decay
    return samples


def _bass(frequency: float, duration: float) -> array:
    count = int(duration * SAMPLE_RATE)
    samples = array("f", [0.0]) * count
    phase = 0.0
    attack_samples = max(1, int(0.008 * SAMPLE_RATE))
    decay = math.exp(-1.0 / (0.18 * SAMPLE_RATE))
    envelope = 1.0
    for index in range(count):
        phase = (phase + frequency * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        fundamental = _SINE_TABLE[int(phase)]
        harmonics = _SINE_TABLE[int((phase * 2.0) % _TABLE_SIZE)] * 0.22
        attack = min(1.0, (index + 1) / attack_samples)
        samples[index] = (fundamental + harmonics) * envelope * attack * 0.62
        envelope *= decay
    return samples


def _pluck(frequency: float, duration: float = 0.42) -> array:
    count = int(duration * SAMPLE_RATE)
    samples = array("f", [0.0]) * count
    phase = 0.0
    increment = frequency * _TABLE_SIZE / SAMPLE_RATE
    decay = math.exp(-1.0 / (0.115 * SAMPLE_RATE))
    envelope = 1.0
    for index in range(count):
        phase = (phase + increment) % _TABLE_SIZE
        fundamental = _SINE_TABLE[int(phase)]
        second = _SINE_TABLE[int((phase * 2.0) % _TABLE_SIZE)]
        third = _SINE_TABLE[int((phase * 3.0) % _TABLE_SIZE)]
        samples[index] = (fundamental + second * 0.28 + third * 0.1) * envelope * 0.4
        envelope *= decay
    return samples


def _pad_tone(frequency: float, duration: float) -> array:
    count = int(duration * SAMPLE_RATE)
    samples = array("f", [0.0]) * count
    phase = 0.0
    increment = frequency * _TABLE_SIZE / SAMPLE_RATE
    attack = max(1, int(0.45 * SAMPLE_RATE))
    release = max(1, int(0.55 * SAMPLE_RATE))
    for index in range(count):
        phase = (phase + increment) % _TABLE_SIZE
        envelope = 1.0
        if index < attack:
            envelope = index / attack
        remaining = count - index
        if remaining < release:
            envelope = min(envelope, remaining / release)
        # Gentle low-frequency movement keeps the pad from sounding static.
        swell = 0.82 + 0.18 * math.sin(_TWO_PI * index / (SAMPLE_RATE * 2.0))
        samples[index] = (_SINE_TABLE[int(phase)] + 0.18 * _SINE_TABLE[int((phase * 2.0) % _TABLE_SIZE)]) * envelope * swell * 0.18
    return samples


def _whoosh(seed: int = 3) -> array:
    duration = 0.48
    count = int(duration * SAMPLE_RATE)
    rng = random.Random(seed)
    raw = [rng.uniform(-1.0, 1.0) for _ in range(count)]
    samples = array("f", [0.0]) * count
    smooth = 0.0
    for index in range(count):
        progress = index / max(1, count - 1)
        smooth += 0.08 * (raw[index] - smooth)
        envelope = math.sin(math.pi * progress) ** 2
        sweep = 0.35 + 0.65 * progress
        samples[index] = (raw[index] - smooth) * envelope * sweep * 0.35
    return samples


def _impact(seed: int = 4) -> array:
    duration = 0.5
    count = int(duration * SAMPLE_RATE)
    rng = random.Random(seed)
    samples = array("f", [0.0]) * count
    phase = 0.0
    noise_phase = 0.0
    for index in range(count):
        t = index / SAMPLE_RATE
        frequency = 52.0 + 90.0 * math.exp(-t * 24.0)
        phase = (phase + frequency * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        noise_phase = (noise_phase + 190.0 * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        envelope = math.exp(-t * 12.0)
        noise = rng.uniform(-1.0, 1.0) * math.exp(-t * 34.0)
        samples[index] = (_SINE_TABLE[int(phase)] * 0.85 + _SINE_TABLE[int(noise_phase)] * 0.25 + noise * 0.35) * envelope
    return samples


def _pop() -> array:
    duration = 0.14
    count = int(duration * SAMPLE_RATE)
    samples = array("f", [0.0]) * count
    phase = 0.0
    for index in range(count):
        t = index / SAMPLE_RATE
        frequency = 220.0 + 620.0 * math.exp(-t * 35.0)
        phase = (phase + frequency * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        envelope = math.exp(-t * 26.0)
        samples[index] = _SINE_TABLE[int(phase)] * envelope * 0.65
    return samples


def _tick(seed: int = 5) -> array:
    duration = 0.06
    count = int(duration * SAMPLE_RATE)
    rng = random.Random(seed)
    samples = array("f", [0.0]) * count
    phase = 0.0
    for index in range(count):
        t = index / SAMPLE_RATE
        phase = (phase + 1350.0 * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        envelope = math.exp(-t * 70.0)
        samples[index] = (_SINE_TABLE[int(phase)] * 0.4 + rng.uniform(-1.0, 1.0) * 0.35) * envelope
    return samples


def _riser(seed: int = 6) -> array:
    duration = 0.8
    count = int(duration * SAMPLE_RATE)
    rng = random.Random(seed)
    samples = array("f", [0.0]) * count
    phase = 0.0
    smooth = 0.0
    for index in range(count):
        progress = index / max(1, count - 1)
        frequency = 180.0 + 720.0 * progress**2
        phase = (phase + frequency * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        noise = rng.uniform(-1.0, 1.0)
        smooth += 0.12 * (noise - smooth)
        envelope = progress**1.6
        samples[index] = (_SINE_TABLE[int(phase)] * 0.45 + (noise - smooth) * 0.5) * envelope
    return samples


def _launch(seed: int = 8) -> array:
    """Synthesize a deep rocket/thruster liftoff rumble with broadband exhaust noise."""
    duration = 1.05
    count = int(duration * SAMPLE_RATE)
    rng = random.Random(seed)
    samples = array("f", [0.0]) * count
    sub_phase = 0.0
    grit_phase = 0.0
    lowpass = 0.0
    for index in range(count):
        t = index / SAMPLE_RATE
        progress = index / max(1, count - 1)
        attack = min(1.0, t / 0.08)
        release = max(0.0, (1.0 - progress) ** 0.75)
        envelope = attack * release
        sub_freq = 44.0 + 36.0 * (1.0 - progress)
        grit_freq = 112.0 + 48.0 * math.sin(t * 17.0)
        sub_phase = (sub_phase + sub_freq * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        grit_phase = (grit_phase + grit_freq * _TABLE_SIZE / SAMPLE_RATE) % _TABLE_SIZE
        noise = rng.uniform(-1.0, 1.0)
        lowpass += 0.14 * (noise - lowpass)
        roar = lowpass * 0.72 + (noise - lowpass) * 0.18
        tone = _SINE_TABLE[int(sub_phase)] * 0.42 + _SINE_TABLE[int(grit_phase)] * 0.14
        samples[index] = (roar + tone) * envelope * 0.85
    return samples


def _sfx_samples(kind: str, cache: dict[str, array]) -> array | None:
    if kind in {"", "none", None}:
        return None
    if kind not in SFX_TYPES:
        raise ValueError(f"Unsupported sfx type: {kind!r}")
    if kind not in cache:
        if kind == "whoosh":
            cache[kind] = _whoosh()
        elif kind == "impact":
            cache[kind] = _impact()
        elif kind == "pop":
            cache[kind] = _pop()
        elif kind == "tick":
            cache[kind] = _tick()
        elif kind == "riser":
            cache[kind] = _riser()
        elif kind == "launch":
            cache[kind] = _launch()
    return cache[kind]


def _synth_music_buffers(duration: float, bpm: float = DEFAULT_BPM) -> tuple[array, array]:
    if duration <= 0:
        raise ValueError("Music duration must be positive")
    if not 40.0 <= bpm <= 220.0:
        raise ValueError("BPM must be between 40 and 220")
    frame_count = int(round(duration * SAMPLE_RATE))
    left = array("f", [0.0]) * frame_count
    right = array("f", [0.0]) * frame_count
    beat = 60.0 / bpm
    bar = beat * 4.0
    bar_count = int(math.ceil(duration / bar)) + 1

    # A minor / F major / C major / G major: moody, forward-moving loop.
    progression = (
        (55.00, (110.00, 164.81), (440.00, 523.25, 659.25, 523.25)),
        (43.65, (87.31, 130.81), (349.23, 440.00, 523.25, 440.00)),
        (65.41, (130.81, 196.00), (523.25, 659.25, 783.99, 659.25)),
        (49.00, (98.00, 146.83), (392.00, 493.88, 587.33, 493.88)),
    )

    kick_cache = _kick()
    snare_cache = _snare(seed=21)
    hat_closed_cache = _hat(seed=31)
    hat_open_cache = _hat(open_hat=True, seed=37)
    bass_cache: dict[tuple[float, int], array] = {}
    pluck_cache: dict[tuple[float, int], array] = {}

    def at(time_seconds: float) -> int:
        return int(round(time_seconds * SAMPLE_RATE))

    for bar_index in range(bar_count):
        bar_start = bar_index * bar
        if bar_start >= duration:
            break
        root, pad_tones, arp = progression[bar_index % len(progression)]

        # Drums: syncopated kick, backbeat snare, crisp 8th-note hats.
        for offset_beats, gain in ((0.0, 0.95), (1.5, 0.62), (2.0, 0.9), (3.5, 0.55)):
            _mix_mono(left, right, at(bar_start + offset_beats * beat), kick_cache, gain)
        for offset_beats in (1.0, 3.0):
            _mix_mono(left, right, at(bar_start + offset_beats * beat), snare_cache, 0.62, pan=-0.08)
        for eighth in range(8):
            open_hat = eighth in (3, 7) and bar_index % 2 == 1
            samples = hat_open_cache if open_hat else hat_closed_cache
            gain = 0.42 if eighth % 2 == 0 else 0.62
            pan = -0.28 if eighth % 2 == 0 else 0.28
            _mix_mono(left, right, at(bar_start + eighth * beat * 0.5), samples, gain, pan=pan)

        # Bass: root-heavy 8th-note pulse with occasional fifth and octave.
        bass_pattern = (1.0, 1.0, 1.5, 1.0, 2.0, 1.0, 1.5, 1.0)
        for eighth, multiplier in enumerate(bass_pattern):
            frequency = round(root * multiplier, 2)
            cache_key = (frequency, 0)
            if cache_key not in bass_cache:
                bass_cache[cache_key] = _bass(frequency, 0.31)
            _mix_mono(left, right, at(bar_start + eighth * beat * 0.5), bass_cache[cache_key], 0.82)

        # Arpeggio: bright plucks dancing around the chord.
        arp_order = (0, 1, 2, 3, 2, 1, 3, 2)
        for eighth, note_index in enumerate(arp_order):
            frequency = arp[note_index]
            cache_key = (frequency, 1)
            if cache_key not in pluck_cache:
                pluck_cache[cache_key] = _pluck(frequency, 0.46)
            pan = 0.22 if eighth % 2 else -0.22
            gain = 0.46 if eighth % 4 == 2 else 0.36
            _mix_mono(left, right, at(bar_start + eighth * beat * 0.5), pluck_cache[cache_key], gain, pan=pan)

        # Reuse a sparse low drone on the bar root rather than stacking long pad
        # tones; keeps the arrangement punchy and keeps pure-Python synthesis fast.
        drone_key = (root, 2)
        if drone_key not in bass_cache:
            bass_cache[drone_key] = _bass(root * 0.5, bar)
        _mix_mono(left, right, at(bar_start), bass_cache[drone_key], 0.22)

    return left, right


def _write_stereo_wav(destination: Path, left: array, right: array, sample_rate: int = SAMPLE_RATE) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame_count = min(len(left), len(right))
    interleaved = array("h", [0]) * (frame_count * 2)
    for index in range(frame_count):
        left_value = max(-1.0, min(1.0, left[index]))
        right_value = max(-1.0, min(1.0, right[index]))
        interleaved[index * 2] = int(round(left_value * 32767.0))
        interleaved[index * 2 + 1] = int(round(right_value * 32767.0))
    if array("h").itemsize != 2:
        raise RuntimeError("16-bit PCM is required")
    with wave.open(str(destination), "wb") as audio:
        audio.setnchannels(CHANNELS)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes(interleaved.tobytes())
    return destination


def _normalize_buffers(left: array, right: array, target_peak: float = 0.86) -> None:
    peak = 0.0
    for value in left:
        magnitude = abs(value)
        if magnitude > peak:
            peak = magnitude
    for value in right:
        magnitude = abs(value)
        if magnitude > peak:
            peak = magnitude
    if peak <= 1e-9:
        return
    scale = target_peak / peak
    for index in range(len(left)):
        left[index] *= scale
    for index in range(len(right)):
        right[index] *= scale


def synthesize_music_bed(
    destination: Path,
    *,
    duration: float = DEFAULT_MUSIC_SECONDS,
    bpm: float = DEFAULT_BPM,
) -> Path:
    """Synthesize a deterministic, royalty-free stereo music bed as 16-bit WAV."""
    left, right = _synth_music_buffers(duration, bpm)
    _normalize_buffers(left, right, target_peak=0.82)
    return _write_stereo_wav(destination, left, right)


def _read_wav_stereo(path: Path) -> tuple[array, array]:
    with wave.open(str(path), "rb") as audio:
        channels = audio.getnchannels()
        sample_width = audio.getsampwidth()
        frame_rate = audio.getframerate()
        frame_count = audio.getnframes()
        raw = audio.readframes(frame_count)
    if sample_width != 2:
        raise ValueError(f"Unsupported WAV sample width: {sample_width * 8}-bit")
    if frame_rate != SAMPLE_RATE:
        raise ValueError(f"Unsupported WAV sample rate: {frame_rate}")
    samples = array("h")
    samples.frombytes(raw)
    if array("h").itemsize != 2:
        raise RuntimeError("16-bit PCM is required")
    left = array("f", [0.0]) * frame_count
    right = array("f", [0.0]) * frame_count
    if channels == 1:
        for index in range(frame_count):
            value = samples[index] / 32768.0
            left[index] = value
            right[index] = value
    elif channels == 2:
        for index in range(frame_count):
            left[index] = samples[index * 2] / 32768.0
            right[index] = samples[index * 2 + 1] / 32768.0
    else:
        for index in range(frame_count):
            offset = index * channels
            left[index] = (samples[offset] + samples[offset + 1]) / 65536.0
            right[index] = (samples[offset] + samples[offset + 2]) / 65536.0
    return left, right


def _load_track(path: Path) -> tuple[array, array]:
    """Load a WAV directly, or decode other formats to 44.1 kHz stereo via ffmpeg."""
    if path.suffix.lower() == ".wav":
        try:
            return _read_wav_stereo(path)
        except ValueError:
            pass
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        if path.suffix.lower() == ".wav":
            raise RuntimeError(f"Could not read WAV track {path}; install ffmpeg for resampling")
        raise RuntimeError(f"Cannot decode {path.suffix} track without ffmpeg; install ffmpeg")
    with tempfile.TemporaryDirectory(prefix="soundtrack-") as temp_dir:
        decoded = Path(temp_dir) / "decoded.wav"
        result = subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(path), "-ar", str(SAMPLE_RATE), "-ac", str(CHANNELS),
                "-c:a", "pcm_s16le", str(decoded),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode or not decoded.is_file():
            raise RuntimeError(f"Could not decode music track {path}: {result.stderr[-600:]}")
        return _read_wav_stereo(decoded)


def _normalize_music_level(left: array, right: array, target_dbfs: float) -> None:
    """Level-match rotated tracks so loud masterings do not overpower narration."""
    frame_count = min(len(left), len(right))
    if frame_count <= 0:
        return
    energy = 0.0
    for index in range(frame_count):
        left_value = left[index]
        right_value = right[index]
        energy += left_value * left_value + right_value * right_value
    if energy <= 1e-12:
        return
    rms = math.sqrt(energy / (2.0 * frame_count))
    scale = (10.0 ** (target_dbfs / 20.0)) / rms
    for index in range(frame_count):
        left[index] *= scale
        right[index] *= scale


def _duck_music_for_voice(
    left: array,
    right: array,
    voice_segments: list[tuple[int, array, float]],
    *,
    duck_level: float = VOICE_DUCKING,
) -> None:
    """Smoothly lower the music bed under each voiceover segment."""
    if not voice_segments or not 0.0 <= duck_level <= 1.0:
        return
    frame_count = len(left)
    ramp = max(1, int(round(VOICE_DUCK_RAMP_SECONDS * SAMPLE_RATE)))
    duck = array("f", [1.0]) * frame_count
    for start, samples, _gain in voice_segments:
        speech_start = max(0, start)
        speech_end = min(frame_count, start + len(samples))
        if speech_end <= speech_start:
            continue
        ramp_start = max(0, speech_start - ramp)
        ramp_end = min(frame_count, speech_end + ramp)
        for index in range(ramp_start, speech_start):
            progress = (index - ramp_start) / max(1, speech_start - ramp_start)
            duck[index] = min(duck[index], 1.0 - (1.0 - duck_level) * progress)
        for index in range(speech_start, speech_end):
            duck[index] = min(duck[index], duck_level)
        for index in range(speech_end, ramp_end):
            progress = (index - speech_end) / max(1, ramp_end - speech_end)
            duck[index] = min(duck[index], duck_level + (1.0 - duck_level) * progress)
    for index in range(frame_count):
        factor = duck[index]
        if factor < 1.0:
            left[index] *= factor
            right[index] *= factor


def build_soundtrack(
    destination: Path,
    *,
    duration: float,
    beats: list[dict[str, Any]],
    music_path: Path | None = None,
    fps: int = 30,
    bpm: float = DEFAULT_BPM,
    music_gain: float = MUSIC_GAIN,
    sfx_gain: float = SFX_GAIN,
    voice_segments: list[dict[str, Any]] | None = None,
    voice_gain: float = VOICE_GAIN,
    duck_music: bool = True,
) -> Path:
    """Create the final stereo soundtrack from music, voiceover, and beat SFX cues."""
    if duration <= 0:
        raise ValueError("Soundtrack duration must be positive")
    if music_gain < 0 or sfx_gain < 0 or voice_gain < 0:
        raise ValueError("Audio gains must be non-negative")
    if fps <= 0:
        raise ValueError("fps must be positive")
    frame_count = int(round(duration * SAMPLE_RATE))

    if music_path is not None and Path(music_path).is_file():
        music_left, music_right = _load_track(Path(music_path))
    else:
        music_left, music_right = _synth_music_buffers(duration + 1.0, bpm)
    _normalize_music_level(music_left, music_right, MUSIC_TARGET_RMS_DBFS)

    left = array("f", [0.0]) * frame_count
    right = array("f", [0.0]) * frame_count
    music_frames = min(len(music_left), len(music_right))
    if music_frames <= 0:
        raise RuntimeError("Music track is empty")
    for index in range(frame_count):
        source_index = index % music_frames
        left[index] = music_left[source_index] * music_gain
        right[index] = music_right[source_index] * music_gain

    # Fade only the music bed so final voiceover words are never faded out.
    fade_in = min(frame_count, int(0.2 * SAMPLE_RATE))
    for index in range(fade_in):
        factor = index / max(1, fade_in - 1)
        left[index] *= factor
        right[index] *= factor
    fade_out = min(frame_count, int(2.0 * SAMPLE_RATE))
    fade_start = frame_count - fade_out
    for offset in range(fade_out):
        factor = 1.0 - offset / max(1, fade_out - 1)
        left[fade_start + offset] *= factor
        right[fade_start + offset] *= factor

    loaded_voice: list[tuple[int, array, float]] = []
    for segment in voice_segments or []:
        if not isinstance(segment, dict):
            raise ValueError("Each voice segment must be an object with a path and start_seconds")
        raw_path = segment.get("path")
        if not raw_path:
            raise ValueError("Each voice segment needs a path")
        path = Path(raw_path)
        if not path.is_file():
            raise RuntimeError(f"Voice segment file not found: {path}")
        start_seconds = float(segment.get("start_seconds", 0.0))
        if start_seconds < 0:
            raise ValueError("Voice segment start_seconds must be non-negative")
        segment_gain = float(segment.get("gain", voice_gain))
        if segment_gain < 0:
            raise ValueError("Voice segment gain must be non-negative")
        voice_left, voice_right = _load_track(path)
        voice_frames = min(len(voice_left), len(voice_right))
        if voice_frames <= 0:
            raise RuntimeError(f"Voice segment is empty: {path}")
        start_index = int(round(start_seconds * SAMPLE_RATE))
        loaded_voice.append((start_index, voice_left[:voice_frames], segment_gain))

    if duck_music:
        _duck_music_for_voice(left, right, loaded_voice)
    for start_index, voice_samples, segment_gain in loaded_voice:
        _mix_mono(left, right, start_index, voice_samples, segment_gain)

    sfx_cache: dict[str, array] = {}
    for beat in beats:
        kind = str(beat.get("sfx") or DEFAULT_SFX).lower()
        samples = _sfx_samples(kind, sfx_cache)
        if not samples:
            continue
        start_frame = int(beat.get("startFrame", 0))
        beat_gain = float(beat.get("gain", 1.0)) * sfx_gain
        if beat_gain <= 0:
            continue
        start_index = int(round(start_frame / fps * SAMPLE_RATE))
        _mix_mono(left, right, start_index, samples, beat_gain)

    _normalize_buffers(left, right, target_peak=0.88)
    return _write_stereo_wav(destination, left, right)


def list_music_tracks(music_directory: Path) -> list[Path]:
    """Return playable tracks in stable order, keeping the synth bed as fallback."""
    if not music_directory.is_dir():
        return []
    tracks = sorted(
        path
        for path in music_directory.iterdir()
        if path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in AUDIO_EXTENSIONS
    )
    real_tracks = [path for path in tracks if path.name != SYNTH_MUSIC_FILENAME]
    return real_tracks or tracks


def ensure_music_track(
    music_directory: Path,
    episode: int,
    *,
    duration: float = DEFAULT_MUSIC_SECONDS,
) -> Path:
    """Rotate through supplied tracks by episode, or lazily synthesize a music bed."""
    tracks = list_music_tracks(music_directory)
    if tracks:
        return tracks[(episode - 1) % len(tracks)]
    destination = music_directory / SYNTH_MUSIC_FILENAME
    synthesize_music_bed(destination, duration=duration)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the royalty-free music bed for Python Shorts.")
    parser.add_argument("destination", type=Path, help="Output WAV path")
    parser.add_argument("--duration", type=float, default=DEFAULT_MUSIC_SECONDS, help="Duration in seconds")
    parser.add_argument("--bpm", type=float, default=DEFAULT_BPM, help="Tempo in beats per minute")
    args = parser.parse_args()
    output = synthesize_music_bed(args.destination, duration=args.duration, bpm=args.bpm)
    print(f"Generated {args.duration:.1f}s music bed: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
