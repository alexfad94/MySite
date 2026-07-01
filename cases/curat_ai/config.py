"""Конфигурация кейса CuratAI."""
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent
CHROMA_DIR = CASE_DIR / "chroma_db"
DATA_DIR = CASE_DIR / "data"
ANALYTICS_LOG = DATA_DIR / "analytics" / "queries.jsonl"

DEMO_PORT = 8502
STREAMLIT_APP = CASE_DIR / "app" / "streamlit_app.py"
