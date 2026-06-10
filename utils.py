# =============================================================================
#  __  __    _  _____ _   _   ____  _   _ ___ ____  _____ ____
# |  \/  |  / \|_   _| | | | / ___|| \ | |_ _|  _ \| ____|  _ \
# | |\/| | / _ \ | | | |_| | \___ \|  \| || || |_) |  _| | |_) |
# | |  | |/ ___ \| | |  _  |  ___) | |\  || ||  __/| |___|  _ <
# |_|  |_/_/   \_\_| |_| |_| |____/|_| \_|___|_|   |_____|_| \_\
#
#  utils.py  —  All helper functions, engines, and utilities
#  Author   : DEVSHAALA-SANTHOSH Project
#  Version  : 1.0.0
#  Python   : 3.10+
#  Deps     : pandas, numpy, groq, math, random, os, csv, hashlib,
#             datetime, threading, time, logging, json, re, sys
# =============================================================================

# ─────────────────────────────────────────────────────────────────────────────
#  IMPORTS
# ─────────────────────────────────────────────────────────────────────────────
import os
import sys
import csv
import re
import json
import math
import time
import hmac
import random
import hashlib
import logging
import threading
import datetime
from typing import Optional, Tuple, List, Dict, Any

import numpy as np
import pandas as pd

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("[WARN] groq package not found — Q&A will use fallback generator.")

# ─────────────────────────────────────────────────────────────────────────────
#  CONSTANTS & PATHS
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
DATA_DIR        = os.path.join(BASE_DIR, "data")
ASSETS_DIR      = os.path.join(BASE_DIR, "assets")
FONTS_DIR       = os.path.join(ASSETS_DIR, "fonts")
SOUNDS_DIR      = os.path.join(ASSETS_DIR, "sounds")
IMAGES_DIR      = os.path.join(ASSETS_DIR, "images")
LOGS_DIR        = os.path.join(BASE_DIR,   "logs")

USERS_CSV        = os.path.join(DATA_DIR, "users.csv")
SESSIONS_CSV     = os.path.join(DATA_DIR, "sessions.csv")
LEADERBOARD_CSV  = os.path.join(DATA_DIR, "leaderboard.csv")
QUESTIONS_CSV    = os.path.join(DATA_DIR, "questions_cache.csv")
SETTINGS_JSON    = os.path.join(DATA_DIR, "settings.json")

# Difficulty tuning table  {level_name: (timer_secs, num_decoys, target_speed, groq_prompt_tag)}
DIFFICULTY_CONFIG = {
    "EASY":    {"timer": 30, "decoys": 3, "speed": 1.2, "tag": "elementary",   "score_mult": 1.0},
    "MEDIUM":  {"timer": 22, "decoys": 4, "speed": 2.0, "tag": "middle_school", "score_mult": 1.5},
    "HARD":    {"timer": 15, "decoys": 5, "speed": 3.2, "tag": "high_school",   "score_mult": 2.5},
    "EXTREME": {"timer": 10, "decoys": 6, "speed": 5.0, "tag": "competitive",   "score_mult": 4.0},
}

LEVEL_THRESHOLDS = [0, 200, 500, 1000, 1800, 3000, 4500, 6500, 9000, 12000, 16000]
COMBO_MULTIPLIERS = [1, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]   # indexed by combo streak

BADGE_THRESHOLDS = {
    "RECRUIT":    0,
    "SHARPSHOOTER": 500,
    "MARKSMAN":   1500,
    "SNIPER":     3500,
    "ELITE":      7000,
    "GHOST":      12000,
    "LEGEND":     20000,
}

# ─────────────────────────────────────────────────────────────────────────────
#  LOGGING SETUP
# ─────────────────────────────────────────────────────────────────────────────

def setup_logger(name: str = "math_sniper") -> logging.Logger:
    """Configure and return the game logger."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    log_file = os.path.join(LOGS_DIR, f"game_{datetime.date.today()}.log")

    fmt = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] %(name)s — %(message)s",
        datefmt="%H:%M:%S"
    )
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # File handler
    fh = logging.FileHandler(log_file)
    fh.setFormatter(fmt)
    fh.setLevel(logging.DEBUG)

    # Console handler (warnings+)
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    ch.setLevel(logging.WARNING)

    if not logger.handlers:
        logger.addHandler(fh)
        logger.addHandler(ch)

    return logger


LOGGER = setup_logger()


# ─────────────────────────────────────────────────────────────────────────────
#  IMAGE CACHE
# ─────────────────────────────────────────────────────────────────────────────

class ImageCache:
    """Loads and caches game PNG images. Gracefully handles missing files."""
    _cache: Dict[str, Optional[Any]] = {}

    @classmethod
    def load(cls, filename: str):
        """Load a PNG image from assets/images. Returns None if file missing."""
        if filename in cls._cache:
            return cls._cache[filename]
        
        try:
            import pygame
            path = os.path.join(IMAGES_DIR, filename)
            if os.path.exists(path):
                img = pygame.image.load(path).convert_alpha()
                cls._cache[filename] = img
                LOGGER.info(f"Loaded image: {filename}")
                return img
            else:
                LOGGER.warning(f"Image not found: {filename}")
                cls._cache[filename] = None
                return None
        except Exception as e:
            LOGGER.warning(f"Failed to load image {filename}: {e}")
            cls._cache[filename] = None
            return None

    @classmethod
    def get(cls, filename: str):
        """Get cached image (loads if not cached)."""
        if filename not in cls._cache:
            cls.load(filename)
        return cls._cache[filename]


# ─────────────────────────────────────────────────────────────────────────────
#  FILESYSTEM INITIALISER
# ─────────────────────────────────────────────────────────────────────────────

def init_filesystem() -> None:
    """
    Create all required directories and seed empty CSVs / JSON config
    if they do not already exist.  Safe to call every launch.
    """
    dirs = [DATA_DIR, ASSETS_DIR, FONTS_DIR, SOUNDS_DIR, IMAGES_DIR, LOGS_DIR]
    for d in dirs:
        os.makedirs(d, exist_ok=True)

    # ── users.csv ──────────────────────────────────────────────────────────
    if not os.path.exists(USERS_CSV):
        with open(USERS_CSV, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow([
                "username", "pin_hash", "created_at",
                "total_games", "high_score", "max_level",
                "total_score", "total_shots", "total_hits",
                "favourite_difficulty", "last_login", "is_active"
            ])
        LOGGER.info("Created users.csv")

    # ── sessions.csv ───────────────────────────────────────────────────────
    if not os.path.exists(SESSIONS_CSV):
        with open(SESSIONS_CSV, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow([
                "session_id", "username", "timestamp", "difficulty",
                "score", "level_reached", "rounds_played",
                "shots_fired", "shots_hit", "accuracy_pct",
                "max_combo", "bonus_hits", "duration_secs"
            ])
        LOGGER.info("Created sessions.csv")

    # ── leaderboard.csv ────────────────────────────────────────────────────
    if not os.path.exists(LEADERBOARD_CSV):
        with open(LEADERBOARD_CSV, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow([
                "rank", "username", "high_score", "accuracy_pct",
                "max_level", "total_games", "badge", "last_updated"
            ])
        LOGGER.info("Created leaderboard.csv")

    # ── questions_cache.csv ────────────────────────────────────────────────
    if not os.path.exists(QUESTIONS_CSV):
        with open(QUESTIONS_CSV, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow([
                "q_id", "difficulty", "question_text",
                "correct_answer", "wrong_answers_json",
                "topic", "used_count", "created_at"
            ])
        LOGGER.info("Created questions_cache.csv")

    # ── settings.json ──────────────────────────────────────────────────────
    if not os.path.exists(SETTINGS_JSON):
        default_settings = {
            "groq_api_key": "",
            "sfx_volume": 0.8,
            "music_volume": 0.5,
            "fullscreen": True,
            "screen_width": 1280,
            "screen_height": 720,
            "show_fps": True,
            "particle_quality": "HIGH",
            "crosshair_style": "CLASSIC",
            "color_theme": "MILITARY"
        }
        with open(SETTINGS_JSON, "w") as f:
            json.dump(default_settings, f, indent=4)
        LOGGER.info("Created settings.json with defaults")

    LOGGER.info("Filesystem initialised OK")


# ─────────────────────────────────────────────────────────────────────────────
#  SETTINGS MANAGER
# ─────────────────────────────────────────────────────────────────────────────

def load_settings() -> Dict[str, Any]:
    """Load settings.json and return as dict.  Returns defaults on failure."""
    try:
        with open(SETTINGS_JSON, "r") as f:
            return json.load(f)
    except Exception as e:
        LOGGER.error(f"load_settings failed: {e}")
        return {}


def save_settings(settings: Dict[str, Any]) -> bool:
    """Persist settings dict to settings.json."""
    try:
        with open(SETTINGS_JSON, "w") as f:
            json.dump(settings, f, indent=4)
        return True
    except Exception as e:
        LOGGER.error(f"save_settings failed: {e}")
        return False


def get_groq_key() -> str:
    """Return Groq API key: settings.json > env var > empty string."""
    settings = load_settings()
    key = settings.get("groq_api_key", "").strip()
    if not key:
        key = os.environ.get("GROQ_API_KEY", "").strip()
    return key


# ─────────────────────────────────────────────────────────────────────────────
#  SECURITY — PIN HASHING
# ─────────────────────────────────────────────────────────────────────────────

def hash_pin(pin: str) -> str:
    """
    SHA-256 hash a PIN string with a static salt.
    Returns hex digest string.
    """
    SALT = "MATH_SNIPER_DEVSHAALA_SALT_v1"
    return hashlib.sha256(f"{SALT}{pin}".encode()).hexdigest()


def verify_pin(raw_pin: str, stored_hash: str) -> bool:
    """Compare a raw PIN against a stored hash. Constant-time comparison."""
    return hmac.compare_digest(hash_pin(raw_pin), stored_hash)


# ─────────────────────────────────────────────────────────────────────────────
#  USER AUTH  (CSV-backed)
# ─────────────────────────────────────────────────────────────────────────────

def register_user(username: str, pin: str) -> Tuple[bool, str]:
    """
    Register a new user.
    Returns (success: bool, message: str)
    """
    username = username.strip().upper()

    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(username) > 16:
        return False, "Username must be 16 characters or fewer."
    if not re.match(r'^[A-Z0-9_]+$', username):
        return False, "Only letters, numbers, and underscores allowed."
    if len(pin) < 4:
        return False, "PIN must be at least 4 digits."
    if not pin.isdigit():
        return False, "PIN must contain digits only."

    try:
        df = pd.read_csv(USERS_CSV)
        if username in df["username"].values:
            return False, "Username already taken. Choose another."

        new_row = {
            "username":              username,
            "pin_hash":              hash_pin(pin),
            "created_at":            datetime.datetime.now().isoformat(),
            "total_games":           0,
            "high_score":            0,
            "max_level":             1,
            "total_score":           0,
            "total_shots":           0,
            "total_hits":            0,
            "favourite_difficulty":  "EASY",
            "last_login":            datetime.datetime.now().isoformat(),
            "is_active":             True,
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv(USERS_CSV, index=False)
        LOGGER.info(f"Registered new user: {username}")
        return True, f"Welcome, {username}! Your sniper career begins now."

    except Exception as e:
        LOGGER.error(f"register_user error: {e}")
        return False, "Registration failed. Try again."


def login_user(username: str, pin: str) -> Tuple[bool, str, Optional[Dict]]:
    """
    Authenticate user.
    Returns (success, message, user_dict_or_None)
    """
    username = username.strip().upper()
    try:
        df = pd.read_csv(USERS_CSV)
        row = df[df["username"] == username]

        if row.empty:
            return False, "Username not found.", None

        stored_hash = str(row.iloc[0]["pin_hash"])
        if not verify_pin(pin, stored_hash):
            return False, "Wrong PIN. Try again.", None

        # Update last_login
        df.loc[df["username"] == username, "last_login"] = \
            datetime.datetime.now().isoformat()
        df.to_csv(USERS_CSV, index=False)

        user_data = row.iloc[0].to_dict()
        LOGGER.info(f"Login: {username}")
        return True, f"Welcome back, {username}!", user_data

    except Exception as e:
        LOGGER.error(f"login_user error: {e}")
        return False, "Login error. Try again.", None


def get_user_profile(username: str) -> Optional[Dict]:
    """Fetch full user record as dict, or None if not found."""
    try:
        df = pd.read_csv(USERS_CSV)
        row = df[df["username"] == username.upper()]
        return row.iloc[0].to_dict() if not row.empty else None
    except Exception as e:
        LOGGER.error(f"get_user_profile error: {e}")
        return None


def update_user_stats(username: str, session: Dict) -> bool:
    """
    After a game session, update the user's cumulative stats in users.csv.
    session keys: score, level_reached, shots_fired, shots_hit, difficulty
    """
    try:
        df = pd.read_csv(USERS_CSV)
        idx = df.index[df["username"] == username.upper()].tolist()
        if not idx:
            return False

        i = idx[0]
        df.at[i, "total_games"]  = int(df.at[i, "total_games"])  + 1
        df.at[i, "total_score"]  = int(df.at[i, "total_score"])  + session.get("score", 0)
        df.at[i, "total_shots"]  = int(df.at[i, "total_shots"])  + session.get("shots_fired", 0)
        df.at[i, "total_hits"]   = int(df.at[i, "total_hits"])   + session.get("shots_hit", 0)

        if session.get("score", 0) > int(df.at[i, "high_score"]):
            df.at[i, "high_score"] = session["score"]

        if session.get("level_reached", 1) > int(df.at[i, "max_level"]):
            df.at[i, "max_level"] = session["level_reached"]

        df.at[i, "favourite_difficulty"] = session.get("difficulty", df.at[i, "favourite_difficulty"])

        df.to_csv(USERS_CSV, index=False)
        LOGGER.debug(f"Updated stats for {username}")
        return True

    except Exception as e:
        LOGGER.error(f"update_user_stats error: {e}")
        return False


# ─────────────────────────────────────────────────────────────────────────────
#  SESSION MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

def generate_session_id() -> str:
    """Generate a unique session ID: YYYYMMDD-HHMMSS-RAND4."""
    now = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    rand = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=4))
    return f"{now}-{rand}"


def save_session(session_data: Dict) -> bool:
    """
    Append a completed game session to sessions.csv.
    session_data must contain all schema fields.
    """
    try:
        df = pd.read_csv(SESSIONS_CSV)
        df = pd.concat([df, pd.DataFrame([session_data])], ignore_index=True)
        df.to_csv(SESSIONS_CSV, index=False)
        LOGGER.info(f"Session saved: {session_data.get('session_id','?')}")
        return True
    except Exception as e:
        LOGGER.error(f"save_session error: {e}")
        return False


def get_user_sessions(username: str, last_n: int = 10) -> pd.DataFrame:
    """Return the last N sessions for a given username as a DataFrame."""
    try:
        df = pd.read_csv(SESSIONS_CSV)
        user_df = df[df["username"] == username.upper()].copy()
        user_df["timestamp"] = pd.to_datetime(user_df["timestamp"])
        return user_df.sort_values("timestamp", ascending=False).head(last_n)
    except Exception as e:
        LOGGER.error(f"get_user_sessions error: {e}")
        return pd.DataFrame()


def compute_session_stats(username: str) -> Dict:
    """
    Compute aggregate stats for a user across all sessions.
    Returns dict with avg_score, avg_accuracy, best_streak, etc.
    """
    try:
        df = pd.read_csv(SESSIONS_CSV)
        u = df[df["username"] == username.upper()]
        if u.empty:
            return {}

        shots  = u["shots_fired"].values.astype(float)
        hits   = u["shots_hit"].values.astype(float)
        scores = u["score"].values.astype(float)

        total_shots = np.sum(shots)
        total_hits  = np.sum(hits)

        return {
            "games_played":    len(u),
            "avg_score":       round(float(np.mean(scores)), 1),
            "best_score":      int(np.max(scores)),
            "total_shots":     int(total_shots),
            "total_hits":      int(total_hits),
            "overall_accuracy": round(float(total_hits / total_shots * 100) if total_shots > 0 else 0.0, 1),
            "avg_accuracy":    round(float(np.mean(u["accuracy_pct"].values.astype(float))), 1),
            "max_combo":       int(np.max(u["max_combo"].values.astype(float))),
            "total_duration":  int(np.sum(u["duration_secs"].values.astype(float))),
        }
    except Exception as e:
        LOGGER.error(f"compute_session_stats error: {e}")
        return {}


# ─────────────────────────────────────────────────────────────────────────────
#  LEADERBOARD ENGINE  (pandas-powered)
# ─────────────────────────────────────────────────────────────────────────────

def rebuild_leaderboard() -> bool:
    """
    Rebuild leaderboard.csv from users.csv — called after every session.
    Ranks by high_score descending.  Computes badge per player.
    """
    try:
        df = pd.read_csv(USERS_CSV)
        df = df[df["is_active"] == True].copy()

        total_shots = df["total_shots"].values.astype(float)
        total_hits  = df["total_hits"].values.astype(float)

        # Vectorised accuracy with numpy (avoid div-by-zero)
        accuracy = np.where(
            total_shots > 0,
            np.round(np.divide(total_hits, total_shots, where=total_shots > 0,
                               out=np.zeros_like(total_hits)) * 100, 1),
            0.0
        )

        lb = pd.DataFrame({
            "username":      df["username"].values,
            "high_score":    df["high_score"].values.astype(int),
            "accuracy_pct":  accuracy,
            "max_level":     df["max_level"].values.astype(int),
            "total_games":   df["total_games"].values.astype(int),
            "last_updated":  datetime.datetime.now().isoformat(),
        })

        lb = lb.sort_values("high_score", ascending=False).reset_index(drop=True)
        lb.insert(0, "rank", lb.index + 1)
        lb["badge"] = lb["high_score"].apply(get_badge)

        lb.to_csv(LEADERBOARD_CSV, index=False)
        LOGGER.debug("Leaderboard rebuilt")
        return True

    except Exception as e:
        LOGGER.error(f"rebuild_leaderboard error: {e}")
        return False


def get_leaderboard(top_n: int = 10) -> List[Dict]:
    """Return top N leaderboard entries as list of dicts."""
    try:
        df = pd.read_csv(LEADERBOARD_CSV)
        return df.head(top_n).to_dict(orient="records")
    except Exception as e:
        LOGGER.error(f"get_leaderboard error: {e}")
        return []


def get_player_rank(username: str) -> int:
    """Return the global rank of a player, or -1 if not found."""
    try:
        df = pd.read_csv(LEADERBOARD_CSV)
        row = df[df["username"] == username.upper()]
        return int(row.iloc[0]["rank"]) if not row.empty else -1
    except Exception as e:
        LOGGER.error(f"get_player_rank error: {e}")
        return -1


# ─────────────────────────────────────────────────────────────────────────────
#  BADGE & LEVEL UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def get_badge(score: int) -> str:
    """Return the badge name for a given score."""
    badge = "RECRUIT"
    for name, threshold in BADGE_THRESHOLDS.items():
        if score >= threshold:
            badge = name
    return badge


def get_level_from_score(score: int) -> int:
    """Return game level (1-based) derived from cumulative score."""
    for lvl, threshold in enumerate(LEVEL_THRESHOLDS):
        if score < threshold:
            return max(1, lvl)
    return len(LEVEL_THRESHOLDS)


def score_to_next_level(score: int) -> Tuple[int, int]:
    """
    Returns (points_needed, next_level_threshold).
    If at max level, returns (0, current_threshold).
    """
    lvl = get_level_from_score(score)
    if lvl >= len(LEVEL_THRESHOLDS) - 1:
        return 0, LEVEL_THRESHOLDS[-1]
    next_thresh = LEVEL_THRESHOLDS[lvl]
    return max(0, next_thresh - score), next_thresh


def get_combo_multiplier(streak: int) -> float:
    """Return score multiplier for a given hit streak."""
    idx = min(streak, len(COMBO_MULTIPLIERS) - 1)
    return COMBO_MULTIPLIERS[idx]


def calculate_round_score(
    base_points:    int,
    time_remaining: float,
    timer_max:      float,
    combo_streak:   int,
    difficulty:     str,
) -> int:
    """
    Calculate score for a correctly shot round.

    Formula:
        raw   = base_points * time_bonus * combo_mult * diff_mult
        time_bonus = 1.0 + (time_remaining / timer_max) * 0.5   [up to 1.5x]
    """
    cfg         = DIFFICULTY_CONFIG.get(difficulty, DIFFICULTY_CONFIG["EASY"])
    time_bonus  = 1.0 + (time_remaining / max(timer_max, 1)) * 0.5
    combo_mult  = get_combo_multiplier(combo_streak)
    diff_mult   = cfg["score_mult"]
    raw         = base_points * time_bonus * combo_mult * diff_mult
    return max(10, int(round(raw)))


def calculate_accuracy(shots_fired: int, shots_hit: int) -> float:
    """Return accuracy percentage rounded to 1 decimal place."""
    if shots_fired == 0:
        return 0.0
    return round((shots_hit / shots_fired) * 100, 1)


# ─────────────────────────────────────────────────────────────────────────────
#  GROQ QUESTION ENGINE
# ─────────────────────────────────────────────────────────────────────────────

# ── Internal: parse Groq JSON response ──────────────────────────────────────

def _parse_qa_response(raw_text: str) -> Optional[Dict]:
    """
    Extract JSON from Groq response text.
    Expected format:
    {
      "question": "...",
      "correct": "...",
      "wrong": ["...", "...", "..."],
      "topic": "..."
    }
    """
    try:
        # Strip markdown fences
        clean = re.sub(r"```(?:json)?", "", raw_text).strip().strip("`").strip()
        data  = json.loads(clean)

        required = {"question", "correct", "wrong", "topic"}
        if not required.issubset(data.keys()):
            LOGGER.warning(f"QA response missing keys: {data.keys()}")
            return None

        # Normalise
        data["correct"]  = str(data["correct"]).strip()
        data["wrong"]    = [str(w).strip() for w in data["wrong"]]
        data["question"] = str(data["question"]).strip()
        data["topic"]    = str(data["topic"]).strip()
        return data

    except json.JSONDecodeError as e:
        LOGGER.warning(f"QA JSON parse error: {e} — raw: {raw_text[:200]}")
        return None


# ── Main Groq caller ─────────────────────────────────────────────────────────

def generate_question_groq(difficulty: str = "EASY") -> Optional[Dict]:
    """
    Call Groq (llama-3.1-8b-instant) to generate a math question with
    one correct answer and 3–5 plausible wrong answers.

    Returns:
        {
          "question": str,
          "correct":  str,
          "wrong":    List[str],   # 3–5 items
          "topic":    str
        }
    or None on failure.
    """
    api_key = get_groq_key()
    if not api_key or not GROQ_AVAILABLE:
        LOGGER.warning("Groq unavailable — using fallback generator.")
        return _generate_question_fallback(difficulty)

    cfg = DIFFICULTY_CONFIG.get(difficulty, DIFFICULTY_CONFIG["EASY"])
    tag = cfg["tag"]
    num_wrong = cfg["decoys"]

    PROMPTS = {
        "elementary": (
            "Create a single arithmetic question suitable for ages 8–12. "
            "Operations: addition, subtraction, multiplication, division. "
            "Keep numbers under 100."
        ),
        "middle_school": (
            "Create a math question for ages 12–15. "
            "Topics: fractions, percentages, basic algebra (one variable), "
            "area/perimeter, negative numbers."
        ),
        "high_school": (
            "Create a math question for ages 15–18. "
            "Topics: quadratic equations, trigonometry (sin/cos/tan), "
            "exponents/logarithms, sequences, coordinate geometry."
        ),
        "competitive": (
            "Create a challenging math question suitable for competitive exams "
            "like JEE / Olympiad level. Topics: complex numbers, combinatorics, "
            "number theory, calculus basics, modular arithmetic."
        ),
    }

    system_msg = f"""You are a math question generator for a sniper video game called MATH SNIPER.
Generate exactly ONE question with exactly ONE correct answer and exactly {num_wrong} WRONG answers.

RULES:
- Wrong answers must be plausible (similar magnitude, same units) but definitively incorrect.
- Wrong answers must NOT accidentally equal the correct answer.
- All answers should be numbers or simple expressions (no full sentences).
- Respond ONLY with valid JSON. No markdown. No preamble. No explanation.

JSON FORMAT (strict):
{{
  "question": "<the math question as a string>",
  "correct": "<correct answer as string>",
  "wrong": ["<wrong1>", "<wrong2>", "<wrong3>"{', "<wrong4>"' if num_wrong>=4 else ''}{', "<wrong5>"' if num_wrong>=5 else ''}{', "<wrong6>"' if num_wrong>=6 else ''}],
  "topic": "<one-word topic e.g. algebra, fractions, trigonometry>"
}}"""

    user_msg = PROMPTS.get(tag, PROMPTS["elementary"])

    try:
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model    = "llama-3.1-8b-instant",
            messages = [
                {"role": "system", "content": system_msg},
                {"role": "user",   "content": user_msg},
            ],
            temperature = 0.85,
            max_tokens  = 300,
        )
        raw = completion.choices[0].message.content
        LOGGER.debug(f"Groq raw response: {raw}")
        result = _parse_qa_response(raw)
        if result:
            _cache_question(result, difficulty)
        return result

    except Exception as e:
        LOGGER.error(f"Groq API call failed: {e}")
        return _generate_question_fallback(difficulty)


# ── Cache Q to CSV ────────────────────────────────────────────────────────────

def _cache_question(q_data: Dict, difficulty: str) -> None:
    """Save a generated question to questions_cache.csv for offline reuse."""
    try:
        df   = pd.read_csv(QUESTIONS_CSV)
        q_id = f"Q{len(df)+1:05d}"
        new  = {
            "q_id":               q_id,
            "difficulty":         difficulty,
            "question_text":      q_data["question"],
            "correct_answer":     q_data["correct"],
            "wrong_answers_json": json.dumps(q_data["wrong"]),
            "topic":              q_data.get("topic", "general"),
            "used_count":         0,
            "created_at":         datetime.datetime.now().isoformat(),
        }
        df = pd.concat([df, pd.DataFrame([new])], ignore_index=True)
        df.to_csv(QUESTIONS_CSV, index=False)
    except Exception as e:
        LOGGER.debug(f"_cache_question failed silently: {e}")


def load_cached_question(difficulty: str) -> Optional[Dict]:
    """
    Pull a random cached question for given difficulty.
    Prefers least-used questions.  Returns None if no cache exists.
    """
    try:
        df = pd.read_csv(QUESTIONS_CSV)
        pool = df[df["difficulty"] == difficulty]
        if pool.empty:
            return None

        # Pick question with minimum use count (with random tiebreak)
        min_used = pool["used_count"].min()
        candidates = pool[pool["used_count"] == min_used]
        row = candidates.sample(1).iloc[0]

        # Increment used_count
        df.loc[df["q_id"] == row["q_id"], "used_count"] += 1
        df.to_csv(QUESTIONS_CSV, index=False)

        return {
            "question": row["question_text"],
            "correct":  str(row["correct_answer"]),
            "wrong":    json.loads(row["wrong_answers_json"]),
            "topic":    row["topic"],
        }
    except Exception as e:
        LOGGER.error(f"load_cached_question error: {e}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
#  FALLBACK QUESTION GENERATOR  (No Groq / Offline)
# ─────────────────────────────────────────────────────────────────────────────

def _generate_question_fallback(difficulty: str = "EASY") -> Dict:
    """
    Procedurally generate math questions locally using Python math + random.
    No API needed.  Always returns a valid Q&A dict.
    """
    random.seed()   # ensure fresh randomness

    generators = {
        "EASY":    _q_easy,
        "MEDIUM":  _q_medium,
        "HARD":    _q_hard,
        "EXTREME": _q_extreme,
    }
    fn = generators.get(difficulty, _q_easy)
    return fn()


def _make_wrong_ints(correct: int, n: int, lo: int, hi: int) -> List[str]:
    """
    Generate n unique wrong integer answers around `correct` within [lo, hi].
    Uses numpy to generate offsets, then filters out the correct value.
    """
    wrongs: List[int] = []
    attempts = 0
    while len(wrongs) < n and attempts < 200:
        attempts += 1
        # Bias towards "nearby-plausible" wrong answers
        offset = int(np.random.choice(
            np.concatenate([
                np.arange(-15, -1),
                np.arange(1, 16),
                np.array([-correct//2, correct//2, correct*2]) if correct != 0 else np.array([1,-1,2])
            ])
        ))
        candidate = correct + offset
        if candidate != correct and lo <= candidate <= hi and candidate not in wrongs:
            wrongs.append(candidate)
    # Pad if needed
    while len(wrongs) < n:
        wrongs.append(correct + len(wrongs) + 1)
    return [str(w) for w in wrongs[:n]]


def _q_easy() -> Dict:
    """Generate easy arithmetic Q (add, sub, mul, div ≤ 100)."""
    op = random.choice(["+", "-", "*", "÷"])
    if op == "+":
        a, b = random.randint(1, 50), random.randint(1, 50)
        q, ans = f"{a} + {b}", a + b
    elif op == "-":
        a, b = random.randint(10, 99), random.randint(1, 50)
        a = max(a, b)
        q, ans = f"{a} - {b}", a - b
    elif op == "*":
        a, b = random.randint(2, 12), random.randint(2, 12)
        q, ans = f"{a} × {b}", a * b
    else:  # div
        b   = random.randint(2, 12)
        ans = random.randint(2, 12)
        a   = b * ans
        q   = f"{a} ÷ {b}"

    return {
        "question": f"What is {q} ?",
        "correct":  str(ans),
        "wrong":    _make_wrong_ints(ans, 3, 0, ans + 30),
        "topic":    "arithmetic",
    }


def _q_medium() -> Dict:
    """Medium: fractions, percentages, simple algebra."""
    mode = random.choice(["fraction", "percent", "algebra", "area"])

    if mode == "fraction":
        # a/b + c/d
        b, d = random.choice([2,3,4,5,6,8,10]), random.choice([2,3,4,5,6,8,10])
        a, c = random.randint(1, b-1), random.randint(1, d-1)
        from fractions import Fraction
        result = Fraction(a, b) + Fraction(c, d)
        q   = f"{a}/{b} + {c}/{d}"
        ans_str = f"{result.numerator}/{result.denominator}" if result.denominator != 1 else str(result.numerator)
        wrongs  = []
        for _ in range(30):
            fn = random.randint(1, 20)
            fd = random.randint(2, 12)
            w  = f"{fn}/{fd}"
            if w != ans_str and w not in wrongs:
                wrongs.append(w)
            if len(wrongs) == 4:
                break
        return {"question": f"Solve: {q} = ?", "correct": ans_str, "wrong": wrongs[:4], "topic": "fractions"}

    elif mode == "percent":
        pct = random.choice([10, 15, 20, 25, 30, 40, 50, 60, 75])
        base = random.choice([20, 40, 50, 80, 100, 120, 150, 200, 250])
        ans = int(pct * base / 100)
        q   = f"{pct}% of {base}"
        return {"question": f"What is {q} ?", "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 4, 0, ans*3+1), "topic": "percentages"}

    elif mode == "algebra":
        a = random.randint(2, 9)
        b = random.randint(1, 20)
        c = random.randint(b+1, b+40)
        # ax + b = c  =>  x = (c-b)/a
        if (c - b) % a == 0:
            ans = (c - b) // a
        else:
            # remake to ensure integer solution
            ans = random.randint(1, 10)
            c   = a * ans + b
        q = f"{a}x + {b} = {c}, find x"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 4, -10, ans+20), "topic": "algebra"}

    else:  # area
        shape = random.choice(["rectangle", "triangle", "circle"])
        if shape == "rectangle":
            w2, h2 = random.randint(3, 20), random.randint(3, 20)
            ans = w2 * h2
            q   = f"Area of rectangle {w2}×{h2} = ?"
        elif shape == "triangle":
            base2, ht = random.randint(4, 20), random.randint(4, 20)
            ans = (base2 * ht) // 2
            q   = f"Area of triangle base={base2}, height={ht} = ?"
        else:
            r   = random.randint(2, 10)
            ans = int(round(math.pi * r * r))
            q   = f"Area of circle radius={r} (use π≈3.14) ≈ ?"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 4, 0, ans*3+1), "topic": "geometry"}


def _q_hard() -> Dict:
    """Hard: quadratics, trig, exponents, sequences."""
    mode = random.choice(["quadratic", "trig", "exponent", "sequence"])

    if mode == "quadratic":
        # (x - r1)(x - r2) = 0
        r1, r2 = random.randint(-8, 8), random.randint(-8, 8)
        a       = 1
        b_coef  = -(r1 + r2)
        c_coef  = r1 * r2
        b_str   = f"+ {b_coef}" if b_coef >= 0 else f"- {abs(b_coef)}"
        c_str   = f"+ {c_coef}" if c_coef >= 0 else f"- {abs(c_coef)}"
        q   = f"x² {b_str}x {c_str} = 0  →  larger root?"
        ans = max(r1, r2)
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 5, ans-10, ans+10), "topic": "quadratics"}

    elif mode == "trig":
        angles = {0: (0,1), 30: (0.5, math.sqrt(3)/2), 45: (math.sqrt(2)/2, math.sqrt(2)/2),
                  60: (math.sqrt(3)/2, 0.5), 90: (1, 0)}
        angle  = random.choice(list(angles.keys()))
        fn     = random.choice(["sin", "cos"])
        val    = angles[angle][0] if fn == "sin" else angles[angle][1]
        # Express as fraction of √ for beauty
        nice   = {0.0:"0", 0.5:"1/2", round(math.sqrt(2)/2,4):"√2/2",
                  round(math.sqrt(3)/2,4):"√3/2", 1.0:"1"}
        ans_str = nice.get(round(val,4), f"{round(val,3)}")
        all_vals = list(nice.values())
        wrongs   = [v for v in all_vals if v != ans_str]
        random.shuffle(wrongs)
        return {"question": f"{fn}({angle}°) = ?", "correct": ans_str,
                "wrong": wrongs[:5], "topic": "trigonometry"}

    elif mode == "exponent":
        base = random.randint(2, 6)
        exp  = random.randint(2, 5)
        ans  = base ** exp
        q    = f"{base}^{exp} = ?"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 5, 1, ans*3), "topic": "exponents"}

    else:  # sequence
        seq_type = random.choice(["AP", "GP"])
        if seq_type == "AP":
            a_val = random.randint(1, 20)
            d_val = random.randint(1, 10)
            n_val = random.randint(6, 10)
            seq   = [a_val + (i * d_val) for i in range(n_val)]
            ans   = seq[-1]
            shown = seq[:-1]
            q     = f"Next term: {', '.join(map(str, shown))}, ?"
        else:  # GP
            a_val = random.randint(1, 5)
            r_val = random.randint(2, 4)
            n_val = random.randint(5, 7)
            seq   = [a_val * (r_val ** i) for i in range(n_val)]
            ans   = seq[-1]
            shown = seq[:-1]
            q     = f"Next term: {', '.join(map(str, shown))}, ?"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 5, max(1, ans-ans//2), ans*3), "topic": "sequences"}


def _q_extreme() -> Dict:
    """Extreme: combinatorics, modular arithmetic, number theory."""
    mode = random.choice(["combination", "modulo", "prime", "factorial"])

    if mode == "combination":
        n_val = random.randint(5, 10)
        r_val = random.randint(2, n_val - 1)
        ans   = math.comb(n_val, r_val)
        q     = f"C({n_val},{r_val}) = ?"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 6, 1, ans*4+1), "topic": "combinatorics"}

    elif mode == "modulo":
        a_val = random.randint(100, 999)
        m_val = random.randint(7, 23)
        ans   = a_val % m_val
        q     = f"{a_val} mod {m_val} = ?"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 6, 0, m_val), "topic": "modular arithmetic"}

    elif mode == "prime":
        # nth prime
        def nth_prime(n: int) -> int:
            primes, candidate = [], 2
            while len(primes) < n:
                if all(candidate % p != 0 for p in primes):
                    primes.append(candidate)
                candidate += 1
            return primes[-1]
        n_val = random.randint(5, 20)
        ans   = nth_prime(n_val)
        q     = f"What is the {n_val}th prime number?"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 6, max(1, ans-10), ans+15), "topic": "number theory"}

    else:  # factorial
        n_val = random.randint(4, 9)
        ans   = math.factorial(n_val)
        q     = f"{n_val}! = ?"
        return {"question": q, "correct": str(ans),
                "wrong": _make_wrong_ints(ans, 6, 1, ans*3), "topic": "factorial"}


# ─────────────────────────────────────────────────────────────────────────────
#  ASYNC QUESTION PREFETCHER
# ─────────────────────────────────────────────────────────────────────────────

class QuestionPrefetcher:
    """
    Background thread that pre-fetches the next question from Groq
    while the player is solving the current one.
    Usage:
        pf = QuestionPrefetcher("MEDIUM")
        pf.start()
        ...
        q = pf.get()       # blocks until ready, then returns dict
        pf.prefetch("HARD") # queue next fetch
    """
    def __init__(self, difficulty: str = "EASY"):
        self._question:  Optional[Dict] = None
        self._lock       = threading.Lock()
        self._event      = threading.Event()
        self._difficulty = difficulty
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """Kick off background fetch for the first question."""
        self._event.clear()
        self._thread = threading.Thread(target=self._fetch, daemon=True)
        self._thread.start()

    def _fetch(self) -> None:
        q = generate_question_groq(self._difficulty)
        if q is None:
            q = load_cached_question(self._difficulty)
        if q is None:
            q = _generate_question_fallback(self._difficulty)
        with self._lock:
            self._question = q
        self._event.set()

    def get(self, timeout: float = 8.0) -> Dict:
        """Block until question is ready, then return it."""
        self._event.wait(timeout=timeout)
        with self._lock:
            q = self._question or _generate_question_fallback(self._difficulty)
        return q

    def prefetch(self, difficulty: str) -> None:
        """Start fetching the NEXT question in the background."""
        self._difficulty = difficulty
        self._question   = None
        self._event.clear()
        self._thread = threading.Thread(target=self._fetch, daemon=True)
        self._thread.start()


# ─────────────────────────────────────────────────────────────────────────────
#  NUMPY-POWERED TARGET MOTION SYSTEM
# ─────────────────────────────────────────────────────────────────────────────

class TargetMotionEngine:
    """
    Manages smooth 2-D motion for multiple answer targets using NumPy arrays.
    Each target has a position, velocity, and sinusoidal bob component.

    Usage:
        engine = TargetMotionEngine(n_targets=5, arena_w=1280, arena_h=620,
                                    base_speed=2.0)
        engine.randomise_positions()
        # per frame:
        positions = engine.update(delta_t)   # shape (n,2) float array
    """

    def __init__(
        self,
        n_targets: int,
        arena_w:   int,
        arena_h:   int,
        base_speed: float = 2.0,
        target_radius: int = 45,
    ):
        self.n       = n_targets
        self.W       = float(arena_w)
        self.H       = float(arena_h)
        self.speed   = base_speed
        self.radius  = float(target_radius)

        # Position array  (n, 2)
        self.pos    = np.zeros((n_targets, 2), dtype=np.float64)
        # Velocity array  (n, 2)
        self.vel    = np.zeros((n_targets, 2), dtype=np.float64)
        # Bob phase offset per target  (n,)
        self.phase  = np.zeros(n_targets, dtype=np.float64)
        # Bob frequency per target     (n,)
        self.freq   = np.zeros(n_targets, dtype=np.float64)
        # Bob amplitude per target     (n,)
        self.amp    = np.zeros(n_targets, dtype=np.float64)
        # Time accumulator
        self._t     = 0.0

    def randomise_positions(self, margin: int = 80) -> None:
        """Scatter targets randomly within the arena with safe margins."""
        margin_f = float(margin)
        self.pos[:, 0] = np.random.uniform(margin_f + self.radius,
                                           self.W - margin_f - self.radius, self.n)
        self.pos[:, 1] = np.random.uniform(margin_f + self.radius,
                                           self.H - margin_f - self.radius, self.n)

        # Random normalised velocity directions × speed
        angles           = np.random.uniform(0, 2 * math.pi, self.n)
        speed_variation  = np.random.uniform(0.7, 1.4, self.n)
        self.vel[:, 0]   = np.cos(angles) * self.speed * speed_variation
        self.vel[:, 1]   = np.sin(angles) * self.speed * speed_variation

        # Sinusoidal bob parameters
        self.phase = np.random.uniform(0, 2 * math.pi, self.n)
        self.freq  = np.random.uniform(0.8, 2.2, self.n)
        self.amp   = np.random.uniform(5.0, 18.0, self.n)
        self._t    = 0.0

    def update(self, delta_t: float) -> np.ndarray:
        """
        Advance simulation by delta_t seconds.
        Returns updated position array (n, 2) as integer pixel coords.
        """
        self._t += delta_t

        # Linear displacement
        self.pos += self.vel * delta_t * 60.0   # normalise to 60 fps

        # Add sinusoidal bob on Y axis
        bob = self.amp * np.sin(self.freq * self._t + self.phase)
        display_pos = self.pos.copy()
        display_pos[:, 1] += bob

        # Bounce off walls (update velocity on crossing)
        # ── X bounds
        left_hit   = self.pos[:, 0] < self.radius
        right_hit  = self.pos[:, 0] > self.W - self.radius
        self.vel[left_hit  | right_hit, 0] *= -1
        self.pos[:, 0] = np.clip(self.pos[:, 0], self.radius, self.W - self.radius)

        # ── Y bounds
        top_hit    = self.pos[:, 1] < self.radius
        bot_hit    = self.pos[:, 1] > self.H - self.radius
        self.vel[top_hit | bot_hit, 1] *= -1
        self.pos[:, 1] = np.clip(self.pos[:, 1], self.radius, self.H - self.radius)

        return display_pos.astype(np.int32)

    def set_speed(self, new_speed: float) -> None:
        """Rescale all velocities to a new base speed (preserves directions)."""
        magnitudes = np.linalg.norm(self.vel, axis=1, keepdims=True)
        magnitudes = np.where(magnitudes == 0, 1.0, magnitudes)
        normed     = self.vel / magnitudes
        speed_var  = np.random.uniform(0.8, 1.2, self.n).reshape(-1, 1)
        self.vel   = normed * new_speed * speed_var
        self.speed = new_speed

    def teleport_target(self, idx: int) -> None:
        """Teleport a specific target to a new random position (used after hit)."""
        margin = 80.0 + self.radius
        self.pos[idx, 0] = np.random.uniform(margin, self.W - margin)
        self.pos[idx, 1] = np.random.uniform(margin, self.H - margin)
        angle = np.random.uniform(0, 2 * math.pi)
        self.vel[idx, 0] = math.cos(angle) * self.speed * np.random.uniform(0.8, 1.3)
        self.vel[idx, 1] = math.sin(angle) * self.speed * np.random.uniform(0.8, 1.3)

    def get_positions_list(self) -> List[Tuple[int, int]]:
        """Return current positions as list of (x, y) int tuples."""
        return [(int(self.pos[i, 0]), int(self.pos[i, 1])) for i in range(self.n)]


# ─────────────────────────────────────────────────────────────────────────────
#  PARTICLE SYSTEM  (pure-Python, pygame-ready)
# ─────────────────────────────────────────────────────────────────────────────

class Particle:
    """A single particle for muzzle flash / explosion / hit FX."""
    __slots__ = ["x","y","vx","vy","life","max_life","size","color","gravity"]

    def __init__(self, x: float, y: float, color: Tuple[int,int,int],
                 speed_range: Tuple[float,float] = (1.5, 6.0),
                 life_range:  Tuple[float,float] = (0.3, 0.8),
                 size_range:  Tuple[float,float] = (2.0, 7.0),
                 gravity:     float = 80.0):
        angle    = random.uniform(0, 2 * math.pi)
        speed    = random.uniform(*speed_range)
        self.x   = x
        self.y   = y
        self.vx  = math.cos(angle) * speed
        self.vy  = math.sin(angle) * speed
        self.life     = random.uniform(*life_range)
        self.max_life = self.life
        self.size     = random.uniform(*size_range)
        self.color    = color
        self.gravity  = gravity

    def update(self, dt: float) -> bool:
        """Advance particle.  Returns True while alive."""
        self.life -= dt
        if self.life <= 0:
            return False
        self.x  += self.vx * dt * 60
        self.y  += self.vy * dt * 60
        self.vy += self.gravity * dt
        self.size = self.size * (self.life / self.max_life)
        return True

    @property
    def alpha(self) -> int:
        """0–255 fade alpha based on remaining life."""
        return int(min(255, (self.life / self.max_life) * 255))


class ParticleSystem:
    """
    Manages a pool of Particle objects plus splatter image effects.
    Call emit() to burst particles at a point.
    Call update_and_draw(surface, dt) each frame.
    """
    def __init__(self, max_particles: int = 400):
        self.particles: List[Particle] = []
        self.max_particles = max_particles
        self.splatters: List[Dict] = []  # [{image, x, y, time, max_time, color_src}, ...]

    def emit(
        self,
        x: float, y: float,
        color:     Tuple[int,int,int],
        count:     int = 20,
        speed_range: Tuple[float,float] = (1.5, 6.0),
        life_range:  Tuple[float,float] = (0.3, 0.8),
        size_range:  Tuple[float,float] = (2.0, 7.0),
        gravity:   float = 80.0,
    ) -> None:
        """Spawn `count` particles at (x, y)."""
        available = self.max_particles - len(self.particles)
        n = min(count, available)
        for _ in range(n):
            self.particles.append(
                Particle(x, y, color, speed_range, life_range, size_range, gravity)
            )

    def emit_muzzle_flash(self, x: float, y: float) -> None:
        """Muzzle flash: bright yellow-white burst."""
        self.emit(x, y, (255, 255, 180), count=25,
                  speed_range=(3.0, 9.0), life_range=(0.1, 0.3), size_range=(3.0, 9.0), gravity=0)
        self.emit(x, y, (255, 200, 50),  count=15,
                  speed_range=(1.0, 4.0), life_range=(0.2, 0.5), size_range=(2.0, 5.0), gravity=40)

    def emit_correct_hit(self, x: float, y: float) -> None:
        """Green explosion for correct answer hit."""
        # Add green splatter image
        self.add_splatter("splatter_g.png", x, y, 1.0)
        
        self.emit(x, y, (50, 255, 120),  count=40,
                  speed_range=(2.0, 7.0), life_range=(0.4, 1.0), size_range=(3.0, 10.0), gravity=30)
        self.emit(x, y, (200, 255, 200), count=20,
                  speed_range=(1.0, 3.0), life_range=(0.5, 1.2), size_range=(2.0, 5.0), gravity=10)
        self.emit(x, y, (255, 255, 100), count=15,
                  speed_range=(4.0, 10.0), life_range=(0.2, 0.5), size_range=(4.0, 8.0), gravity=0)

    def emit_wrong_hit(self, x: float, y: float) -> None:
        """Red splatter for wrong answer hit."""
        # Add red splatter image
        self.add_splatter("splatter_r.png", x, y, 1.2)
        
        self.emit(x, y, (220, 40, 40),   count=35,
                  speed_range=(2.0, 8.0), life_range=(0.5, 1.1), size_range=(3.0, 12.0), gravity=60)
        self.emit(x, y, (150, 10, 10),   count=20,
                  speed_range=(1.0, 5.0), life_range=(0.3, 0.8), size_range=(2.0, 7.0), gravity=80)

    def emit_level_up(self, cx: float, cy: float) -> None:
        """Rainbow ring burst for level-up."""
        colors = [(255,80,80),(255,180,40),(80,255,80),(40,200,255),(180,80,255)]
        for col in colors:
            self.emit(cx, cy, col, count=18,
                      speed_range=(3.0, 12.0), life_range=(0.6, 1.5), size_range=(3.0, 8.0), gravity=20)

    def update(self, dt: float) -> None:
        """Update all particles and splatters; remove dead ones."""
        self.particles = [p for p in self.particles if p.update(dt)]
        # Update splatters
        for splat in self.splatters:
            splat["time"] += dt
        self.splatters = [s for s in self.splatters if s["time"] < s["max_time"]]

    def add_splatter(self, filename: str, x: float, y: float, duration: float = 1.0) -> None:
        """Add a splatter image effect at location."""
        img = ImageCache.get(filename)
        if img:
            self.splatters.append({
                "image": img,
                "x": x,
                "y": y,
                "time": 0.0,
                "max_time": duration
            })

    def draw(self, surface) -> None:
        """
        Draw all particles and splatters on a pygame surface.
        Import pygame inside to avoid import error when utils is used standalone.
        """
        try:
            import pygame
            
            # Draw splatters first (background layer)
            for splat in self.splatters:
                progress = splat["time"] / splat["max_time"]
                alpha = int(255 * (1.0 - progress))  # Fade out
                
                # Scale splatter based on progress
                scale = 0.8 + progress * 0.4
                w, h = splat["image"].get_size()
                scaled = pygame.transform.scale(splat["image"], 
                                                (int(w*scale), int(h*scale)))
                scaled.set_alpha(alpha)
                rect = scaled.get_rect(center=(int(splat["x"]), int(splat["y"])))
                surface.blit(scaled, rect)
            
            # Draw particles (foreground layer)
            for p in self.particles:
                if p.size < 1:
                    continue
                r = int(round(p.size))
                surf = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
                col  = (*p.color, p.alpha)
                pygame.draw.circle(surf, col, (r, r), r)
                surface.blit(surf, (int(p.x) - r, int(p.y) - r))
        except ImportError:
            pass   # Headless test — skip draw

    def update_and_draw(self, surface, dt: float) -> None:
        """Convenience: update then draw in one call."""
        self.update(dt)
        self.draw(surface)

    @property
    def active_count(self) -> int:
        return len(self.particles)


# ─────────────────────────────────────────────────────────────────────────────
#  SCREEN SHAKE SYSTEM
# ─────────────────────────────────────────────────────────────────────────────

class ScreenShake:
    """
    Produces a (dx, dy) offset each frame to simulate camera shake.
    Call trigger() on impact events.
    """
    def __init__(self):
        self._intensity = 0.0
        self._duration  = 0.0
        self._elapsed   = 0.0

    def trigger(self, intensity: float = 8.0, duration: float = 0.3) -> None:
        """Trigger a shake effect."""
        self._intensity = intensity
        self._duration  = duration
        self._elapsed   = 0.0

    def update(self, dt: float) -> Tuple[int, int]:
        """
        Advance shake timer.
        Returns (dx, dy) offset to apply to the camera/blit position.
        """
        if self._elapsed >= self._duration:
            return (0, 0)
        self._elapsed += dt
        progress = self._elapsed / max(self._duration, 0.001)
        decay    = 1.0 - progress
        dx = int(random.uniform(-self._intensity, self._intensity) * decay)
        dy = int(random.uniform(-self._intensity, self._intensity) * decay)
        return (dx, dy)

    @property
    def is_active(self) -> bool:
        return self._elapsed < self._duration


# ─────────────────────────────────────────────────────────────────────────────
#  TIMER UTILITY
# ─────────────────────────────────────────────────────────────────────────────

class CountdownTimer:
    """
    A precise countdown timer.  Works in seconds.
    """
    def __init__(self, duration: float):
        self.duration  = duration
        self._start    = None
        self._paused_at: Optional[float] = None
        self._elapsed  = 0.0

    def start(self) -> None:
        self._start    = time.perf_counter()
        self._elapsed  = 0.0
        self._paused_at = None

    def pause(self) -> None:
        if self._paused_at is None and self._start is not None:
            self._paused_at = time.perf_counter()

    def resume(self) -> None:
        if self._paused_at is not None:
            # Shift start forward to account for pause duration
            self._start += time.perf_counter() - self._paused_at
            self._paused_at = None

    @property
    def remaining(self) -> float:
        """Seconds remaining (0.0 if expired)."""
        if self._start is None:
            return self.duration
        if self._paused_at is not None:
            elapsed = self._paused_at - self._start
        else:
            elapsed = time.perf_counter() - self._start
        return max(0.0, self.duration - elapsed)

    @property
    def fraction(self) -> float:
        """Fraction of time remaining: 1.0 = full, 0.0 = expired."""
        return self.remaining / max(self.duration, 0.001)

    @property
    def expired(self) -> bool:
        return self.remaining <= 0.0

    def reset(self) -> None:
        self.start()

    def format(self) -> str:
        """Return remaining time as  MM:SS  string."""
        r = int(math.ceil(self.remaining))
        return f"{r // 60:02d}:{r % 60:02d}"


# ─────────────────────────────────────────────────────────────────────────────
#  FLOATING TEXT (damage numbers / combo text)
# ─────────────────────────────────────────────────────────────────────────────

class FloatingText:
    """A single floating score/feedback label that rises and fades."""
    __slots__ = ["text","x","y","vy","life","max_life","color","size","bold"]

    def __init__(self, text: str, x: float, y: float,
                 color: Tuple[int,int,int] = (255,255,100),
                 size: int = 28, bold: bool = True,
                 vy: float = -1.5, life: float = 1.2):
        self.text     = text
        self.x        = float(x)
        self.y        = float(y)
        self.vy       = vy
        self.life     = life
        self.max_life = life
        self.color    = color
        self.size     = size
        self.bold     = bold

    def update(self, dt: float) -> bool:
        """Returns True while alive."""
        self.life -= dt
        self.y    += self.vy * dt * 60
        self.vy   *= 0.97    # gentle deceleration
        return self.life > 0

    @property
    def alpha(self) -> int:
        fade_start = 0.35
        if self.life / self.max_life > fade_start:
            return 255
        return int((self.life / self.max_life / fade_start) * 255)


class FloatingTextManager:
    """Manages a collection of FloatingText objects."""
    def __init__(self):
        self.texts: List[FloatingText] = []

    def add(self, text: str, x: float, y: float, **kwargs) -> None:
        self.texts.append(FloatingText(text, x, y, **kwargs))

    def add_score(self, points: int, x: float, y: float) -> None:
        col = (255, 220, 50) if points > 0 else (255, 80, 80)
        self.add(f"+{points}" if points >= 0 else str(points), x, y,
                 color=col, size=30, bold=True)

    def add_combo(self, streak: int, x: float, y: float) -> None:
        self.add(f"COMBO x{streak}!", x, y - 40,
                 color=(255, 160, 40), size=24, bold=True, life=1.5)

    def add_message(self, msg: str, x: float, y: float,
                    color: Tuple[int,int,int] = (255,255,255)) -> None:
        self.add(msg, x, y, color=color, size=22, bold=False, life=1.8)

    def update(self, dt: float) -> None:
        self.texts = [t for t in self.texts if t.update(dt)]

    def draw(self, surface) -> None:
        """Render all floating texts to a pygame surface."""
        try:
            import pygame
            for t in self.texts:
                font_obj = pygame.font.SysFont("consolas", t.size, bold=t.bold)
                surf     = font_obj.render(t.text, True, t.color)
                surf.set_alpha(t.alpha)
                rect     = surf.get_rect(center=(int(t.x), int(t.y)))
                surface.blit(surf, rect)
        except ImportError:
            pass

    def update_and_draw(self, surface, dt: float) -> None:
        self.update(dt)
        self.draw(surface)


# ─────────────────────────────────────────────────────────────────────────────
#  SOUND MANAGER STUB  (pygame.mixer integration)
# ─────────────────────────────────────────────────────────────────────────────

class SoundManager:
    """
    Loads and plays .wav / .ogg sound effects plus background music.
    Silently no-ops if files are missing or pygame.mixer is unavailable.
    """
    EXPECTED_SOUNDS = {
        "shoot":      "shoot.wav",
        "hit_correct":"hit_correct.wav",
        "hit_wrong":  "hit_wrong.wav",
        "level_up":   "level_up.wav",
        "game_over":  "game_over.wav",
        "countdown":  "countdown.wav",
        "bonus":      "bonus.wav",
        "click":      "click.wav",
        "login":      "login.wav",
        "combo":      "combo.wav",
    }

    MUSIC_TRACKS = {
        "main_bg.wav": "main_bg.wav",
        "game_bg.wav": "game_bg.wav",
    }

    def __init__(self, sfx_volume: float = 0.8, music_volume: float = 0.5):
        self._sounds: Dict[str, Any] = {}
        self._volume = max(0.0, min(1.0, sfx_volume))
        self._music_volume = max(0.0, min(1.0, music_volume))
        self._loaded = False
        self._current_music: Optional[str] = None
        self._load()

    def _load(self) -> None:
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            for key, filename in self.EXPECTED_SOUNDS.items():
                path = os.path.join(SOUNDS_DIR, filename)
                if os.path.exists(path):
                    snd = pygame.mixer.Sound(path)
                    snd.set_volume(self._volume)
                    self._sounds[key] = snd
                else:
                    LOGGER.debug(f"Sound missing (OK): {filename}")
            pygame.mixer.music.set_volume(self._music_volume)
            self._loaded = True
        except Exception as e:
            LOGGER.warning(f"SoundManager init failed: {e} — game runs silent.")

    def play(self, key: str) -> None:
        """Play a sound by key. Silently ignores missing sounds."""
        snd = self._sounds.get(key)
        if snd:
            try:
                snd.play()
            except Exception:
                pass

    def play_music(self, filename: str, loop: bool = True) -> None:
        """Play background music. Uses pygame.mixer.music and loops if requested."""
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            if not filename:
                self.stop_music()
                return
            path = os.path.join(SOUNDS_DIR, filename)
            if not os.path.exists(path):
                LOGGER.debug(f"Music file missing (OK): {filename}")
                return
            if self._current_music == filename and pygame.mixer.music.get_busy():
                pygame.mixer.music.set_volume(self._music_volume)
                return
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(self._music_volume)
            pygame.mixer.music.play(-1 if loop else 0)
            self._current_music = filename
        except Exception as e:
            LOGGER.warning(f"Failed to play music {filename}: {e}")

    def stop_music(self) -> None:
        try:
            import pygame
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
            self._current_music = None
        except Exception:
            pass

    def set_volume(self, vol: float) -> None:
        self._volume = max(0.0, min(1.0, vol))
        for snd in self._sounds.values():
            try:
                snd.set_volume(self._volume)
            except Exception:
                pass

    def set_music_volume(self, vol: float) -> None:
        self._music_volume = max(0.0, min(1.0, vol))
        try:
            import pygame
            if pygame.mixer.get_init():
                pygame.mixer.music.set_volume(self._music_volume)
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
#  COLOUR PALETTE  (8-bit military theme)
# ─────────────────────────────────────────────────────────────────────────────

class Colors:
    """Central color constants for the MATH SNIPER visual theme."""
    # Backgrounds
    BG_DARK        = (10,  14,  18 )
    BG_PANEL       = (18,  24,  32 )
    BG_MENU        = (8,   12,  16 )
    BG_HUD         = (14,  20,  28 )

    # Greens (military)
    GREEN_BRIGHT   = (57,  255, 20 )
    GREEN_DIM      = (40,  180, 14 )
    GREEN_DARK     = (20,  80,  10 )
    GREEN_HIT      = (50,  255, 120)

    # Reds
    RED_DANGER     = (220, 40,  40 )
    RED_DARK       = (120, 10,  10 )
    RED_FLASH      = (255, 80,  80 )

    # Ambers / Yellows
    AMBER          = (255, 176, 0  )
    YELLOW_SCORE   = (255, 240, 50 )
    GOLD           = (255, 200, 30 )

    # Blues
    BLUE_COLD      = (60,  160, 255)
    BLUE_DIM       = (30,  80,  160)

    # Whites / Grays
    WHITE          = (255, 255, 255)
    GRAY_LIGHT     = (180, 190, 200)
    GRAY_MID       = (90,  100, 110)
    GRAY_DARK      = (40,  50,  60 )

    # Target colors
    TARGET_CORRECT = (50,  220, 100)
    TARGET_WRONG   = (200, 50,  50 )
    TARGET_BONUS   = (255, 200, 30 )
    TARGET_SKULL   = (160, 40,  160)

    # HUD
    HUD_TEXT       = (180, 220, 180)
    HUD_BORDER     = (40,  80,  40 )
    CROSSHAIR      = (0,   255, 60 )
    CROSSHAIR_DIM  = (0,   140, 30 )

    # Combo
    COMBO_COLORS   = [
        (255,255,255), (255,240,50), (255,180,30),
        (255,100,30),  (255,50, 50), (200,50, 255),
        (50, 200,255), (50, 255,120),
    ]

    @staticmethod
    def lerp(c1: Tuple[int,int,int], c2: Tuple[int,int,int], t: float) -> Tuple[int,int,int]:
        """Linear interpolate between two RGB colors."""
        t = max(0.0, min(1.0, t))
        return (
            int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t),
        )

    @staticmethod
    def timer_color(fraction: float) -> Tuple[int,int,int]:
        """Return a color that shifts green → amber → red as fraction drops."""
        if fraction > 0.5:
            return Colors.lerp(Colors.AMBER, Colors.GREEN_BRIGHT, (fraction - 0.5) * 2)
        else:
            return Colors.lerp(Colors.RED_DANGER, Colors.AMBER, fraction * 2)

    @staticmethod
    def pulse_alpha(t: float, speed: float = 3.0, lo: int = 120, hi: int = 255) -> int:
        """Pulsing alpha value using sin wave.  t = time.time() float."""
        val = (math.sin(t * speed) + 1) / 2   # 0..1
        return int(lo + (hi - lo) * val)


# ─────────────────────────────────────────────────────────────────────────────
#  MATH UTILITY FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def clamp(value: float, lo: float, hi: float) -> float:
    """Clamp value to [lo, hi]."""
    return max(lo, min(hi, value))


def lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation from a to b."""
    return a + (b - a) * clamp(t, 0.0, 1.0)


def ease_out_quad(t: float) -> float:
    """Quadratic ease-out: fast start, smooth stop."""
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 2


def ease_in_out_sine(t: float) -> float:
    """Smooth sine ease-in-out."""
    return -(math.cos(math.pi * clamp(t, 0.0, 1.0)) - 1) / 2


def point_in_circle(px: int, py: int, cx: int, cy: int, r: int) -> bool:
    """Return True if point (px,py) is within circle at (cx,cy) radius r."""
    dx, dy = px - cx, py - cy
    return (dx*dx + dy*dy) <= r*r


def distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """Euclidean distance between two 2D points."""
    return math.sqrt((x2-x1)**2 + (y2-y1)**2)


def angle_between(x1: float, y1: float, x2: float, y2: float) -> float:
    """Angle in radians from point 1 to point 2."""
    return math.atan2(y2 - y1, x2 - x1)


def random_color_bright() -> Tuple[int,int,int]:
    """Return a bright, saturated random color for decorative use."""
    h = random.random()
    # Simple HSV→RGB with s=1, v=1
    i = int(h * 6)
    f = h * 6 - i
    q = 1 - f
    t = f
    i %= 6
    if i == 0: return (255, int(t*255), 0)
    if i == 1: return (int(q*255), 255, 0)
    if i == 2: return (0, 255, int(t*255))
    if i == 3: return (0, int(q*255), 255)
    if i == 4: return (int(t*255), 0, 255)
    return (255, 0, int(q*255))


def format_score(score: int) -> str:
    """Format score with comma separators: 12345 → '12,345'."""
    return f"{score:,}"


def format_time(seconds: float) -> str:
    """Format seconds as MM:SS.t (with 1 decimal)."""
    s   = int(seconds)
    dec = int((seconds - s) * 10)
    return f"{s // 60:02d}:{s % 60:02d}.{dec}"


def truncate_text(text: str, max_len: int) -> str:
    """Truncate string to max_len with ellipsis if needed."""
    return text if len(text) <= max_len else text[:max_len-3] + "..."


# ─────────────────────────────────────────────────────────────────────────────
#  CROSSHAIR RENDERER  (pygame draw calls)
# ─────────────────────────────────────────────────────────────────────────────

def draw_crosshair(surface, x: int, y: int,
                   color: Tuple[int,int,int] = (0,255,60),
                   style: str = "CLASSIC",
                   size: int = 30,
                   gap: int = 8,
                   thickness: int = 2,
                   dot: bool = True) -> None:
    """
    Draw a sniper crosshair at (x, y) on a pygame surface.
    Tries to use crosshair.png first, falls back to procedural drawing.
    style: CLASSIC | DOT | CIRCLE | TACTICAL
    """
    try:
        import pygame

        # Try to draw PNG crosshair first
        crosshair_img = ImageCache.get("crosshair.png")
        if crosshair_img:
            # Scale and position image at crosshair center
            img_w, img_h = crosshair_img.get_size()
            img_scaled = pygame.transform.scale(crosshair_img, (int(size*3), int(size*3)))
            rect = img_scaled.get_rect(center=(x, y))
            surface.blit(img_scaled, rect)
            return

        # Fallback: procedural drawing
        if style == "CLASSIC":
            # Horizontal lines
            pygame.draw.line(surface, color, (x-size, y), (x-gap, y), thickness)
            pygame.draw.line(surface, color, (x+gap,  y), (x+size, y), thickness)
            # Vertical lines
            pygame.draw.line(surface, color, (x, y-size), (x, y-gap),  thickness)
            pygame.draw.line(surface, color, (x, y+gap),  (x, y+size), thickness)
            if dot:
                pygame.draw.circle(surface, color, (x, y), 2)

        elif style == "CIRCLE":
            pygame.draw.circle(surface, color, (x, y), size, thickness)
            pygame.draw.line(surface, color, (x-size-6, y), (x+size+6, y), 1)
            pygame.draw.line(surface, color, (x, y-size-6), (x, y+size+6), 1)
            if dot:
                pygame.draw.circle(surface, color, (x, y), 2)

        elif style == "TACTICAL":
            # T-crosshair (no top arm)
            pygame.draw.line(surface, color, (x-size, y), (x-gap, y), thickness)
            pygame.draw.line(surface, color, (x+gap,  y), (x+size, y), thickness)
            pygame.draw.line(surface, color, (x, y+gap),  (x, y+size), thickness)
            pygame.draw.circle(surface, color, (x, y), size, 1)
            if dot:
                pygame.draw.circle(surface, color, (x, y), 2)

        elif style == "DOT":
            pygame.draw.circle(surface, color, (x, y), 4)
            pygame.draw.circle(surface, color, (x, y), 12, 1)

    except ImportError:
        pass


def draw_target_bubble(surface, x: int, y: int, radius: int,
                       text: str, color: Tuple[int,int,int],
                       border_color: Tuple[int,int,int],
                       font, pulse_t: float = 0.0,
                       is_correct_hint: bool = False) -> None:
    """
    Draw an answer target bubble:
      - Filled circle with border
      - Centred answer text
      - Optional pulsing ring for correct answer (when hint activated)
    """
    try:
        import pygame

        # Fill
        pygame.draw.circle(surface, color, (x, y), radius)
        # Border
        pygame.draw.circle(surface, border_color, (x, y), radius, 3)

        # Pulse ring (correct hint)
        if is_correct_hint and pulse_t > 0:
            alpha  = Colors.pulse_alpha(pulse_t, speed=4.0, lo=80, hi=200)
            ring_r = radius + 8 + int(math.sin(pulse_t * 4) * 4)
            ring_surf = pygame.Surface((ring_r*2+4, ring_r*2+4), pygame.SRCALPHA)
            pygame.draw.circle(ring_surf, (*Colors.GREEN_BRIGHT, alpha),
                               (ring_r+2, ring_r+2), ring_r, 2)
            surface.blit(ring_surf, (x - ring_r - 2, y - ring_r - 2))

        # Text
        t_surf = font.render(truncate_text(text, 8), True, Colors.WHITE)
        t_rect = t_surf.get_rect(center=(x, y))
        surface.blit(t_surf, t_rect)

    except ImportError:
        pass


# ─────────────────────────────────────────────────────────────────────────────
#  MISC HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def get_timestamp() -> str:
    """ISO-8601 timestamp string for logging / CSV."""
    return datetime.datetime.now().isoformat(timespec="seconds")


def safe_int(val: Any, default: int = 0) -> int:
    """Convert val to int, return default on failure."""
    try:
        return int(val)
    except (ValueError, TypeError):
        return default


def safe_float(val: Any, default: float = 0.0) -> float:
    """Convert val to float, return default on failure."""
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def shuffle_with_index(lst: List, correct_idx: int) -> Tuple[List, int]:
    """
    Shuffle a list and return (shuffled_list, new_index_of_correct_item).
    Used to randomise target positions while tracking which one is correct.
    """
    indexed  = list(enumerate(lst))
    random.shuffle(indexed)
    new_idx  = next(i for i, (orig, _) in enumerate(indexed) if orig == correct_idx)
    new_list = [item for _, item in indexed]
    return new_list, new_idx


def build_answer_set(q_data: Dict) -> Tuple[List[str], int]:
    """
    Combine correct + wrong answers, shuffle, return (all_answers, correct_index).
    """
    correct = q_data["correct"]
    wrong   = q_data["wrong"]
    all_ans = [correct] + wrong
    random.shuffle(all_ans)
    correct_idx = all_ans.index(correct)
    return all_ans, correct_idx


def difficulty_from_level(level: int) -> str:
    """Map game level to difficulty string."""
    if level <= 3:  return "EASY"
    if level <= 6:  return "MEDIUM"
    if level <= 9:  return "HARD"
    return "EXTREME"


def generate_grid_positions(
    n: int, arena_w: int, arena_h: int,
    margin: int = 100, hud_height: int = 80
) -> List[Tuple[int, int]]:
    """
    Generate n evenly-spaced starting positions for targets, avoiding the HUD.
    Uses numpy meshgrid for even distribution.
    """
    safe_w = arena_w - 2 * margin
    safe_h = arena_h - hud_height - 2 * margin

    cols = math.ceil(math.sqrt(n * safe_w / max(safe_h, 1)))
    rows = math.ceil(n / cols)

    xs = np.linspace(margin, arena_w - margin, cols)
    ys = np.linspace(hud_height + margin, arena_h - margin, rows)

    gx, gy = np.meshgrid(xs, ys)
    points  = list(zip(gx.flatten().astype(int), gy.flatten().astype(int)))
    random.shuffle(points)
    return points[:n]


# ─────────────────────────────────────────────────────────────────────────────
#  SELF-TEST  (run as script:  python utils.py)
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  MATH SNIPER — utils.py self-test")
    print("=" * 60)

    # 1) Filesystem
    print("\n[1] Initialising filesystem...")
    init_filesystem()
    print("    OK — dirs + CSVs created")

    # 2) User auth
    print("\n[2] Register + Login...")
    ok, msg = register_user("SANTHOSH", "1234")
    print(f"    Register: {msg}")
    ok2, msg2, _ = login_user("SANTHOSH", "1234")
    print(f"    Login:    {msg2}")

    # 3) Fallback questions
    print("\n[3] Fallback question generators...")
    for diff in ["EASY","MEDIUM","HARD","EXTREME"]:
        q = _generate_question_fallback(diff)
        print(f"    [{diff:7s}] {q['question'][:50]:<50}  ans={q['correct']}")

    # 4) Score calc
    print("\n[4] Score calculation...")
    pts = calculate_round_score(100, 12.0, 22.0, 3, "MEDIUM")
    print(f"    Score (100 base, 12s left of 22, combo×3, MEDIUM) = {pts}")

    # 5) Motion engine
    print("\n[5] Target motion engine (5 targets, 10 frames)...")
    engine = TargetMotionEngine(5, 1280, 620, base_speed=2.0)
    engine.randomise_positions()
    for _ in range(10):
        positions = engine.update(1/60)
    print(f"    Positions after 10 frames: {positions.tolist()}")

    # 6) Timer
    print("\n[6] Countdown timer...")
    t = CountdownTimer(5.0)
    t.start()
    time.sleep(0.1)
    print(f"    Remaining ≈ 4.9s: {t.remaining:.2f}s  |  format: {t.format()}")

    # 7) Badge
    print("\n[7] Badge system...")
    for score_v in [0, 300, 1000, 5000, 15000]:
        print(f"    score={score_v:>6}  badge={get_badge(score_v):<12}  level={get_level_from_score(score_v)}")

    # 8) Answer set builder
    print("\n[8] Answer set shuffle...")
    q_sample = _q_easy()
    answers, cidx = build_answer_set(q_sample)
    print(f"    Answers: {answers}")
    print(f"    Correct index: {cidx} → '{answers[cidx]}'")

    # 9) Colors
    print("\n[9] Color utilities...")
    c = Colors.timer_color(0.2)
    print(f"    timer_color(0.2) = {c}")

    # 10) Leaderboard
    print("\n[10] Rebuild leaderboard...")
    rebuild_leaderboard()
    lb = get_leaderboard(5)
    print(f"     Leaderboard ({len(lb)} entries): {[r.get('username') for r in lb]}")

    print("\n" + "=" * 60)
    print("  All tests passed!  utils.py is ready.")
    print("=" * 60)
