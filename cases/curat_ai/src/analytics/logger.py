"""Логирование запросов для аналитики."""

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LOG_PATH = Path(__file__).resolve().parents[2] / "data" / "analytics" / "queries.jsonl"


def _log_path() -> Path:
    p = Path(os.getenv("ANALYTICS_LOG_PATH", DEFAULT_LOG_PATH))
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def log_query(
    question: str,
    answer: str,
    scenario: str,
    level: str,
    module_filter: str | None = None,
    session_id: str | None = None,
) -> dict:
    """Записывает запрос в JSONL."""
    record = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id or "anonymous",
        "question": question,
        "answer_preview": answer[:300],
        "scenario": scenario,
        "level": level,
        "module_filter": module_filter,
        "has_source_citation": "📎 Источник" in answer or "Источник:" in answer,
    }

    with open(_log_path(), "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record


def load_query_log(limit: int | None = None) -> list[dict]:
    path = _log_path()
    if not path.exists():
        return []

    records = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    if limit:
        return records[-limit:]
    return records
