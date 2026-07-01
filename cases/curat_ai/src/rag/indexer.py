"""Индексация базы знаний в Chroma."""

import os
import re
from pathlib import Path

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

KB_ROOT = Path(__file__).resolve().parents[2] / "data" / "knowledge_base"
DEFAULT_PERSIST_DIR = Path(__file__).resolve().parents[2] / "chroma_db"
COLLECTION_NAME = "curat_ai_kb"


def _parse_frontmatter(text: str) -> dict:
    """Извлекает метаданные из markdown (поля **Ключ:** значение)."""
    meta: dict = {}
    patterns = {
        "module": r"\*\*Модуль:\*\*\s*(.+)",
        "topic": r"\*\*Тема:\*\*\s*(.+)",
        "resource_type": r"\*\*Тип ресурса:\*\*\s*(.+)",
        "level": r"\*\*Уровень:\*\*\s*(.+)",
    }
    for key, pattern in patterns.items():
        m = re.search(pattern, text)
        if m:
            meta[key] = m.group(1).strip()
    return meta


def _infer_module_from_path(path: Path) -> str | None:
    m = re.search(r"module(\d+)", path.stem)
    return m.group(1) if m else None


def load_documents(kb_root: Path | None = None) -> list[Document]:
    """Загружает markdown-файлы с метаданными."""
    root = kb_root or KB_ROOT
    docs: list[Document] = []

    for md_path in root.rglob("*.md"):
        text = md_path.read_text(encoding="utf-8")
        meta = _parse_frontmatter(text)
        meta["source"] = md_path.name
        meta["path"] = str(md_path.relative_to(root))

        folder = md_path.parent.name
        if folder == "lectures":
            meta.setdefault("resource_type", "лекция")
        elif folder == "faq":
            meta.setdefault("resource_type", "FAQ")
        elif folder == "methods":
            meta.setdefault("resource_type", "методичка")

        if "module" not in meta:
            inferred = _infer_module_from_path(md_path)
            if inferred:
                meta["module"] = inferred

        docs.append(Document(page_content=text, metadata=meta))

    return docs


def get_embeddings() -> OpenAIEmbeddings:
    kwargs: dict = {}
    if api_key := os.getenv("OPENAI_API_KEY"):
        kwargs["openai_api_key"] = api_key
    if model := os.getenv("EMBEDDING_MODEL"):
        kwargs["model"] = model
    return OpenAIEmbeddings(**kwargs)


def index_knowledge_base(
    persist_dir: str | Path | None = None,
    kb_root: Path | None = None,
    force: bool = False,
) -> Chroma:
    """Индексирует базу знаний в Chroma. При force — переиндексация."""
    persist = Path(persist_dir or os.getenv("CHROMA_PERSIST_DIR", DEFAULT_PERSIST_DIR))

    if persist.exists() and not force:
        return get_vectorstore(persist_dir=persist)

    raw_docs = load_documents(kb_root)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n\n", "\n", " "],
    )
    chunks = splitter.split_documents(raw_docs)

    if persist.exists() and force:
        import shutil
        shutil.rmtree(persist)

    return Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=COLLECTION_NAME,
        persist_directory=str(persist),
    )


def get_vectorstore(persist_dir: str | Path | None = None) -> Chroma:
    persist = Path(persist_dir or os.getenv("CHROMA_PERSIST_DIR", DEFAULT_PERSIST_DIR))
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(persist),
    )
