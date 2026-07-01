"""Заглушка API интеграции с LMS."""

import csv
import json
from datetime import datetime
from pathlib import Path

LMS_DIR = Path(__file__).resolve().parents[2] / "data" / "lms"


def load_schedule() -> dict:
    path = LMS_DIR / "schedule.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_assignments() -> list[dict]:
    path = LMS_DIR / "assignments.csv"
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def get_upcoming_deadlines(days_ahead: int = 14) -> list[dict]:
    """Задания с дедлайном в ближайшие N дней."""
    today = datetime.now().date()
    result = []
    for row in load_assignments():
        try:
            deadline = datetime.strptime(row["deadline"], "%Y-%m-%d").date()
        except (KeyError, ValueError):
            continue
        delta = (deadline - today).days
        if 0 <= delta <= days_ahead:
            result.append({**row, "days_left": delta})
    return sorted(result, key=lambda x: x["deadline"])


def get_schedule_by_module(module: int | None = None) -> list[dict]:
    events = load_schedule().get("events", [])
    if module is not None:
        events = [e for e in events if e.get("module") == module]
    return events


def format_lms_context(module: int | None = None) -> str:
    """Текстовый контекст LMS для промпта."""
    schedule = get_schedule_by_module(module)
    deadlines = get_upcoming_deadlines()

    lines = ["### Расписание"]
    for e in schedule[:8]:
        lines.append(
            f"- {e['date']} {e['time']}: {e['title']} (модуль {e['module']}, {e['type']})"
        )

    lines.append("\n### Ближайшие дедлайны")
    if deadlines:
        for d in deadlines:
            lines.append(
                f"- {d['title']} (модуль {d['module']}): до {d['deadline']}, "
                f"осталось {d['days_left']} дн., max {d['max_score']} б."
            )
    else:
        lines.append("- Нет дедлайнов в ближайшие 14 дней")

    return "\n".join(lines)


def export_schedule_csv(output_path: Path | None = None) -> Path:
    """Экспорт расписания в CSV (имитация выгрузки LMS)."""
    events = load_schedule().get("events", [])
    out = output_path or LMS_DIR / "schedule_export.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id", "title", "module", "type", "date", "time", "duration_minutes"],
        )
        writer.writeheader()
        writer.writerows(events)
    return out
