"""Поиск по базе знаний с фильтрацией по метаданным."""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever


def create_retriever(
    vectorstore: Chroma,
    k: int = 4,
    module: str | None = None,
    resource_type: str | None = None,
    topic: str | None = None,
) -> VectorStoreRetriever:
    """Создаёт retriever с опциональным фильтром по метаданным."""
    search_kwargs: dict = {"k": k}
    filters: dict = {}

    if module:
        filters["module"] = str(module)
    if resource_type:
        filters["resource_type"] = resource_type
    if topic:
        filters["topic"] = topic

    if filters:
        search_kwargs["filter"] = filters

    return vectorstore.as_retriever(search_type="similarity", search_kwargs=search_kwargs)


def retrieve_with_metadata(
    vectorstore: Chroma,
    query: str,
    k: int = 4,
    module: str | None = None,
    resource_type: str | None = None,
) -> list[Document]:
    """Прямой поиск с метаданными для отладки и UI."""
    retriever = create_retriever(vectorstore, k=k, module=module, resource_type=resource_type)
    return retriever.invoke(query)


def format_context(docs: list[Document]) -> str:
    """Форматирует найденные документы для промпта."""
    if not docs:
        return "Релевантные материалы в базе знаний не найдены."

    parts = []
    for i, doc in enumerate(docs, 1):
        meta = doc.metadata
        header = (
            f"[{i}] {meta.get('source', 'unknown')} | "
            f"модуль: {meta.get('module', '—')} | "
            f"тип: {meta.get('resource_type', '—')} | "
            f"тема: {meta.get('topic', '—')}"
        )
        parts.append(f"{header}\n{doc.page_content}")

    return "\n\n---\n\n".join(parts)
