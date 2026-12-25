from __future__ import annotations

from copy import deepcopy
from typing import Any


VIDEO_FPS = 30
MIN_VIDEO_SECONDS = 25.0
MAX_VIDEO_SECONDS = 50.0

SCENE_KINDS = (
    "rocket_launchpad",
    "tower_skyline",
    "bridge_canyon",
    "mountain_ascent",
)

SKY_MOODS = ("midnight", "deep_navy", "twilight", "obsidian")
ATTEMPT_OUTCOMES = (
    "crash_low",
    "crash_mid",
    "blast_back",
    "eject_parachute",
    "near_miss",
    "breakthrough",
)
ATTEMPT_COLORS = ("red", "orange", "green", "blue", "white")
RIGHT_PROP_STYLES = (
    "mega_rocket",
    "giant_blueprint",
    "polished_stone",
    "pristine_gear",
)
DEFAULT_COUNTDOWN_LABELS = ["T-03", "T-02", "T-01", "GO!"]

THEMES: list[dict[str, str]] = [
    {
        "id": "action",
        "name": "Action vs Perfectionism",
        "short": "Action > Perfection",
        "description": "Launching ugly prototypes, learning from crashes, and iterating faster than perfectionists.",
    },
    {
        "id": "discipline",
        "name": "Discipline vs Motivation",
        "short": "Discipline > Mood",
        "description": "Showing up through setbacks and climbing relentlessly while hype waits for the right mood.",
    },
    {
        "id": "compounding",
        "name": "Compounding & Invisible Work",
        "short": "Compounding & Invisible Work",
        "description": "Stacking small daily bricks and failed attempts until exponential height becomes unstoppable.",
    },
    {
        "id": "mindset",
        "name": "Mindset & Comfort Zone",
        "short": "Mindset & Comfort Zone",
        "description": "Stepping across fear, surviving setbacks, and building a bridge while others only measure.",
    },
]

_DEFAULT_PROP_BY_KIND = {
    "rocket_launchpad": "mega_rocket",
    "tower_skyline": "polished_stone",
    "bridge_canyon": "giant_blueprint",
    "mountain_ascent": "pristine_gear",
}


def _attempt(
    badge: str,
    outcome: str,
    *,
    ride: bool = False,
    scale: float = 0.7,
    color: str = "red",
) -> dict[str, Any]:
    return {
        "badge": badge,
        "outcome": outcome,
        "ride": ride,
        "scale": round(scale, 2),
        "color": color,
    }


def _rocket_arc(
    badges: tuple[str, ...] = ("1", "2", "3", "4", "5", "6", "7"),
) -> list[dict[str, Any]]:
    specs = (
        ("crash_low", False, 0.36, "red"),
        ("crash_mid", False, 0.44, "orange"),
        ("blast_back", False, 0.56, "green"),
        ("crash_mid", True, 0.72, "blue"),
        ("eject_parachute", True, 0.86, "white"),
        ("near_miss", False, 1.02, "white"),
        ("breakthrough", False, 1.38, "white"),
    )
    return [
        _attempt(badge, outcome, ride=ride, scale=scale, color=color)
        for badge, (outcome, ride, scale, color) in zip(badges, specs)
    ]


def _steady_arc(
    badges: tuple[str, ...] = ("1", "2", "3", "4", "5", "6"),
    colors: tuple[str, ...] = ("red", "orange", "blue", "green", "white", "white"),
) -> list[dict[str, Any]]:
    specs = (
        ("crash_low", False, 0.42),
        ("crash_mid", False, 0.55),
        ("eject_parachute", True, 0.72),
        ("blast_back", False, 0.86),
        ("near_miss", True, 1.06),
        ("breakthrough", True, 1.34),
    )
    return [
        _attempt(badge, outcome, ride=ride, scale=scale, color=color)
        for badge, color, (outcome, ride, scale) in zip(badges, colors, specs)
    ]


def _continuous(
    concept_id: str,
    title: str,
    theme_id: str,
    kind: str,
    *,
    left_label: str,
    right_label: str,
    lesson_summary: str,
    duration: float = 36.0,
    accent_color: str = "yellow",
    sky_mood: str = "midnight",
    right_prop_style: str | None = None,
    attempts: list[dict[str, Any]] | None = None,
    countdown_labels: list[str] | None = None,
    target_label: str | None = None,
) -> dict[str, Any]:
    scene: dict[str, Any] = {
        "kind": kind,
        "duration": duration,
        "left_label": left_label,
        "right_label": right_label,
        "accent_color": accent_color,
        "sky_mood": sky_mood,
        "right_prop_style": right_prop_style or _DEFAULT_PROP_BY_KIND[kind],
        "attempts": attempts if attempts is not None else (
            _rocket_arc() if kind == "rocket_launchpad" else _steady_arc()
        ),
        "countdown_labels": countdown_labels or list(DEFAULT_COUNTDOWN_LABELS),
    }
    if target_label:
        scene["target_label"] = target_label
    return {
        "id": concept_id,
        "title": title,
        "theme_id": theme_id,
        "lesson_summary": lesson_summary,
        "scenes": [scene],
    }


# ---------------------------------------------------------------------------
# Theme 1: Action vs Perfectionism
# ---------------------------------------------------------------------------

_ACTION = [
    _continuous(
        "action-taker-vs-perfectionist",
        "Action Taker vs Perfectionist",
        "action",
        "rocket_launchpad",
        left_label="ACTION TAKER",
        right_label="PERFECTIONIST",
        lesson_summary="Fast imperfect launches teach faster than endless planning until the final rocket reaches the moon.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="midnight",
    ),
    _continuous(
        "action-ship-fast-vs-polish",
        "Ship Fast vs Polish Forever",
        "action",
        "rocket_launchpad",
        left_label="THE DOER",
        right_label="THE PLANNER",
        lesson_summary="Seven messy builds beat one polished blueprint that never leaves the launchpad.",
        duration=35.0,
        accent_color="red",
        sky_mood="deep_navy",
        attempts=_rocket_arc(("V1", "V2", "V3", "V4", "V5", "V6", "V7")),
        countdown_labels=["READY", "SET", "LAUNCH!"],
    ),
    _continuous(
        "action-messy-bridge-builder",
        "Start Messy, Cross First",
        "action",
        "bridge_canyon",
        left_label="MESSY ACTION",
        right_label="OVERTHINKER",
        lesson_summary="Every broken plank reveals how to span the gap while overthinking never leaves shore.",
        duration=35.0,
        accent_color="yellow",
        sky_mood="midnight",
        attempts=_steady_arc(("TRY 1", "TRY 2", "TRY 3", "TRY 4", "TRY 5", "CROSS")),
        countdown_labels=["STEP 1", "STEP 2", "GO!"],
    ),
    _continuous(
        "action-rough-drafts-stack",
        "20 Rough Drafts Beat 1 Idea",
        "action",
        "tower_skyline",
        left_label="FIRST DRAFT",
        right_label="STILL WAITING",
        lesson_summary="Stacking rough prototypes creates real altitude while perfectionists polish stone one.",
        duration=36.0,
        accent_color="blue",
        sky_mood="twilight",
        attempts=_steady_arc(("#1", "#2", "#4", "#8", "#14", "#20")),
        countdown_labels=["BUILD", "STACK", "DONE!"],
    ),
    _continuous(
        "action-start-scared-climb",
        "Start Scared Anyway",
        "action",
        "mountain_ascent",
        left_label="STARTED NOW",
        right_label="NOT READY YET",
        lesson_summary="Confidence grows on the cliff face, not inside the gear pile at base camp.",
        duration=35.0,
        accent_color="yellow",
        sky_mood="obsidian",
        attempts=_steady_arc(("DAY 1", "SLIP", "RETRY", "HIGHER", "PUSH", "PEAK")),
        countdown_labels=["BREATHE", "CLIMB", "GO!"],
    ),
    _continuous(
        "action-fail-forward-orbit",
        "Fail Forward Into Orbit",
        "action",
        "rocket_launchpad",
        left_label="FAIL FORWARD",
        right_label="ZERO MISTAKES",
        lesson_summary="Trying to avoid every crash guarantees you never take off.",
        duration=36.0,
        accent_color="green",
        sky_mood="midnight",
        attempts=_rocket_arc(("M1", "M2", "M3", "M4", "M5", "M6", "ORBIT")),
        countdown_labels=["T-03", "T-02", "T-01", "LIFT!"],
    ),
]


# ---------------------------------------------------------------------------
# Theme 2: Discipline vs Motivation
# ---------------------------------------------------------------------------

_DISCIPLINE = [
    _continuous(
        "discipline-vs-motivation-ascent",
        "Discipline vs Motivation",
        "discipline",
        "mountain_ascent",
        left_label="DISCIPLINE",
        right_label="MOTIVATION",
        lesson_summary="Discipline keeps climbing after every slip while motivation sits waiting for a spark.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="deep_navy",
        attempts=_steady_arc(("DAY 1", "DAY 5", "DAY 12", "DAY 20", "DAY 28", "DAY 30")),
        countdown_labels=["REP 1", "REP 2", "SUMMIT!"],
    ),
    _continuous(
        "discipline-routine-rocket",
        "Routine Outlasts Hype",
        "discipline",
        "rocket_launchpad",
        left_label="DAILY ROUTINE",
        right_label="WAITING FOR MOOD",
        lesson_summary="Showing up every launch cycle outbuilds bursts of temporary excitement.",
        duration=36.0,
        accent_color="blue",
        sky_mood="midnight",
        attempts=_rocket_arc(("D1", "D3", "D7", "D14", "D21", "D28", "D30")),
        countdown_labels=["LOCK IN", "IGNITE", "GO!"],
    ),
    _continuous(
        "discipline-no-zero-days-tower",
        "No Zero Days",
        "discipline",
        "tower_skyline",
        left_label="NO ZERO DAYS",
        right_label="ONLY WHEN INSPIRED",
        lesson_summary="Even crooked bricks rebuild into skyscrapers when you refuse to take a zero day.",
        duration=36.0,
        accent_color="green",
        sky_mood="obsidian",
        attempts=_steady_arc(("D1", "D5", "D15", "D30", "D60", "D100")),
        countdown_labels=["DAY 98", "DAY 99", "DAY 100!"],
    ),
    _continuous(
        "discipline-cross-the-storm",
        "Show Up When Tired",
        "discipline",
        "bridge_canyon",
        left_label="CONSISTENT",
        right_label="EXCUSES",
        lesson_summary="Discipline lays the next span in the dark while excuses keep checking the blueprint.",
        duration=35.0,
        accent_color="red",
        sky_mood="twilight",
        attempts=_steady_arc(("REP 1", "REP 2", "REP 3", "REP 4", "REP 5", "CROSSED")),
        countdown_labels=["STEADY", "FORWARD", "GO!"],
    ),
    _continuous(
        "discipline-fall-six-rise-seven",
        "Fall Six Times, Rise Seven",
        "discipline",
        "mountain_ascent",
        left_label="RELENTLESS",
        right_label="QUIT ON REP 1",
        lesson_summary="Every fall teaches footing until the final push reaches the moonlit summit.",
        duration=37.0,
        accent_color="yellow",
        sky_mood="midnight",
        attempts=_steady_arc(("1", "2", "3", "4", "5", "6")),
        countdown_labels=["AGAIN", "HIGHER", "TOP!"],
    ),
    _continuous(
        "discipline-quiet-standard",
        "Standards Over Feelings",
        "discipline",
        "rocket_launchpad",
        left_label="STANDARDS",
        right_label="FEELINGS",
        lesson_summary="You do not need to feel ready to run the next launch sequence.",
        duration=36.0,
        accent_color="blue",
        sky_mood="deep_navy",
        attempts=_rocket_arc(("R1", "R2", "R3", "R4", "R5", "R6", "R7")),
        countdown_labels=["T-03", "T-02", "T-01", "GO!"],
    ),
]


# ---------------------------------------------------------------------------
# Theme 3: Compounding & Invisible Work
# ---------------------------------------------------------------------------

_COMPOUNDING = [
    _continuous(
        "compounding-one-percent-daily",
        "1% Daily Compounding",
        "compounding",
        "tower_skyline",
        left_label="1% DAILY",
        right_label="ALL AT ONCE",
        lesson_summary="Small daily bricks look slow at first until compounding towers past the clouds.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="midnight",
        attempts=_steady_arc(("1X", "2X", "4X", "9X", "19X", "37X")),
        countdown_labels=["DAY 200", "DAY 300", "37X!"],
        target_label="37X",
    ),
    _continuous(
        "compounding-seven-iterations",
        "Seven Iterations to Mastery",
        "compounding",
        "rocket_launchpad",
        left_label="ITERATIONS",
        right_label="ONE BIG BET",
        lesson_summary="Each small test compounds thrust until attempt seven dwarfs the untouched giant.",
        duration=37.0,
        accent_color="green",
        sky_mood="deep_navy",
        attempts=_rocket_arc(("1%", "2%", "5%", "12%", "24%", "50%", "100%")),
        countdown_labels=["T-03", "T-02", "T-01", "ORBIT!"],
    ),
    _continuous(
        "compounding-invisible-reps",
        "Invisible Reps Pay Off",
        "compounding",
        "mountain_ascent",
        left_label="HIDDEN REPS",
        right_label="SHORTCUT HUNT",
        lesson_summary="Quiet failed climbs build the strength required for the final ascent.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="twilight",
        attempts=_steady_arc(("W1", "W2", "W4", "W8", "W12", "PEAK")),
        countdown_labels=["STEADY", "PUSH", "SUMMIT!"],
    ),
    _continuous(
        "compounding-span-by-span",
        "Span by Span Across the Gap",
        "compounding",
        "bridge_canyon",
        left_label="SMALL SPANS",
        right_label="BIG DREAM ONLY",
        lesson_summary="Connecting one modest span after another crosses canyons big dreams only stare at.",
        duration=35.0,
        accent_color="blue",
        sky_mood="obsidian",
        attempts=_steady_arc(("10%", "25%", "45%", "65%", "85%", "100%")),
        countdown_labels=["LINK", "LOCK", "CROSS!"],
    ),
    _continuous(
        "compounding-stack-the-failures",
        "Stack Failures Into Altitude",
        "compounding",
        "tower_skyline",
        left_label="STACKING REPS",
        right_label="STILL POLISHING",
        lesson_summary="Every collapsed layer sharpens the foundation for an unbreakable spire.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="midnight",
        attempts=_steady_arc(("L1", "L2", "L3", "L4", "L5", "L6")),
        countdown_labels=["RISE", "HIGHER", "SKY!"],
    ),
    _continuous(
        "compounding-time-plus-effort",
        "Time Rewards Builders",
        "compounding",
        "rocket_launchpad",
        left_label="BUILDER",
        right_label="WATCHER",
        lesson_summary="Watchers stay grounded with pristine plans while builders compound past the stars.",
        duration=36.0,
        accent_color="red",
        sky_mood="midnight",
        attempts=_rocket_arc(("1", "2", "3", "4", "5", "6", "7")),
        countdown_labels=["T-03", "T-02", "T-01", "GO!"],
    ),
]


# ---------------------------------------------------------------------------
# Theme 4: Mindset & Comfort Zone
# ---------------------------------------------------------------------------

_MINDSET = [
    _continuous(
        "mindset-comfort-zone-vs-risk",
        "Risk vs Comfort Zone",
        "mindset",
        "bridge_canyon",
        left_label="TOOK THE RISK",
        right_label="COMFORT ZONE",
        lesson_summary="Crossing into uncertainty builds the bridge while staying safe keeps you in place.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="midnight",
        attempts=_steady_arc(("LEAP 1", "LEAP 2", "GLIDE", "SPAN", "TRUST", "FREEDOM")),
        countdown_labels=["FEAR", "COURAGE", "GO!"],
    ),
    _continuous(
        "mindset-fear-is-the-launch",
        "Fear Is the Launchpad",
        "mindset",
        "rocket_launchpad",
        left_label="COURAGE",
        right_label="DOUBT",
        lesson_summary="Doubt guards a giant unlaunched dream while courage rides every scary prototype.",
        duration=36.0,
        accent_color="blue",
        sky_mood="deep_navy",
        attempts=_rocket_arc(("1", "2", "3", "4", "5", "6", "7")),
        countdown_labels=["T-03", "T-02", "T-01", "LAUNCH!"],
    ),
    _continuous(
        "mindset-climb-past-doubt",
        "Climb Past Self-Doubt",
        "mindset",
        "mountain_ascent",
        left_label="GROWTH MINDSET",
        right_label="FIXED MINDSET",
        lesson_summary="A growth mindset treats every slip as data; a fixed mindset stays at base camp.",
        duration=36.0,
        accent_color="green",
        sky_mood="obsidian",
        attempts=_steady_arc(("TRY", "LEARN", "ADAPT", "CLIMB", "NEAR", "SUMMIT")),
        countdown_labels=["BELIEVE", "MOVE", "RISE!"],
    ),
    _continuous(
        "mindset-build-without-permission",
        "Build Without Permission",
        "mindset",
        "tower_skyline",
        left_label="SELF BELIEF",
        right_label="WAITING",
        lesson_summary="Self-belief stacks its own skyline while waiting waits forever.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="twilight",
        attempts=_steady_arc(("1", "2", "3", "4", "5", "6")),
        countdown_labels=["FOCUS", "RISE", "GO!"],
    ),
    _continuous(
        "mindset-cross-scared",
        "Cross While Scared",
        "mindset",
        "bridge_canyon",
        left_label="NO EXCUSES",
        right_label="WHAT IF I FAIL",
        lesson_summary="Asking what if I grow turns a terrifying gap into a runway.",
        duration=35.0,
        accent_color="red",
        sky_mood="midnight",
        attempts=_steady_arc(("1", "2", "3", "4", "5", "WIN")),
        countdown_labels=["HOLD", "SPRINT", "GO!"],
    ),
    _continuous(
        "mindset-unstoppable-student",
        "The Unstoppable Beginner",
        "mindset",
        "rocket_launchpad",
        left_label="LEARNER",
        right_label="EXPERT EGO",
        lesson_summary="Being willing to look foolish on launch one takes you to the moon by launch seven.",
        duration=36.0,
        accent_color="yellow",
        sky_mood="midnight",
        attempts=_rocket_arc(("1", "2", "3", "4", "5", "6", "7")),
        countdown_labels=["T-03", "T-02", "T-01", "GO!"],
    ),
]


def _interleave(groups: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    ordered: list[dict[str, Any]] = []
    for offset in range(max(len(group) for group in groups)):
        for group in groups:
            if offset < len(group):
                ordered.append(deepcopy(group[offset]))
    return ordered


CONCEPTS: list[dict[str, Any]] = _interleave([_ACTION, _DISCIPLINE, _COMPOUNDING, _MINDSET])

THEME_BY_ID = {theme["id"]: theme for theme in THEMES}


def concept_for_index(index: int, theme_id: str | None = None) -> dict[str, Any]:
    """Return the one-based rotating concept, optionally filtered to one theme."""
    if index < 1:
        raise ValueError("Video index must be at least 1")
    if theme_id and theme_id != "all":
        if theme_id not in THEME_BY_ID:
            raise ValueError(f"Unknown theme: {theme_id}")
        pool = [item for item in CONCEPTS if item["theme_id"] == theme_id]
        return deepcopy(pool[(index - 1) % len(pool)])
    return deepcopy(CONCEPTS[(index - 1) % len(CONCEPTS)])


def theme_name(theme_id: str) -> str:
    return THEME_BY_ID[theme_id]["name"]
