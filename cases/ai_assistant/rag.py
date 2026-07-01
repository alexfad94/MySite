"""
RAG-ассистент для поддержки клиентов.
Поиск по базе знаний (FAQ + документы) и генерация ответа через OpenAI.
"""

import json
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np
from openai import OpenAI

from . import config

_client: Optional[OpenAI] = None
_index: Optional[faiss.Index] = None
_faqs: List[Dict[str, str]] = []


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def _build_embeddings(texts: List[str]) -> np.ndarray:
    client = get_client()
    resp = client.embeddings.create(
        model=config.EMBEDDING_MODEL,
        input=texts,
    )
    return np.array([d.embedding for d in resp.data], dtype="float32")


def _load_text_docs() -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    if not config.DOCS_DIR.exists():
        return items
    for path in sorted(config.DOCS_DIR.glob(config.DOCS_GLOB)):
        content = path.read_text(encoding="utf-8").strip()
        lines = content.split("\n")
        title = lines[0].strip().rstrip("- ") if lines else path.stem
        body_lines = [
            line for line in lines[1:] if line.strip() and not line.strip().startswith("---")
        ]
        body = "\n".join(body_lines).strip() if body_lines else content
        items.append({"question": title, "answer": body, "source": path.name})
    return items


def _load_faqs() -> List[Dict[str, str]]:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    faqs: List[Dict[str, str]] = []
    if config.FAQ_PATH.exists():
        with config.FAQ_PATH.open("r", encoding="utf-8") as f:
            faqs = json.load(f)
    docs = _load_text_docs()
    combined = faqs + docs
    if not combined:
        combined = [
            {
                "question": "Какие услуги вы оказываете?",
                "answer": (
                    "Мы занимаемся разработкой веб-приложений, Telegram-ботов, "
                    "интернет-магазинов, автоматизацией CRM, корпоративных сайтов "
                    "и AI-ассистентов для поддержки клиентов."
                ),
            },
            {
                "question": "Как с вами связаться?",
                "answer": (
                    "Вы можете оставить заявку через форму обратной связи "
                    "на сайте на странице «Контакты»."
                ),
            },
        ]
    return combined


def _build_index() -> Tuple[faiss.Index, List[Dict[str, str]]]:
    faqs = _load_faqs()
    texts = [f"Вопрос: {f['question']}\nОтвет: {f['answer']}" for f in faqs]
    vectors = _build_embeddings(texts)
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(config.INDEX_PATH))
    np.save(config.META_PATH, np.array(faqs, dtype=object))
    return index, faqs


def _load_index() -> Tuple[faiss.Index, List[Dict[str, str]]]:
    if not config.INDEX_PATH.exists() or not config.META_PATH.exists():
        return _build_index()
    index = faiss.read_index(str(config.INDEX_PATH))
    faqs_arr = np.load(config.META_PATH, allow_pickle=True)
    return index, list(faqs_arr.tolist())


def _ensure_index() -> None:
    global _index, _faqs
    if _index is None or not _faqs:
        _index, _faqs = _load_index()


def _retrieve_similar(
    message: str,
    top_k: int = 3,
) -> List[Dict[str, str]]:
    _ensure_index()
    assert _index is not None

    client = get_client()
    resp = client.embeddings.create(
        model=config.EMBEDDING_MODEL,
        input=[message],
    )
    query_vec = np.array([resp.data[0].embedding], dtype="float32")
    faiss.normalize_L2(query_vec)
    scores, indices = _index.search(query_vec, top_k)

    results: List[Dict[str, str]] = []
    for i, score in zip(indices[0], scores[0]):
        if i < 0:
            continue
        faq = _faqs[i]
        results.append(
            {
                "question": faq.get("question", ""),
                "answer": faq.get("answer", ""),
                "score": float(score),
            }
        )
    return results


def generate_answer(message: str, top_k: int = 3) -> Dict:
    """Сгенерировать ответ ассистента по базе знаний кейса."""
    related = _retrieve_similar(message, top_k=top_k)
    context_blocks = [
        f"Вопрос: {item['question']}\nОтвет: {item['answer']}" for item in related
    ]
    context_text = "\n\n".join(context_blocks) if context_blocks else "Нет контекста."

    user_prompt = (
        f"Контекст:\n{context_text}\n\n"
        f"Вопрос пользователя:\n{message}\n\n"
        "Сформируй ответ строго на основе контекста. Если информации в контексте "
        "недостаточно — сообщи, что не знаешь, и предложи обратиться в поддержку."
    )

    client = get_client()
    completion = client.chat.completions.create(
        model=config.CHAT_MODEL,
        messages=[
            {"role": "system", "content": config.SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        max_tokens=500,
    )
    return {
        "answer": completion.choices[0].message.content.strip(),
        "context": related,
    }
