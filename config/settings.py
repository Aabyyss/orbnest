"""
Application Settings & Configuration
Centralizes path resolution, environment variables, multi-provider AI configs,
and domain constants.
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

# Multi-Provider AI Engine Configurations
# Supported Providers:
# 1. "Built-in Offline Intelligence" (100% Free, zero setup, no key, no quota limits)
# 2. "Groq (Free Ultra-Fast LLM)" (100% Free API key at groq.com, Llama-3.3 70B & 8B)
# 3. "OpenRouter (Free Models)" (Free API key at openrouter.ai, access to free open-source models)
# 4. "Ollama (Local Offline LLM)" (100% Free, runs entirely on your machine via localhost:11434)
# 5. "OpenAI" (Paid API key for GPT-4o / GPT-4o-mini)

AI_PROVIDER = os.getenv("AI_PROVIDER", "Built-in Offline Intelligence").strip()

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

# Groq (Free Tier with high rate limits)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

# OpenRouter (Free Tier)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.2-3b-instruct:free").strip()

# Ollama (Local)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1").strip()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2").strip()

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
