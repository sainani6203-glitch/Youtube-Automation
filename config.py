import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
AUTOMATION_MODE = os.getenv("AUTOMATION_MODE", "semi-automated")
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "Telugu")
LANGUAGES = [lang.strip() for lang in os.getenv("LANGUAGES", "Telugu,Hindi").split(",")]

# Directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
READY_TO_REVIEW_DIR = os.path.join(BASE_DIR, "ready_to_review")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

for d in [OUTPUT_DIR, READY_TO_REVIEW_DIR, ASSETS_DIR]:
    os.makedirs(d, exist_ok=True)

# Topic Rotation Schedule (Language-Specific Niches)
TOPIC_SCHEDULE = {
    "Telugu": {
        0: "Physical Geography",              # Monday
        1: "World Geography",                 # Tuesday
        2: "Ocean Geography",                 # Wednesday
        3: "Climate & Environment",           # Thursday
        4: "Historical Geography – Indian & World Ancient Civilizations, Historical Places, Monuments, Lost Cities, Ancient Trade Routes & Geography That Shaped History",  # Friday
        5: "Earth & Space",                   # Saturday
        6: "Physical / Ocean Geography",      # Sunday
    },
    "Hindi": {
        0: "Ancient Civilizations & Lost Cities",         # Monday
        1: "Ancient Temples & Architecture",              # Tuesday
        2: "Archaeological Discoveries",                  # Wednesday
        3: "Ancient Science & Technology",                # Thursday
        4: "Scriptures, Legends & Mysteries",             # Friday
        5: "Forgotten Kings & Historical Mysteries",      # Saturday
        6: "Ancient Indian Mysteries & Best-Performing Topic", # Sunday
    }
}

def get_category_theme(language: str, weekday: int) -> str:
    lang_schedules = TOPIC_SCHEDULE.get(language, TOPIC_SCHEDULE.get("Telugu", {}))
    if isinstance(lang_schedules, dict):
        return lang_schedules.get(weekday, "Incredible Mysteries and Science Facts")
    return "Incredible Mysteries and Science Facts"

# YouTube Playlist IDs (Language-specific)
CATEGORY_PLAYLISTS = {
    "Telugu": {
        "Physical Geography": "PLLuMRvtViNgY",
        "World Geography": "PLLuMRvtViNgY",
        "Ocean Geography": "PLLuMRvtViNgY",
        "Climate & Environment": "PLLuMRvtViNgY",
        "Historical Geography": "PLLuMRvtViNgY",
        "Historical Geography – Indian & World Ancient Civilizations, Historical Places, Monuments, Lost Cities, Ancient Trade Routes & Geography That Shaped History": "PLLuMRvtViNgY",
        "Earth & Space": "PLY8JQleszkVY",
        "Physical / Ocean Geography": "PLLuMRvtViNgY",
    },
    "Hindi": {
        "Ancient Civilizations & Lost Cities": "PLFekJAi51I5k",
        "Ancient Temples & Architecture": "PLFekJAi51I5k",
        "Archaeological Discoveries": "PLFekJAi51I5k",
        "Ancient Science & Technology": "PLFekJAi51I5k",
        "Scriptures, Legends & Mysteries": "PLFekJAi51I5k",
        "Forgotten Kings & Historical Mysteries": "PLFekJAi51I5k",
        "Ancient Indian Mysteries & Best-Performing Topic": "PLFekJAi51I5k",
    }
}
