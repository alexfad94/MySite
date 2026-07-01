"""
RAG-чатбот для FAQ основного сайта (data/faqs.json).
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

_FAQ_PATH = DATA_DIR / "faqs.json"
_INDEX_PATH = DATA_DIR / "faiss_index.bin"
_META_PATH = DATA_DIR / "faqs_metadata.npy"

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
        model="text-embedding-3-small",
        input=texts,
    )
    return np.array([d.embedding for d in resp.data], dtype="float32")


def _load_faqs() -> List[Dict[str, str]]:
    if not _FAQ_PATH.exists():
        return []
    with _FAQ_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def _build_index() -> Tuple[faiss.Index, List[Dict[str, str]]]:
    faqs = _load_faqs()
    texts = [f"Вопрос: {f['question']}\nОтвет: {f['answer']}" for f in faqs]
    vectors = _build_embeddings(texts)
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(_INDEX_PATH))
    np.save(_META_PATH, np.array(faqs, dtype=object))
    return index, faqs


def _load_index() -> Tuple[faiss.Index, List[Dict[str, str]]]:
    if not _INDEX_PATH.exists() or not _META_PATH.exists():
        return _build_index()
    index = faiss.read_index(str(_INDEX_PATH))
    faqs_arr = np.load(_META_PATH, allow_pickle=True)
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
        model="text-embedding-3-small",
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
    """FAQ-ассистент основного сайта (data/faqs.json)."""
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

    system_prompt = (
        "Ты FAQ-ассистент для сайта по разработке веб-сервисов и автоматизации. "
        "Отвечай кратко, по делу и на русском языке. Если в контексте нет точного "
        "ответа, отвечай общими фразами и предлагай оставить заявку через форму контактов."
    )

    client = get_client()
    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        max_tokens=500,
    )
    return {
        "answer": completion.choices[0].message.content.strip(),
        "context": related,
    }
