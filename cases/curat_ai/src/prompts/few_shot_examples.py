"""Few-shot примеры корректных и некорректных ответов."""

import json
from pathlib import Path

EXAMPLES_PATH = Path(__file__).resolve().parents[2] / "data" / "few_shot" / "examples.json"


def load_examples() -> dict:
    with open(EXAMPLES_PATH, encoding="utf-8") as f:
        return json.load(f)


def format_few_shot_block(max_correct: int = 2, max_incorrect: int = 2) -> str:
    """Форматирует few-shot блок для промпта."""
    data = load_examples()
    lines = ["## Примеры корректных ответов\n"]

    for ex in data["correct"][:max_correct]:
        lines.append(f"**Вопрос:** {ex['question']}")
        lines.append(f"**Ответ:** {ex['answer']}\n")

    lines.append("## Примеры некорректных ответов (так НЕ делать)\n")
    for ex in data["incorrect"][:max_incorrect]:
        lines.append(f"**Вопрос:** {ex['question']}")
        lines.append(f"**Плохой ответ:** {ex['bad_answer']}")
        lines.append(f"**Почему плохо:** {ex['why_bad']}")
        lines.append(f"**Правильный подход:** {ex['good_answer']}\n")

    return "\n".join(lines)
