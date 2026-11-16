"""
Application Settings & Configuration
Centralizes path resolution, environment variables, and domain constants.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables from .env if present
ENV_FILE = BASE_DIR / ".env"
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
else:
    load_dotenv()

# Database path
DEFAULT_DB_PATH = DATA_DIR / "command_center.db"
DB_PATH = Path(os.getenv("COMMAND_CENTER_DB_PATH", str(DEFAULT_DB_PATH)))
if not DB_PATH.is_absolute():
    DB_PATH = BASE_DIR / DB_PATH
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# OpenAI Settings
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

# Domain Constants
TASK_PRIORITIES = ["Low", "Medium", "High", "Urgent"]
TASK_STATUSES = ["Pending", "In Progress", "Completed"]

EXPENSE_TYPES = ["Expense", "Income"]
EXPENSE_CATEGORIES = [
    "Housing",
    "Food & Dining",
    "Transportation",
    "Utilities",
    "Healthcare",
    "Entertainment",
    "Shopping",
    "Work & Education",
    "Salary",
    "Investment",
    "Freelance",
    "Other",
]

HABIT_FREQUENCIES = ["Daily", "Weekly"]

# Document settings
ALLOWED_DOCUMENT_EXTENSIONS = [".pdf", ".txt"]
MAX_DOCUMENT_SIZE_MB = 20
