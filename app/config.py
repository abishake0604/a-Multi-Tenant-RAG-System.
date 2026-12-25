"""Shared paths and environment loading."""
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
STORAGE_DIR = BASE_DIR / "storage"
VECTOR_DB_DIR = BASE_DIR / "vector_db"
LOG_DIR = BASE_DIR / "logs"
MODELS_DIR = BASE_DIR / "models"

load_dotenv(BASE_DIR / ".env")
