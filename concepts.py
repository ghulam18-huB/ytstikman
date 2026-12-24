from __future__ import annotations

from copy import deepcopy
from typing import Any


VIDEO_FPS = 30
MIN_VIDEO_SECONDS = 25.0
MAX_VIDEO_SECONDS = 50.0
SCENE_KINDS = (
    "split_race",
    "staircase",
    "wall",
    "mirror",
    "seed_tree",
    "climb",
    "comfort_zone",
    "compound",
    "mindset",
)
SPLIT_VARIANTS = ("painters", "pullups")

THEMES: list[dict[str, str]] = [
    {
        "id": "action",
        "name": "Action vs Perfectionism",
        "short": "Action > Perfection",
        "description": "Starting before you feel ready, finishing messy first drafts, and beating overthinking with movement.",
    },
    {
        "id": "discipline",
        "name": "Discipline vs Motivation",
        "short": "Discipline > Mood",
        "description": "Routine, standards and obsession with the craft instead of waiting for hype or the right mood.",
    },
    {
        "id": "compounding",
        "name": "Compounding & Invisible Work",
        "short": "Compounding & Invisible Work",
        "description": "What people see is only the result; roots, repetition and 1% daily gains do the hidden work.",
    },
    {
        "id": "mindset",
        "name": "Mindset & Comfort Zone",
        "short": "Mindset & Comfort Zone",
        "description": "Taking risk, confronting fear, building self-belief and acting like the person you are becoming.",
    },
]


def _s(
    kind: str,
    duration: float,
    headline: str,
    headline_accent: str,
    caption: str,
    caption_accent: str,
    **extra: Any,
) -> dict[str, Any]:
    scene: dict[str, Any] = {
        "kind": kind,
        "duration": duration,
        "headline": headline,
        "headline_accent": headline_accent,
        "caption": caption,
        "caption_accent": caption_accent,
    }
    scene.update({key: value for key, value in extra.items() if value is not None})
    return scene


# ---------------------------------------------------------------------------
# Theme 1: Action vs Perfectionism
# ---------------------------------------------------------------------------

_ACTION = [
    {
        "id": "action-waiting-vs-starting",
        "title": "Waiting for Perfect vs Just Starting",
        "theme_id": "action",
        "scenes": [
            _s(
                "split_race", 10,
                "ONE WAITED FOR PERFECT. ONE JUST STARTED.", "JUST STARTED",
                "HE WASN'T MORE TALENTED. HE JUST FINISHED MORE.", "FINISHED MORE",
                variant="painters",
                left_label="PERFECTIONIST",
                right_label="ACTION TAKER",
                left_counter="#1",
                right_counter="#20",
            ),
            _s(
                "wall", 9,
                "PERFECTION IS PROCRASTINATION IN DISGUISE.", "PROCRASTINATION",
                "THE MORE YOU THINK, THE BIGGER IT GROWS.", "BIGGER IT GROWS",
                caption_alt="JUST START. IT SHRINKS WHEN YOU MOVE.",
                caption_alt_accent="JUST START",
                obstacle_label="PROBLEMS",
                goal_label="START",
            ),
            _s(
                "staircase", 9,
                "DREAM BIG. ACT SMALL.", "ACT SMALL",
                "ONE ROUGH STEP IS WORTH A THOUSAND PERFECT PLANS.", "ONE ROUGH STEP",
                step_labels=["ROUGH", "DONE", "BETTER", "AGAIN"],
            ),
            _s(
                "climb", 8,
                "START UGLY. FINISH STRONG.", "FINISH STRONG",
                "DONE AND FLAWED BEATS PERFECT AND UNFINISHED.", "DONE AND FLAWED",
                slip_label="START AGAIN",
            ),
        ],
    },
    {
        "id": "action-overthinking-door",
        "title": "Overthinking Is a Closed Door",
        "theme_id": "action",
        "scenes": [
            _s(
                "wall", 9,
                "THE DOOR ISN'T LOCKED.", "DOOR",
                "YOUR MIND JUST KEEPS KNOCKING.", "KEEPS KNOCKING",
                caption_alt="PUSH IT ONCE.",
                caption_alt_accent="PUSH IT",
                obstacle_label="OVERTHINKING",
                goal_label="DO IT ANYWAY",
            ),
            _s(
                "split_race", 9,
                "PERFECT PLAN VS FIRST TRY.", "FIRST TRY",
                "ONE COLLECTS IDEAS. ONE COLLECTS RESULTS.", "COLLECTS RESULTS",
                variant="painters",
                left_label="THE PLANNER",
                right_label="THE DOER",
                left_counter="#0",
                right_counter="#20",
            ),
            _s(
                "staircase", 9,
                "DONE IS BETTER THAN PERFECT.", "DONE",
                "PERFECT NEVER ARRIVES. DONE DOES.", "DONE DOES",
                step_labels=["IDEA", "DRAFT", "MESS", "DONE"],
            ),
            _s(
                "mindset", 9,
                "CONFIDENCE FOLLOWS ACTION.", "FOLLOWS ACTION",
                "NOT THE OTHER WAY AROUND.", "THE OTHER WAY",
                before_text="I NEED A PLAN",
                after_text="I'LL FIGURE IT OUT",
            ),
        ],
    },
    {
        "id": "action-start-before-ready",
        "title": "Start Before You Feel Ready",
        "theme_id": "action",
        "scenes": [
            _s(
                "mirror", 9,
                "WAIT TO FEEL READY?", "READY",
                "YOU'LL WAIT FOREVER.", "FOREVER",
                caption_alt="START SCARED ANYWAY.",
                caption_alt_accent="START SCARED",
                mirror_label="ALREADY CAPABLE",
            ),
            _s(
                "staircase", 9,
                "YOU DON'T NEED A MAP.", "MAP",
                "YOU NEED A FIRST STEP.", "FIRST STEP",
                step_labels=["DAY 1", "MESSY", "LEARN", "SHIP"],
            ),
            _s(
                "wall", 9,
                "THE FEAR IS LOUD.", "FEAR",
                "THE WORK IS QUIET.", "WORK",
                caption_alt="DO IT ANYWAY.",
                caption_alt_accent="DO IT ANYWAY",
                obstacle_label="FEAR OF JUDGEMENT",
                goal_label="YOUR WORK",
            ),
            _s(
                "split_race", 9,
                "ONE POLISHES FOREVER. ONE PUBLISHES.", "PUBLISHES",
                "PROGRESS LOVES PUBLISHED WORK.", "PUBLISHED WORK",
                variant="painters",
                left_label="STILL POLISHING",
                right_label="ALREADY SHIPPED",
                left_counter="#1",
                right_counter="#20",
            ),
        ],
    },
    {
        "id": "action-too-late",
        "title": "Too Late vs Just Begin",
        "theme_id": "action",
        "scenes": [
            _s(
                "climb", 9,
                "IT'S TOO LATE.", "TOO LATE",
                "SAYS THE VOICE THAT NEVER STARTED.", "NEVER STARTED",
                caption_alt="START ANYWAY.",
                caption_alt_accent="START ANYWAY",
                slip_label="KEEP GOING",
            ),
            _s(
                "seed_tree", 9,
                "THE BEST DAY WAS YESTERDAY.", "YESTERDAY",
                "THE NEXT BEST DAY IS TODAY.", "TODAY",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "staircase", 9,
                "START SMALL. START NOW.", "START NOW",
                "STARTING IS A SKILL YOU PRACTICE.", "SKILL",
                step_labels=["BEGIN", "FAIL", "LEARN", "GROW"],
            ),
            _s(
                "mirror", 10,
                "YOU ARE NOT BEHIND.", "NOT BEHIND",
                "YOU ARE JUST NOT STARTED.", "NOT STARTED",
                mirror_label="BEGINNER TO BUILDER",
            ),
        ],
    },
    {
        "id": "action-messy-vs-excuses",
        "title": "Messy Action vs Pretty Excuses",
        "theme_id": "action",
        "scenes": [
            _s(
                "split_race", 9,
                "EXCUSES LOOK CLEAN. ACTION LOOKS MESSY.", "ACTION LOOKS MESSY",
                "ONLY ONE OF THEM BUILDS SOMETHING.", "BUILDS SOMETHING",
                variant="painters",
                left_label="PERFECT EXCUSES",
                right_label="MESSY ACTION",
                left_counter="#1",
                right_counter="#20",
            ),
            _s(
                "compound", 9,
                "SMALL MESSY REPS.", "MESSY REPS",
                "UGLY AT FIRST. UNSTOPPABLE LATER.", "UNSTOPPABLE LATER",
                curve_label="1% BETTER DAILY",
                result_label="37x",
            ),
            _s(
                "wall", 9,
                "READY IS A DECISION.", "DECISION",
                "NOT A FEELING YOU WAIT FOR.", "NOT A FEELING",
                caption_alt="DECIDE NOW.",
                caption_alt_accent="DECIDE NOW",
                obstacle_label="I'M NOT READY",
                goal_label="READY ENOUGH",
            ),
            _s(
                "staircase", 9,
                "ACTION BEATS PERFECTION.", "BEATS PERFECTION",
                "EVERY SINGLE TIME.", "EVERY SINGLE TIME",
                step_labels=["TRY", "FALL", "FIX", "FLY"],
            ),
        ],
    },
    {
        "id": "action-finish-what-you-start",
        "title": "Finish What You Start",
        "theme_id": "action",
        "scenes": [
            _s(
                "wall", 9,
                "THE MIDDLE IS WHERE QUITTERS LIVE.", "QUITTERS",
                "DON'T STOP HALFWAY.", "DON'T STOP",
                caption_alt="KEEP GOING.",
                caption_alt_accent="KEEP GOING",
                obstacle_label="BORING MIDDLE",
                goal_label="FINISHED",
            ),
            _s(
                "climb", 9,
                "THE LAST 10% FEELS LIKE 90%.", "LAST 10%",
                "CLIMB IT ANYWAY.", "ANYWAY",
                slip_label="NOT YET",
            ),
            _s(
                "split_race", 9,
                "ONE STARTS. ONE FINISHES.", "ONE FINISHES",
                "BE THE ONE WHO FINISHES.", "WHO FINISHES",
                variant="painters",
                left_label="STARTED STRONG",
                right_label="STILL FINISHING",
                left_counter="#1",
                right_counter="#20",
            ),
            _s(
                "mindset", 9,
                "FINISHING IS A MUSCLE.", "MUSCLE",
                "TRAIN IT DAILY.", "DAILY",
                before_text="THIS IS TOO HARD",
                after_text="I FINISH WHAT I START",
            ),
        ],
    },
]

# ---------------------------------------------------------------------------
# Theme 2: Discipline vs Motivation
# ---------------------------------------------------------------------------

_DISCIPLINE = [
    {
        "id": "discipline-motivation-leaves",
        "title": "Motivation Leaves, Discipline Stays",
        "theme_id": "discipline",
        "scenes": [
            _s(
                "split_race", 10,
                "MOTIVATION FADES. DISCIPLINE STAYS.", "DISCIPLINE STAYS",
                "ONE WAITS FOR FEELING. ONE BUILDS A ROUTINE.", "BUILDS A ROUTINE",
                variant="pullups",
                left_label="MOTIVATION",
                right_label="DISCIPLINE",
            ),
            _s(
                "climb", 9,
                "NO MOOD TODAY?", "NO MOOD",
                "DO IT ANYWAY.", "ANYWAY",
                caption_alt="ROUTINE OVER FEELING.",
                caption_alt_accent="ROUTINE",
                slip_label="SHOW UP",
            ),
            _s(
                "wall", 9,
                "FEELINGS ARE VISITORS.", "VISITORS",
                "DON'T LET THEM DRIVE.", "DON'T LET THEM DRIVE",
                caption_alt="SHOW UP ANYWAY.",
                caption_alt_accent="SHOW UP",
                obstacle_label="I DON'T FEEL LIKE IT",
                goal_label="DONE ANYWAY",
            ),
            _s(
                "mindset", 8,
                "ACTION CREATES MOTIVATION.", "CREATES MOTIVATION",
                "NOT THE OTHER WAY AROUND.", "THE OTHER WAY",
                before_text="I NEED MOTIVATION",
                after_text="I JUST START",
            ),
        ],
    },
    {
        "id": "discipline-routine-beats-hype",
        "title": "Routine Beats Hype",
        "theme_id": "discipline",
        "scenes": [
            _s(
                "split_race", 9,
                "HYPE LASTS DAYS. ROUTINE LASTS YEARS.", "ROUTINE LASTS YEARS",
                "CHOOSE THE ONE THAT COMPOUNDS.", "COMPOUNDS",
                variant="pullups",
                left_label="HYPE",
                right_label="ROUTINE",
            ),
            _s(
                "staircase", 9,
                "THE SAME THING. EVERY DAY.", "EVERY DAY",
                "BORING IS THE PRICE OF GREATNESS.", "PRICE OF GREATNESS",
                step_labels=["WAKE", "MOVE", "WORK", "SLEEP"],
            ),
            _s(
                "seed_tree", 9,
                "INVISIBLE REPETITION.", "INVISIBLE",
                "VISIBLE TRANSFORMATION.", "VISIBLE",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "wall", 9,
                "DISCIPLINE IS SELF-RESPECT.", "SELF-RESPECT",
                "KEEP THE PROMISE YOU MADE TO YOURSELF.", "KEEP THE PROMISE",
                caption_alt="AGAIN TODAY.",
                caption_alt_accent="AGAIN TODAY",
                obstacle_label="EXCUSES",
                goal_label="DISCIPLINE",
            ),
        ],
    },
    {
        "id": "discipline-obsession-with-craft",
        "title": "Obsession Beats Motivation",
        "theme_id": "discipline",
        "scenes": [
            _s(
                "split_race", 9,
                "MOOD COMES AND GOES. STANDARDS DON'T.", "STANDARDS DON'T",
                "DISCIPLINE IS A PROMISE, NOT A FEELING.", "PROMISE",
                variant="pullups",
                left_label="WAITING FOR MOOD",
                right_label="KEEPING THE PROMISE",
            ),
            _s(
                "climb", 9,
                "OBSESSED WITH THE DAILY GRIND.", "DAILY GRIND",
                "NOT JUST WITH THE OUTCOME.", "NOT JUST",
                slip_label="ONE MORE REP",
            ),
            _s(
                "compound", 9,
                "1% BETTER. EVERY SINGLE DAY.", "1% BETTER",
                "TINY STANDARDS. MASSIVE RESULTS.", "MASSIVE RESULTS",
                curve_label="CONSISTENT DAILY REPS",
                result_label="37x",
            ),
            _s(
                "mirror", 9,
                "ACT LIKE THE PERSON YOU WANT TO BE.", "PERSON YOU WANT TO BE",
                "THEY SHOW UP ANYWAY.", "SHOW UP ANYWAY",
                mirror_label="DISCIPLINED SELF",
            ),
        ],
    },
    {
        "id": "discipline-no-zero-days",
        "title": "No Zero Days",
        "theme_id": "discipline",
        "scenes": [
            _s(
                "split_race", 9,
                "MOOD: ZERO. DISCIPLINE: ONE.", "DISCIPLINE: ONE",
                "SHOW UP EVEN ON THE BAD DAYS.", "BAD DAYS",
                variant="pullups",
                left_label="BAD DAY",
                right_label="NO ZERO DAY",
            ),
            _s(
                "staircase", 9,
                "A SMALL DAY STILL COUNTS.", "STILL COUNTS",
                "NEVER LET THE STREAK DIE.", "STREAK",
                step_labels=["2 MIN", "1 REP", "1 PAGE", "NO ZERO"],
            ),
            _s(
                "compound", 9,
                "CONSISTENCY COMPOUNDS.", "COMPOUNDS",
                "SMALL DAYS BECOME BIG YEARS.", "BIG YEARS",
                curve_label="ONE DAY AT A TIME",
                result_label="365",
            ),
            _s(
                "seed_tree", 9,
                "THE DAYS YOU DON'T FEEL LIKE IT.", "DON'T FEEL LIKE IT",
                "BUILD THE LIFE YOU WANT.", "BUILD THE LIFE",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
        ],
    },
    {
        "id": "discipline-hype-dies-habit-lives",
        "title": "Hype Dies, Habit Lives",
        "theme_id": "discipline",
        "scenes": [
            _s(
                "wall", 9,
                "MOTIVATION IS A GUEST.", "GUEST",
                "DISCIPLINE PAYS RENT.", "PAYS RENT",
                caption_alt="MAKE A ROUTINE.",
                caption_alt_accent="MAKE A ROUTINE",
                obstacle_label="WAITING FOR MOOD",
                goal_label="SHOW UP",
            ),
            _s(
                "split_race", 9,
                "ONE FOLLOWS FEELINGS. ONE FOLLOWS A SCHEDULE.", "FOLLOWS A SCHEDULE",
                "SCHEDULES WIN.", "WIN",
                variant="pullups",
                left_label="FEELINGS",
                right_label="SCHEDULE",
            ),
            _s(
                "staircase", 9,
                "HABITS MAKE IT AUTOMATIC.", "AUTOMATIC",
                "DESIGN THE DAY. DON'T DEBATE IT.", "DESIGN THE DAY",
                step_labels=["PLAN", "TRIGGER", "REPEAT", "IDENTITY"],
            ),
            _s(
                "mirror", 9,
                "DISCIPLINE IS SELF-LOVE IN ACTION.", "SELF-LOVE IN ACTION",
                "BECOME THE ROUTINE.", "ROUTINE",
                mirror_label="THE ONE WHO SHOWS UP",
            ),
        ],
    },
    {
        "id": "discipline-over-feelings",
        "title": "Discipline Over Feelings",
        "theme_id": "discipline",
        "scenes": [
            _s(
                "split_race", 9,
                "FEELINGS CHANGE DAILY. STANDARDS DON'T.", "STANDARDS DON'T",
                "MOTIVATION IS WEATHER. DISCIPLINE IS CLIMATE.", "DISCIPLINE IS CLIMATE",
                variant="pullups",
                left_label="WEATHER",
                right_label="CLIMATE",
            ),
            _s(
                "climb", 9,
                "DO IT TIRED.", "TIRED",
                "DO IT SAD. DO IT ANYWAY.", "ANYWAY",
                caption_alt="ONE REP. ONE STEP. ONE DAY.",
                caption_alt_accent="ONE STEP",
                slip_label="DO IT TIRED",
            ),
            _s(
                "wall", 9,
                "START BEFORE YOU FEEL READY.", "BEFORE YOU FEEL READY",
                "MOTION CREATES EMOTION.", "MOTION",
                caption_alt="MOVE FIRST.",
                caption_alt_accent="MOVE FIRST",
                obstacle_label="WAITING TO FEEL READY",
                goal_label="START NOW",
            ),
            _s(
                "mindset", 9,
                "TODAY IS THE BEST TOMORROW.", "TODAY",
                "PROVE IT WITH ONE ACTION.", "ONE ACTION",
                before_text="I'LL DO IT TOMORROW",
                after_text="I DO IT TODAY",
            ),
        ],
    },
]

# ---------------------------------------------------------------------------
# Theme 3: Compounding & Invisible Work
# ---------------------------------------------------------------------------

_COMPOUNDING = [
    {
        "id": "compounding-what-people-see",
        "title": "What People See vs What They Don't",
        "theme_id": "compounding",
        "scenes": [
            _s(
                "seed_tree", 10,
                "WHAT PEOPLE SEE IS THE RESULT.", "THE RESULT",
                "WHAT THEY DON'T SEE IS THE ROOTS.", "THE ROOTS",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "compound", 9,
                "1% BETTER. EVERY DAY.", "1% BETTER",
                "SMALL CHOICES. UNFAIR RESULTS.", "UNFAIR RESULTS",
                curve_label="THE COMPOUND EFFECT",
                result_label="37x",
            ),
            _s(
                "climb", 9,
                "NOBODY SEES THE CLIMB.", "THE CLIMB",
                "EVERYONE SEES THE VIEW.", "THE VIEW",
                slip_label="KEEP CLIMBING",
            ),
            _s(
                "mirror", 8,
                "THEY CALL IT LUCK.", "LUCK",
                "YOU CALL IT TUESDAY.", "TUESDAY",
                mirror_label="YEARS OF WORK",
            ),
        ],
    },
    {
        "id": "compounding-compound-effect",
        "title": "The Compound Effect",
        "theme_id": "compounding",
        "scenes": [
            _s(
                "compound", 9,
                "TINY CHOICES. UNFAIR RESULTS.", "UNFAIR RESULTS",
                "THE COMPOUND EFFECT IS REAL.", "COMPOUND EFFECT",
                curve_label="1% BETTER DAILY",
                result_label="37x",
            ),
            _s(
                "staircase", 9,
                "SMALL ACTIONS. STACKED.", "STACKED",
                "THE BORING PART IS THE MAGIC.", "MAGIC",
                step_labels=["DAY 1", "DAY 10", "DAY 100", "DAY 365"],
            ),
            _s(
                "seed_tree", 9,
                "GROWTH IS SLOW FIRST.", "SLOW FIRST",
                "THEN IT'S SUDDEN.", "SUDDEN",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "climb", 9,
                "STAY IN THE GAME LONGER.", "STAY IN THE GAME",
                "TIME IS THE ULTIMATE MULTIPLIER.", "TIME",
                slip_label="STAY IN IT",
            ),
        ],
    },
    {
        "id": "compounding-invisible-work",
        "title": "Invisible Work",
        "theme_id": "compounding",
        "scenes": [
            _s(
                "seed_tree", 9,
                "SOMEONE IS WATERING IN THE DARK.", "IN THE DARK",
                "SO THE TREE CAN STAND IN THE LIGHT.", "IN THE LIGHT",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "split_race", 9,
                "ONE SHOWS THE WIN. ONE SHOWS THE WORK.", "SHOWS THE WORK",
                "BOTH EXIST. ONLY ONE IS SEEN.", "ONLY ONE IS SEEN",
                variant="painters",
                left_label="THE HIGHLIGHT",
                right_label="THE HIDDEN WORK",
                left_counter="#1",
                right_counter="#20",
            ),
            _s(
                "compound", 9,
                "THE WORK YOU HIDE TODAY.", "HIDE TODAY",
                "BE THE RESULT YOU SHOW TOMORROW.", "SHOW TOMORROW",
                curve_label="HIDDEN DAILY WORK",
                result_label="37x",
            ),
            _s(
                "mirror", 9,
                "BECOME THE WORK.", "THE WORK",
                "THE WORK BECOMES THE PERSON.", "THE PERSON",
                mirror_label="THE YEARS BEHIND IT",
            ),
        ],
    },
    {
        "id": "compounding-patience-strategy",
        "title": "Patience Is Strategy",
        "theme_id": "compounding",
        "scenes": [
            _s(
                "seed_tree", 9,
                "PATIENCE IS NOT WAITING.", "NOT WAITING",
                "IT'S WATERING WHEN NO ONE CLAPS.", "NO ONE CLAPS",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "compound", 9,
                "COMPOUND INTEREST OF HABITS.", "COMPOUND INTEREST",
                "ONE MORE REP. ONE MORE PAGE. ONE MORE DAY.", "ONE MORE DAY",
                curve_label="HABITS COMPOUND",
                result_label="37x",
            ),
            _s(
                "climb", 9,
                "SLOW PROGRESS IS STILL PROGRESS.", "STILL PROGRESS",
                "KEEP THE FAITH. KEEP THE WORK.", "KEEP THE WORK",
                slip_label="SLOW IS OK",
            ),
            _s(
                "staircase", 9,
                "TRUST THE PROCESS.", "PROCESS",
                "THE TREE DOESN'T GROW IN A DAY.", "IN A DAY",
                step_labels=["SOW", "WAIT", "WATER", "REAP"],
            ),
        ],
    },
    {
        "id": "compounding-hidden-grind",
        "title": "The Hidden Grind",
        "theme_id": "compounding",
        "scenes": [
            _s(
                "seed_tree", 9,
                "WHAT PEOPLE DON'T SEE", "DON'T SEE",
                "THE EARLY MORNINGS. THE REPEATS. THE DOUBT.", "THE REPEATS",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "compound", 9,
                "THE GRIND IS INVISIBLE.", "INVISIBLE",
                "THE GROWTH IS LOUD.", "LOUD",
                curve_label="INVISIBLE GRIND",
                result_label="37x",
            ),
            _s(
                "split_race", 9,
                "ONE TALKS ABOUT THE GOAL. ONE WORKS IN SILENCE.", "WORKS IN SILENCE",
                "LET THE RESULTS SPEAK.", "RESULTS SPEAK",
                variant="painters",
                left_label="TALKS ABOUT IT",
                right_label="WORKS IN SILENCE",
                left_counter="#1",
                right_counter="#20",
            ),
            _s(
                "mirror", 9,
                "WIN IN THE DARK.", "IN THE DARK",
                "SHINE IN THE LIGHT.", "IN THE LIGHT",
                mirror_label="PROOF IN PRIVATE",
            ),
        ],
    },
    {
        "id": "compounding-small-wins-stack",
        "title": "Small Wins Stack",
        "theme_id": "compounding",
        "scenes": [
            _s(
                "staircase", 9,
                "SMALL WINS STACK LOUD.", "STACK LOUD",
                "NEVER DISCOUNT A SMALL DAY.", "SMALL DAY",
                step_labels=["1 PAGE", "1 REP", "1 CALL", "1 DAY"],
            ),
            _s(
                "compound", 9,
                "SMALL WINS. COMPOUNDED.", "COMPOUNDED",
                "THE STACK BECOMES A MOUNTAIN.", "MOUNTAIN",
                curve_label="SMALL WINS STACKED",
                result_label="37x",
            ),
            _s(
                "seed_tree", 9,
                "ROOTS BEFORE FRUIT.", "ROOTS",
                "WORK BEFORE WIN.", "WORK",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
            _s(
                "climb", 9,
                "ONE DAY IT WILL LOOK EASY.", "LOOK EASY",
                "THAT DAY IS BUILT TODAY.", "BUILT TODAY",
                slip_label="BUILD TODAY",
            ),
        ],
    },
]

# ---------------------------------------------------------------------------
# Theme 4: Mindset & Comfort Zone
# ---------------------------------------------------------------------------

_MINDSET = [
    {
        "id": "mindset-act-like-made-it",
        "title": "Act Like You've Already Made It",
        "theme_id": "mindset",
        "scenes": [
            _s(
                "mirror", 9,
                "BE DELUSIONAL.", "DELUSIONAL",
                "ACT LIKE YOU'VE ALREADY MADE IT.", "ALREADY MADE IT",
                mirror_label="ALREADY MADE IT",
            ),
            _s(
                "comfort_zone", 10,
                "COMFORT ZONE OR GROWTH ZONE?", "GROWTH ZONE",
                "YOU CAN'T STAY IN BOTH.", "CAN'T STAY",
                comfort_label="COMFORT ZONE",
                risk_label="RISK",
                plant_label="GROWTH",
            ),
            _s(
                "mindset", 9,
                "TALK TO YOURSELF LIKE A COACH.", "LIKE A COACH",
                "NOT LIKE AN ENEMY.", "AN ENEMY",
                before_text="I CAN'T DO IT",
                after_text="I CAN DO IT",
            ),
            _s(
                "climb", 8,
                "WALK LIKE THE PERSON YOU'RE BECOMING.", "YOU'RE BECOMING",
                "THE MIRROR FOLLOWS THE STEPS.", "FOLLOWS THE STEPS",
                slip_label="KEEP WALKING",
            ),
        ],
    },
    {
        "id": "mindset-comfort-zone-kills",
        "title": "Comfort Zone Kills Potential",
        "theme_id": "mindset",
        "scenes": [
            _s(
                "comfort_zone", 10,
                "COMFORT ZONE.", "COMFORT",
                "WHERE DREAMS GO TO SLEEP.", "GO TO SLEEP",
                caption_alt="CHOOSE RISK.",
                caption_alt_accent="CHOOSE RISK",
                comfort_label="COMFORT ZONE",
                risk_label="GROWTH",
                plant_label="POTENTIAL",
            ),
            _s(
                "wall", 9,
                "FEAR IS A COMPASS.", "COMPASS",
                "IT POINTS WHERE YOU NEED TO GO.", "NEED TO GO",
                caption_alt="MOVE TOWARD IT.",
                caption_alt_accent="MOVE TOWARD IT",
                obstacle_label="FEAR OF FAILURE",
                goal_label="GROWTH",
            ),
            _s(
                "climb", 9,
                "DO THE SCARY THING.", "SCARY THING",
                "CONFIDENCE IS BUILT ON PROOF.", "BUILT ON PROOF",
                caption_alt="ONE STEP AT A TIME.",
                caption_alt_accent="ONE STEP",
                slip_label="SCARY = GROWING",
            ),
            _s(
                "mirror", 8,
                "ACT BRAVE FIRST.", "ACT BRAVE",
                "FEEL BRAVE LATER.", "FEEL BRAVE",
                mirror_label="ALREADY BRAVE",
            ),
        ],
    },
    {
        "id": "mindset-fear-green-light",
        "title": "Fear Is a Green Light",
        "theme_id": "mindset",
        "scenes": [
            _s(
                "wall", 9,
                "FEAR MEANS YOU'RE CLOSE.", "CLOSE",
                "PUSH THROUGH IT.", "PUSH THROUGH",
                caption_alt="CONFRONT IT.",
                caption_alt_accent="CONFRONT IT",
                obstacle_label="FEAR",
                goal_label="FREEDOM",
            ),
            _s(
                "comfort_zone", 9,
                "THE OTHER SIDE OF FEAR.", "OTHER SIDE",
                "IS THE LIFE YOU WANT.", "LIFE YOU WANT",
                comfort_label="SAFE",
                risk_label="FEAR",
                plant_label="FREEDOM",
            ),
            _s(
                "climb", 9,
                "CONFRONT WHAT SCARES YOU.", "CONFRONT",
                "IT SHRINKS WHEN YOU MOVE.", "WHEN YOU MOVE",
                slip_label="KEEP MOVING",
            ),
            _s(
                "mirror", 9,
                "YOU SURVIVE THE THING.", "SURVIVE",
                "THEN YOU BECOME THE THING.", "BECOME THE THING",
                mirror_label="STRONGER THAN FEAR",
            ),
        ],
    },
    {
        "id": "mindset-self-belief-decision",
        "title": "Self-Belief Is a Decision",
        "theme_id": "mindset",
        "scenes": [
            _s(
                "mirror", 9,
                "SELF-BELIEF IS A DECISION.", "DECISION",
                "NOT A MOOD. PRACTICE IT.", "PRACTICE IT",
                mirror_label="I TRUST MYSELF",
            ),
            _s(
                "mindset", 9,
                "CHANGE THE SENTENCE.", "CHANGE",
                "CHANGE THE LIFE.", "CHANGE THE LIFE",
                before_text="MAYBE I CAN'T",
                after_text="I'LL LEARN HOW",
            ),
            _s(
                "wall", 9,
                "TRUST IS BUILT.", "BUILT",
                "ONE KEPT PROMISE AT A TIME.", "KEPT PROMISE",
                caption_alt="START WITH TODAY.",
                caption_alt_accent="START WITH TODAY",
                obstacle_label="SELF-DOUBT",
                goal_label="SELF-TRUST",
            ),
            _s(
                "staircase", 9,
                "BELIEF IS A BYPRODUCT.", "BYPRODUCT",
                "OF KEEPING YOUR WORD.", "KEEPING YOUR WORD",
                step_labels=["TRY", "FAIL", "LEARN", "BELIEVE"],
            ),
        ],
    },
    {
        "id": "mindset-risk-feels-losing",
        "title": "Risk Feels Like Losing",
        "theme_id": "mindset",
        "scenes": [
            _s(
                "comfort_zone", 9,
                "SAFE FEELS GOOD.", "SAFE",
                "UNTIL IT STARTS TO SHRINK YOU.", "SHRINK YOU",
                comfort_label="COMFORT ZONE",
                risk_label="RISK",
                plant_label="GROWTH",
            ),
            _s(
                "wall", 9,
                "ASK A BETTER QUESTION.", "BETTER QUESTION",
                "FEAR ASKS. COURAGE ANSWERS.", "COURAGE ANSWERS",
                caption_alt="TAKE THE LEAP.",
                caption_alt_accent="TAKE THE LEAP",
                obstacle_label="WHAT IF I FAIL?",
                goal_label="WHAT IF I GROW?",
            ),
            _s(
                "climb", 9,
                "THE RISK IS THE PATH.", "THE PATH",
                "THE FALL IS THE LESSON.", "THE LESSON",
                slip_label="LEARN AND CLIMB",
            ),
            _s(
                "seed_tree", 9,
                "PLANT IT OUTSIDE THE WALL.", "OUTSIDE THE WALL",
                "GROWTH NEEDS OPEN GROUND.", "OPEN GROUND",
                seen_label="WHAT PEOPLE SEE",
                unseen_label="WHAT PEOPLE DON'T SEE",
            ),
        ],
    },
    {
        "id": "mindset-become-the-person",
        "title": "Become The New You",
        "theme_id": "mindset",
        "scenes": [
            _s(
                "mirror", 9,
                "NEW LIFE NEEDS A NEW YOU.", "NEW YOU",
                "ACT LIKE IT UNTIL YOU BECOME IT.", "BECOME IT",
                mirror_label="NEW IDENTITY",
            ),
            _s(
                "comfort_zone", 9,
                "LEAVE THE OLD BOX.", "OLD BOX",
                "YOU OUTGROW IT. LET IT GO.", "LET IT GO",
                comfort_label="OLD BOX",
                risk_label="NEW LIFE",
                plant_label="BECOMING",
            ),
            _s(
                "staircase", 9,
                "IDENTITY IS BUILT IN SMALL ACTS.", "SMALL ACTS",
                "NOT IN ONE BIG MOMENT.", "ONE BIG MOMENT",
                step_labels=["LITTLE", "DAILY", "BORING", "BECOMING"],
            ),
            _s(
                "mindset", 9,
                "TELL A BIGGER STORY.", "BIGGER STORY",
                "THEN LIVE IT EVERY DAY.", "LIVE IT",
                before_text="THAT'S NOT ME",
                after_text="THAT'S ME NOW",
            ),
        ],
    },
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
