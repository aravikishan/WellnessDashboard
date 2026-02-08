"""Application configuration for WellnessDashboard."""

import os

# Server
HOST = "0.0.0.0"
PORT = int(os.environ.get("WELLNESS_PORT", 8029))
DEBUG = os.environ.get("WELLNESS_DEBUG", "false").lower() == "true"

# Database
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "instance", "wellness.db")
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL", f"sqlite:///{DATABASE_PATH}"
)

# Application
APP_NAME = "WellnessDashboard"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Personalized Wellness Dashboard with Health Metrics Tracking"

# Testing flag
TESTING = False

# Wellness score weights (must sum to 1.0)
WELLNESS_SCORE_WEIGHTS = {
    "bmi": 0.25,
    "activity": 0.20,
    "sleep": 0.20,
    "hydration": 0.15,
    "mood": 0.10,
    "goal_completion": 0.10,
}

# BMI categories
BMI_CATEGORIES = {
    "underweight": {"min": 0, "max": 18.5, "label": "Underweight", "color": "#17a2b8"},
    "normal": {"min": 18.5, "max": 25.0, "label": "Normal", "color": "#28a745"},
    "overweight": {"min": 25.0, "max": 30.0, "label": "Overweight", "color": "#ffc107"},
    "obese": {"min": 30.0, "max": 100.0, "label": "Obese", "color": "#dc3545"},
}

# Default daily targets
DEFAULT_TARGETS = {
    "steps": 10000,
    "water_glasses": 8,
    "sleep_hours": 8.0,
    "calories": 2000,
    "exercise_minutes": 30,
}

# Mood labels
MOOD_LABELS = {
    1: "Very Bad",
    2: "Bad",
    3: "Neutral",
    4: "Good",
    5: "Excellent",
}

# Ideal ranges for scoring
IDEAL_RANGES = {
    "bmi": {"min": 18.5, "max": 24.9},
    "steps": {"min": 8000, "max": 15000},
    "sleep_hours": {"min": 7.0, "max": 9.0},
    "water_glasses": {"min": 8, "max": 12},
    "exercise_minutes": {"min": 30, "max": 90},
    "calories": {"min": 1500, "max": 2500},
}

# Activity levels
ACTIVITY_LEVELS = [
    "sedentary",
    "lightly_active",
    "moderately_active",
    "very_active",
    "extra_active",
]

# Gender options
GENDER_OPTIONS = ["male", "female", "other", "prefer_not_to_say"]

# Maximum streak days to track
MAX_STREAK_DISPLAY = 365
