"""All settings, read from environment variables (or a .env file)."""
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv
    load_dotenv(PROJECT_DIR / ".env")
except ImportError:
    # Lets mock mode run even before the dependencies are installed.
    pass

TASKS_FILE = PROJECT_DIR / "data" / "tasks.json"
MAX_STEPS = 4
TEMPERATURE = 0
MAX_TITLE_LENGTH = 200

# Gemini offers an OpenAI-compatible API, so the same library works for both.
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def get_llm_settings():
    """Return the API settings, or None if no API key is set.

    OPENAI_API_KEY wins if both keys are present.
    """
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()

    if openai_key:
        return {"provider": "OpenAI", "api_key": openai_key,
                "base_url": os.getenv("OPENAI_BASE_URL") or None,
                "model": os.getenv("OPENAI_MODEL") or "gpt-4o-mini"}
    if gemini_key:
        return {"provider": "Gemini", "api_key": gemini_key,
                "base_url": GEMINI_BASE_URL,
                "model": os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"}
    return None


def mock_mode_requested():
    return os.getenv("MOCK_MODE", "").strip().lower() in ("1", "true", "yes")
