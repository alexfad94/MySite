# Архитектура промптов и RAG-схемы CuratAI

> Документ для переноса в Google Docs. Описывает MVP ИИ-куратора образовательной платформы.

---

## 1. Обзор системы

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Streamlit  │────▶│ CuratorAgent │────▶│  OpenAI API │
│     UI      │     └──────┬───────┘     └─────────────┘
└─────────────┘            │
                    ┌──────┼──────┐
                    ▼      ▼      ▼
              ┌────────┐ ┌────┐ ┌──────────┐
              │ Chroma │ │LMS │ │ Analytics│
              │  RAG   │ │stub│ │  JSONL   │
              └────────┘ └────┘ └──────────┘
```

**Стек:** OpenAI API (GPT-4o-mini + embeddings из `EMBEDDING_MODEL`), LangChain LCEL, Chroma, Streamlit.

---

## 2. Архитектура промптов

### 2.1 Роль куратора

| Параметр | Значение |
|----------|----------|
| Роль | ИИ-куратор курса «Основы Python» |
| Стиль | Наставнический, поддерживающий, обращение на «вы» |
| Задачи | Навигация по материалам, дедлайны, учебные вопросы, рекомендации |

Файл: `src/prompts/system_prompt.py`

### 2.2 Сценарии ответов

| Сценарий | Триггеры | Поведение |
|----------|----------|-----------|
| `deadlines` | дедлайн, срок, сдать, расписание | Данные LMS, правила опоздания из FAQ |
| `difficulty` | сложно, не понимаю, уровень | Траектория по уровню студента |
| `learning` | объясни, что такое, функция, класс | RAG по лекциям, примеры кода |
| `recommendations` | рекомендуй, посоветуй, литература | Материалы из KB по модулю |
| `general` | прочее | Комбинация RAG + LMS |

Определение сценария: keyword-matching в `src/prompts/scenarios.py` (MVP). В продакшене — классификатор на LLM.

### 2.3 Жёсткие ограничения

1. **Не выставляет оценки** — нет доступа к системе оценивания
2. **Не меняет расписание** — только чтение LMS
3. **Всегда ссылается на источник** — блок `📎 Источник:` в конце ответа
4. **Не выдумывает факты** — при отсутствии контекста направляет к преподавателю

### 2.4 Адаптация уровня сложности

| Уровень | Параметр | Инструкция в промпте |
|---------|----------|----------------------|
| Начинающий | `beginner` | Простой язык, базовые примеры, модули 1–2 |
| Продвинутый | `advanced` | Терминология, SOLID/MRO, модуль 3, литература |

Выбор уровня — в UI Streamlit, передаётся в `build_system_prompt(level=...)`.

### 2.5 Few-shot обучение

Файл `data/few_shot/examples.json`:
- **correct** — 3 примера хороших ответов (дедлайны, обучение beginner/advanced)
- **incorrect** — 3 антипримера (оценки, перенос дедлайна, ответ без источника)

Блок встраивается в system prompt через `format_few_shot_block()`.

---

## 3. RAG-схема

### 3.1 Источники данных

```
data/knowledge_base/
├── lectures/     # Лекции (module1–3)
├── methods/      # Методички
└── faq/          # FAQ (дедлайны, сложность)
```

### 3.2 Метаданные документов

| Поле | Описание | Пример |
|------|----------|--------|
| `module` | Номер модуля | `1`, `общий` |
| `topic` | Тема | `Функции в Python` |
| `resource_type` | Тип | `лекция`, `FAQ`, `методичка` |
| `level` | Уровень | `начинающий`, `продвинутый` |
| `source` | Имя файла | `module2_functions.md` |

Парсинг из markdown-заголовков `**Ключ:** значение` в `indexer.py`.

### 3.3 Пайплайн индексации

1. Загрузка `.md` файлов → `Document` с метаданными
2. Chunking: `RecursiveCharacterTextSplitter` (800 символов, overlap 120)
3. Embeddings: OpenAI (модель из `EMBEDDING_MODEL`, по умолчанию в `.env.example` — `text-embedding-3-small`)
4. Хранение: Chroma (`chroma_db/`, collection `curat_ai_kb`)

### 3.4 Поиск

- **Similarity search** top-k=4
- **Фильтрация по метаданным:** `module`, `resource_type`, `topic`
- Контекст форматируется с заголовками `[N] source | модуль | тип | тема`

### 3.5 LCEL-цепочка

```
question → retriever → format_context ─┐
lms_context ─────────────────────────┼→ prompt → GPT → answer
few_shot ────────────────────────────┘
```

Файл: `src/rag/chain.py`

---

## 4. Интеграция LMS (заглушка)

| Файл | Формат | Содержимое |
|------|--------|------------|
| `data/lms/schedule.json` | JSON | Расписание занятий |
| `data/lms/assignments.csv` | CSV | Задания и дедлайны |

API: `src/lms/stub_api.py`
- `load_schedule()`, `load_assignments()`
- `get_upcoming_deadlines(days_ahead=14)`
- `format_lms_context(module)` — текст для промпта
- `export_schedule_csv()` — имитация выгрузки

---

## 5. Аналитика

### 5.1 Логирование

Каждый запрос → `data/analytics/queries.jsonl` (JSONL):

```json
{
  "id": "uuid",
  "timestamp": "ISO8601",
  "session_id": "...",
  "question": "...",
  "answer_preview": "первые 300 символов",
  "scenario": "deadlines",
  "level": "beginner",
  "module_filter": null,
  "has_source_citation": true
}
```

### 5.2 Дашборд (Streamlit)

- Метрики: всего запросов, сессий, % ответов с источником
- Графики: pie по сценариям, bar по уровню, timeline по дням
- Топ вопросов, экспорт MD-отчёта

### 5.3 Структура отчёта

См. `docs/ANALYTICS_REPORT.md`

---

## 6. Структура репозитория

```
CuratAI/
├── app/streamlit_app.py      # UI
├── src/
│   ├── prompts/              # Промпты и сценарии
│   ├── rag/                  # Индексация, retriever, chain
│   ├── curator/              # CuratorAgent
│   ├── lms/                  # LMS stub
│   └── analytics/            # Logger + dashboard
├── data/
│   ├── knowledge_base/       # База знаний
│   ├── lms/                  # Данные LMS
│   ├── few_shot/             # Few-shot примеры
│   └── analytics/            # Логи запросов
├── scripts/                  # CLI-скрипты
└── docs/                     # Документация
```

---

## 7. Дальнейшее развитие (post-MVP)

- Классификатор сценариев на LLM вместо keywords
- Гибридный поиск (BM25 + vector)
- Auth и персонализация по student_id из LMS
- Webhook для авто-переиндексации при обновлении материалов
- A/B тестирование промптов
