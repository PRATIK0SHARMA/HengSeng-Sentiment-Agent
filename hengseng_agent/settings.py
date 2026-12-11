
import os
from pathlib import Path
from dotenv import load_dotenv

# Find the root project directory
ROOT_DIR = Path(__file__).resolve().parents[1]

# Load environment variables from the root .env file
load_dotenv(ROOT_DIR / ".env")

# API credentials
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN", "").strip()
EXA_API_KEY = os.getenv("EXA_API_KEY", "").strip()

# Apify Actor IDs (we will configure these later)
APIFY_ACTOR_LIHKG = os.getenv("APIFY_ACTOR_LIHKG", "").strip()
APIFY_ACTOR_TELEGRAM = os.getenv("APIFY_ACTOR_TELEGRAM", "").strip()
APIFY_ACTOR_NAVER = os.getenv("APIFY_ACTOR_NAVER", "").strip()

# Telegram channel configurations
TELEGRAM_HK_CHANNELS = os.getenv("TELEGRAM_HK_CHANNELS", "").strip()
TELEGRAM_KR_CHANNELS = os.getenv("TELEGRAM_KR_CHANNELS", "").strip()

# Important project paths
CONFIG_DIR = ROOT_DIR / "config"
DATA_DIR = ROOT_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

SOCIAL_DATA_DIR = RAW_DATA_DIR / "social"
NEWS_DATA_DIR = RAW_DATA_DIR / "news"
PRICE_DATA_DIR = RAW_DATA_DIR / "prices"

REPORTS_DIR = ROOT_DIR / "reports"
LOGS_DIR = ROOT_DIR / "logs"

ASSETS_FILE = CONFIG_DIR / "assets.csv"

# Create the directories if they do not exist
for directory in [
    CONFIG_DIR,
    SOCIAL_DATA_DIR,
    NEWS_DATA_DIR,
    PRICE_DATA_DIR,
    PROCESSED_DATA_DIR,
    REPORTS_DIR,
    LOGS_DIR,
]:
    directory.mkdir(parents=True, exist_ok=True)
