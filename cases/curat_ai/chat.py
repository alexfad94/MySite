"""Адаптер чат-бота CuratAI для виджета на сайте портфолио."""

import os
import sys
from typing import Dict

from . import config

_agent = None


def _ensure_env() -> None:
    case_root = str(config.CASE_DIR)
    if case_root not in sys.path:
        sys.path.insert(0, case_root)
    os.environ.setdefault("CHROMA_PERSIST_DIR", str(config.CHROMA_DIR))
    os.environ.setdefault("ANALYTICS_LOG_PATH", str(config.ANALYTICS_LOG))


def _get_agent():
    global _agent
    _ensure_env()
    if _agent is None:
        from src.curator.agent import CuratorAgent

        _agent = CuratorAgent(persist_dir=str(config.CHROMA_DIR))
    return _agent


def generate_answer(message: str, top_k: int = 3, **kwargs) -> Dict:
    """Сгенерировать ответ куратора (для POST /chat)."""
    level = kwargs.get("level", "beginner")
    resp = _get_agent().ask(
        question=message,
        level=level,
        session_id="portfolio_widget",
    )
    return {
        "answer": resp.answer,
        "scenario": resp.scenario,
        "level": resp.level,
        "sources_used": resp.sources_used,
    }
