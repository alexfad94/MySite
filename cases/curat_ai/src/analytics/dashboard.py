"""Агрегация данных для дашборда аналитики."""

from collections import Counter
from datetime import datetime

import pandas as pd

from src.analytics.logger import load_query_log


def get_analytics_dataframe() -> pd.DataFrame:
    records = load_query_log()
    if not records:
        return pd.DataFrame(
            columns=[
                "timestamp", "question", "scenario", "level",
                "module_filter", "has_source_citation",
            ]
        )
    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="ISO8601", utc=True)
    return df


def scenario_summary() -> pd.DataFrame:
    df = get_analytics_dataframe()
    if df.empty:
        return pd.DataFrame({"scenario": [], "count": []})
    counts = df["scenario"].value_counts().reset_index()
    counts.columns = ["scenario", "count"]
    return counts


def level_summary() -> pd.DataFrame:
    df = get_analytics_dataframe()
    if df.empty:
        return pd.DataFrame({"level": [], "count": []})
    counts = df["level"].value_counts().reset_index()
    counts.columns = ["level", "count"]
    return counts


def top_questions(n: int = 10) -> pd.DataFrame:
    df = get_analytics_dataframe()
    if df.empty:
        return pd.DataFrame({"question": [], "count": []})
    counts = df["question"].value_counts().head(n).reset_index()
    counts.columns = ["question", "count"]
    return counts


def queries_over_time() -> pd.DataFrame:
    df = get_analytics_dataframe()
    if df.empty:
        return pd.DataFrame({"date": [], "count": []})
    daily = df.groupby(df["timestamp"].dt.date).size().reset_index(name="count")
    daily.columns = ["date", "count"]
    return daily


def citation_rate() -> float:
    df = get_analytics_dataframe()
    if df.empty:
        return 0.0
    return float(df["has_source_citation"].mean() * 100)


def generate_report_text() -> str:
    """Текстовый аналитический отчёт для документации."""
    df = get_analytics_dataframe()
    total = len(df)

    lines = [
        "# Аналитический отчёт по запросам к ИИ-куратору",
        f"\n**Дата формирования:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**Всего запросов:** {total}\n",
    ]

    if total == 0:
        lines.append("Данных пока нет. Задайте вопросы в чате куратора.")
        return "\n".join(lines)

    lines.append("## Распределение по сценариям\n")
    for _, row in scenario_summary().iterrows():
        pct = row["count"] / total * 100
        lines.append(f"- **{row['scenario']}**: {row['count']} ({pct:.1f}%)")

    lines.append("\n## Распределение по уровню\n")
    for _, row in level_summary().iterrows():
        lines.append(f"- **{row['level']}**: {row['count']}")

    lines.append(f"\n## Доля ответов с указанием источника: {citation_rate():.1f}%\n")

    lines.append("## Топ вопросов\n")
    for i, row in top_questions(5).iterrows():
        lines.append(f"{i + 1}. {row['question']} ({row['count']}×)")

    lines.append("\n## Рекомендации по улучшению контента\n")
    scenario_counts = Counter(df["scenario"].tolist())
    if scenario_counts.get("deadlines", 0) > total * 0.3:
        lines.append("- Много вопросов о дедлайнах → улучшить видимость расписания в LMS")
    if scenario_counts.get("difficulty", 0) > total * 0.2:
        lines.append("- Вопросы о сложности → добавить адаптивные траектории в FAQ")
    if citation_rate() < 80:
        lines.append("- Низкая доля ссылок на источники → проверить промпт и базу знаний")

    return "\n".join(lines)
