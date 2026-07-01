"""Кейс: AI-ассистент для поддержки клиентов (RAG + чат-виджет)."""

from .meta import CASE_ID, META
from .rag import generate_answer

__all__ = ["CASE_ID", "META", "generate_answer"]
