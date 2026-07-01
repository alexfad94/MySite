"""Основной агент ИИ-куратора."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from src.prompts.scenarios import detect_scenario
from src.rag.indexer import index_knowledge_base, get_vectorstore
from src.rag.chain import create_curator_chain
from src.lms.stub_api import format_lms_context
from src.analytics.logger import log_query

load_dotenv()


@dataclass
class CuratorResponse:
    answer: str
    scenario: str
    level: str
    sources_used: bool


class CuratorAgent:
    """Оркестратор: RAG + LMS + промпты + аналитика."""

    def __init__(self, persist_dir: str | None = None):
        self.persist_dir = persist_dir or os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
        self._vectorstore = None

    @property
    def vectorstore(self):
        if self._vectorstore is None:
            persist_path = os.path.abspath(self.persist_dir)
            if not os.path.exists(persist_path):
                self._vectorstore = index_knowledge_base(persist_dir=persist_path)
            else:
                self._vectorstore = get_vectorstore(persist_dir=persist_path)
        return self._vectorstore

    def reindex(self) -> None:
        """Переиндексация базы знаний."""
        self._vectorstore = index_knowledge_base(
            persist_dir=self.persist_dir,
            force=True,
        )

    def ask(
        self,
        question: str,
        level: str = "beginner",
        module_filter: str | None = None,
        session_id: str | None = None,
    ) -> CuratorResponse:
        scenario = detect_scenario(question)
        lms_context = format_lms_context(
            module=int(module_filter) if module_filter else None
        )

        chain = create_curator_chain(
            vectorstore=self.vectorstore,
            level=level,
            scenario=scenario,
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            module_filter=module_filter,
        )

        answer = chain.invoke({
            "question": question,
            "lms_context": lms_context,
        })

        log_query(
            question=question,
            answer=answer,
            scenario=scenario,
            level=level,
            module_filter=module_filter,
            session_id=session_id,
        )

        return CuratorResponse(
            answer=answer,
            scenario=scenario,
            level=level,
            sources_used="📎 Источник" in answer or "Источник:" in answer,
        )
