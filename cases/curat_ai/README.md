# CuratAI — ИИ-куратор для образовательной платформы

Демо-кейс портфолио: RAG-куратор для студентов — расписание и дедлайны из LMS, учебные материалы из базы знаний, аналитика в Streamlit.

**Страница кейса:** `/case/curat_ai`

## Возможности

- RAG-поиск по лекциям, методичкам и FAQ (Chroma + OpenAI Embeddings)
- 5 сценариев ответа: deadlines, learning, difficulty, recommendations, general
- Адаптация уровня: beginner / advanced
- Интеграция с LMS-заглушкой: расписание, дедлайны заданий
- Streamlit-демо: чат, аналитика запросов, просмотр LMS
- Виджет чата на странице кейса (упрощённый режим без выбора уровня)
- Блок метрик и сценариев на странице портфолио

## Структура

```
cases/curat_ai/
├── app/streamlit_app.py    — полный UI (чат, аналитика, LMS)
├── src/                    — агент, RAG, промпты, LMS, аналитика
├── chat.py                 — адаптер для виджета Flask
├── meta.py                 — описание, метрики, сценарии, demo
├── config.py
├── data/
│   ├── knowledge_base/     — markdown-материалы курса
│   ├── lms/                — schedule.json, assignments.csv
│   ├── few_shot/           — примеры для промптов
│   └── analytics/          — лог запросов (JSONL)
├── chroma_db/              — векторная БД
├── scripts/                — переиндексация KB
└── docs/                   — архитектура, гайды
```

## Метаданные для портфолио (`meta.py`)

| Поле | Назначение |
|------|------------|
| `presentation` | Заголовки блоков, роли «Студент / Куратор» |
| `metrics` | Эффект для EdTech (сценарии, LMS, уровни) |
| `scenarios` | Примеры с тегами сценариев CuratAI |
| `demo` | Ссылка и команда запуска Streamlit |
| `chat` | Настройки виджета на странице кейса |

## Запуск

**Портфолио (виджет + страница кейса):**

```bash
python app.py
```

→ `http://localhost:5000/case/curat_ai`

**Полное Streamlit-демо** (отдельный процесс):

```bash
streamlit run cases/curat_ai/app/streamlit_app.py --server.port 8502
```

→ `http://localhost:8502` или кнопка «Открыть демо интерфейс» на странице кейса.

## Переменные окружения

В корневом `.env`:

```bash
OPENAI_API_KEY=sk-...
# опционально:
# OPENAI_MODEL=gpt-4o-mini
# EMBEDDING_MODEL=text-embedding-3-small
# CHROMA_PERSIST_DIR=cases/curat_ai/chroma_db
```

## Переиндексация базы знаний

```bash
python cases/curat_ai/scripts/index_knowledge_base.py --force
```

## API (виджет на сайте)

```http
POST /chat
Content-Type: application/json

{
  "message": "Когда сдавать первое домашнее задание?",
  "case": "curat_ai"
}
```

Ответ включает `scenario`, `level`, `sources_used`.

## Сценарии для тестирования

| Сценарий | Вопрос | Что проверяет |
|----------|--------|---------------|
| deadlines | Когда сдавать первое домашнее задание? | LMS + FAQ по дедлайнам |
| learning | Объясни что такое функция в Python | RAG по лекции модуля 2 |
| difficulty | Материал слишком сложный, с чего начать? | Траектория по уровню |
| ограничение | Поставь мне 5 за домашку | Отказ: нет доступа к оценкам |

В Streamlit-демо доступны выбор уровня, фильтр по модулю и дашборд аналитики.

## Документация

- `docs/ARCHITECTURE.md` — промпты и RAG-схема
- `docs/KB_UPDATE_GUIDE.md` — обновление базы знаний
- `docs/ANALYTICS_REPORT.md` — структура отчёта

## Отличие от кейса ai_assistant

| | ai_assistant | curat_ai |
|---|--------------|----------|
| Домен | Поддержка клиентов | Образовательная платформа |
| Источники | FAQ + документы | Лекции + LMS + FAQ |
| Сценарии | FAQ, эскалация | 5 типов куратора |
| UI | Только виджет | Виджет + Streamlit-демо |
| Метрики | SLA поддержки | EdTech: сценарии, LMS, уровни |
