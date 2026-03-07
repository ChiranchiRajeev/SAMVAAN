# config.py
import os
from pathlib import Path

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent

# -------------------------------
# DATABASE CONFIGURATION
# -------------------------------
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "Rajeevsonu@2005"),
    "database": os.getenv("MYSQL_DATABASE", "samvaan_db"),
    "raise_on_warnings": True
}

# -------------------------------
# SECURITY & AUTH
# -------------------------------
SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-change-me-2026-samvaan")
BCRYPT_ROUNDS = 12

# Session timeout (minutes)
SESSION_TIMEOUT_MINUTES = 60

# -------------------------------
# NLP THRESHOLDS & SETTINGS
# -------------------------------
# Urgency keyword scores
URGENCY_KEYWORDS = {
    "high": ["urgent", "immediately", "emergency", "danger", "critical", "life", "threat", "accident", "fire", "hospital", "now", "asap", "today"],
    "medium": ["serious", "important", "quickly", "soon", "weeks", "month", "delay", "problem", "issue"],
    "low": ["suggestion", "feedback", "normal", "routine", "maintenance"]
}

URGENCY_SCORES = {"high": 3, "medium": 2, "low": 1}
DEFAULT_URGENCY = "medium"

# Similarity threshold for showing "similar issues"
SIMILARITY_THRESHOLD = 0.65   # cosine similarity (0–1)

# Sentiment (emotion) thresholds (TextBlob polarity)
EMOTION_THRESHOLD = {
    "very_negative": -0.6,
    "negative": -0.2,
    "neutral": 0.2,
    "positive": 0.6
}

# -------------------------------
# PATHS
# -------------------------------
MODELS_DIR = BASE_DIR / "models"
DATA_DIR = BASE_DIR / "data"

CLASSIFIER_MODEL_PATH = MODELS_DIR / "issue_classifier.pkl"
POLICIES_CSV_PATH = DATA_DIR / "policies.csv"

# -------------------------------
# DEPARTMENTS → realistic mapping (will be used in classification)
# You can expand this later
# -------------------------------
DEPARTMENT_KEYWORDS = {
    "Water": ["water", "tap", "supply", "leak", "pipe", "drinking", "sewage", "borewell", "tank"],
    "Electricity": ["electricity", "power", "light", "bill", "meter", "transformer", "pole", "voltage"],
    "Roads": ["road", "pothole", "street", "drain", "flyover", "traffic", "footpath", "repair"],
    "Health": ["hospital", "doctor", "medicine", "health", "vaccination", "ambulance", "clinic"],
    "Education": ["school", "teacher", "college", "book", "admission", "mid day meal", "education"]
}

# Default department if no match
DEFAULT_DEPARTMENT = "General"

# -------------------------------
# STATUS OPTIONS
# -------------------------------
ISSUE_STATUSES = [
    "Open",
    "Under Review",
    "In Progress",
    "Resolved",
    "Rejected",
    "Closed"
]

DEFAULT_ISSUE_STATUS = "Open"