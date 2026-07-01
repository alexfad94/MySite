"""Конфигурация кейса AI-ассистент для поддержки клиентов."""
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent
DATA_DIR = CASE_DIR / "data"
DOCS_DIR = DATA_DIR / "docs"

FAQ_PATH = DATA_DIR / "faqs.json"
DOCS_GLOB = "doc*.txt"
INDEX_PATH = DATA_DIR / "faiss_index.bin"
META_PATH = DATA_DIR / "faqs_metadata.npy"

EMBEDDING_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4.1-mini"

SYSTEM_PROMPT = (
    "Ты AI-ассистент для поддержки клиентов. Отвечай строго по внутренней базе "
    "знаний компании. Если в контексте нет точного ответа — честно скажи, что "
    "не знаешь, и предложи оставить заявку через форму обратной связи на сайте "
    "или написать на support@example.com. Не выдумывай информацию."
)
