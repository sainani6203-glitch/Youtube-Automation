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
        0: "Ancient Civilizations & Lost Cities (Pracheen Sabhyathalu & Luptanagaralu)",         # Monday
        1: "Ancient Temples & Architecture (Pracheen Mandiralu & Adbhutha Vasthukala)",              # Tuesday
        2: "Archaeological Discoveries (Purathathva Shodhlu & Rahasyalu)",                  # Wednesday
        3: "Ancient Science & Technology (Vedic Vignanam & Pracheen Tech)",                # Thursday
        4: "Scriptures, Legends & Mysteries (Puranika Kathaen & Adbhutha Rahasyalu)",             # Friday
        5: "Forgotten Kings & Historical Mysteries (Marichipoyina Rajulu & Itihasika Rahasyalu)",      # Saturday
        6: "Ancient Indian Mysteries & Best-Performing Topic (Bharatheeya Pracheen Rahasyalu)", # Sunday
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
        "Ancient Civilizations & Lost Cities (Pracheen Sabhyathalu & Luptanagaralu)": "PLLuMRvtViNgY",
        "Ancient Temples & Architecture (Pracheen Mandiralu & Adbhutha Vasthukala)": "PLLuMRvtViNgY",
        "Archaeological Discoveries (Purathathva Shodhlu & Rahasyalu)": "PLLuMRvtViNgY",
        "Ancient Science & Technology (Vedic Vignanam & Pracheen Tech)": "PLLuMRvtViNgY",
        "Scriptures, Legends & Mysteries (Puranika Kathaen & Adbhutha Rahasyalu)": "PLLuMRvtViNgY",
        "Forgotten Kings & Historical Mysteries (Marichipoyina Rajulu & Itihasika Rahasyalu)": "PLLuMRvtViNgY",
        "Ancient Indian Mysteries & Best-Performing Topic (Bharatheeya Pracheen Rahasyalu)": "PLLuMRvtViNgY",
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
