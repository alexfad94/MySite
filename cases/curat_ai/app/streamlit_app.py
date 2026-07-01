"""Streamlit-приложение ИИ-куратора."""

import os
import sys
from pathlib import Path

CASE_ROOT = Path(__file__).resolve().parents[1]
SITE_ROOT = CASE_ROOT.parents[1]
sys.path.insert(0, str(CASE_ROOT))

import streamlit as st
import plotly.express as px
from dotenv import load_dotenv

load_dotenv(SITE_ROOT / ".env")
load_dotenv(CASE_ROOT / ".env")

os.environ.setdefault("CHROMA_PERSIST_DIR", str(CASE_ROOT / "chroma_db"))
os.environ.setdefault(
    "ANALYTICS_LOG_PATH",
    str(CASE_ROOT / "data" / "analytics" / "queries.jsonl"),
)

from src.curator.agent import CuratorAgent
from src.analytics.dashboard import (
    get_analytics_dataframe,
    scenario_summary,
    level_summary,
    top_questions,
    queries_over_time,
    citation_rate,
    generate_report_text,
)
from src.lms.stub_api import load_schedule, load_assignments, export_schedule_csv

st.set_page_config(
    page_title="CuratAI — ИИ-куратор",
    page_icon="🎓",
    layout="wide",
)

st.title("🎓 CuratAI — ИИ-куратор образовательной платформы")
st.caption("MVP: RAG + промпты + LMS-заглушка + аналитика")


@st.cache_resource
def get_agent():
    return CuratorAgent()


def chat_page():
    st.header("💬 Чат с куратором")

    col1, col2, col3 = st.columns(3)
    with col1:
        level = st.selectbox(
            "Уровень подготовки",
            options=["beginner", "advanced"],
            format_func=lambda x: "Начинающий" if x == "beginner" else "Продвинутый",
        )
    with col2:
        module_filter = st.selectbox(
            "Фильтр по модулю (RAG)",
            options=[None, "1", "2", "3"],
            format_func=lambda x: "Все модули" if x is None else f"Модуль {x}",
        )
    with col3:
        if st.button("🔄 Переиндексировать базу знаний"):
            with st.spinner("Индексация..."):
                get_agent().reindex()
            st.success("База знаний переиндексирована")

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "session_id" not in st.session_state:
        import uuid
        st.session_state.session_id = str(uuid.uuid4())

    examples = [
        "Когда сдавать первое домашнее задание?",
        "Объясни что такое функция в Python",
        "Материал слишком сложный, с чего начать?",
        "Поставь мне 5 за домашку",
    ]
    st.markdown("**Примеры вопросов:**")
    cols = st.columns(len(examples))
    for i, ex in enumerate(examples):
        if cols[i].button(ex, key=f"ex_{i}"):
            st.session_state.pending_question = ex
            st.rerun()

    with st.form("chat_form", clear_on_submit=True):
        q_col, btn_col = st.columns([6, 1])
        with q_col:
            question_input = st.text_input(
                "Вопрос",
                placeholder="Задайте вопрос куратору...",
                label_visibility="collapsed",
            )
        with btn_col:
            submitted = st.form_submit_button("Отправить", width="stretch")

    question = None
    if "pending_question" in st.session_state:
        question = st.session_state.pending_question
        del st.session_state.pending_question
    elif submitted and question_input and question_input.strip():
        question = question_input.strip()

    if question:
        st.session_state.messages.append({"role": "user", "content": question})

        if not os.getenv("OPENAI_API_KEY"):
            st.session_state.messages.append({
                "role": "assistant",
                "content": "Укажите OPENAI_API_KEY в файле `.env` для генерации ответов.",
            })
        else:
            with st.spinner("Куратор думает..."):
                try:
                    resp = get_agent().ask(
                        question=question,
                        level=level,
                        module_filter=module_filter,
                        session_id=st.session_state.session_id,
                    )
                    meta = f"Сценарий: {resp.scenario} | Уровень: {resp.level}"
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": resp.answer,
                        "meta": meta,
                    })
                except Exception as e:
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"Ошибка: {e}",
                    })
        st.rerun()

    st.markdown("**История диалога**")
    with st.container(height=480):
        if not st.session_state.messages:
            st.caption("Пока нет сообщений. Задайте вопрос выше.")
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("meta"):
                    st.caption(msg["meta"])


def analytics_page():
    st.header("📊 Аналитика запросов")

    df = get_analytics_dataframe()
    if df.empty:
        st.info("Запросов пока нет. Задайте вопросы в чате — они появятся здесь.")
        return

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Всего запросов", len(df))
    m2.metric("Уникальных сессий", df["session_id"].nunique())
    m3.metric("Сценариев", df["scenario"].nunique())
    m4.metric("Ответов с источником", f"{citation_rate():.0f}%")

    c1, c2 = st.columns(2)
    with c1:
        scen = scenario_summary()
        fig = px.pie(scen, names="scenario", values="count", title="По сценариям")
        st.plotly_chart(fig, width="stretch")
    with c2:
        lvl = level_summary()
        fig2 = px.bar(lvl, x="level", y="count", title="По уровню подготовки")
        st.plotly_chart(fig2, width="stretch")

    timeline = queries_over_time()
    if not timeline.empty:
        fig3 = px.line(timeline, x="date", y="count", title="Запросы по дням")
        st.plotly_chart(fig3, width="stretch")

    st.subheader("Топ вопросов")
    st.dataframe(top_questions(10), width="stretch")

    st.subheader("Отчёт")
    report = generate_report_text()
    st.markdown(report)
    st.download_button(
        "Скачать отчёт (.md)",
        data=report,
        file_name="analytics_report.md",
        mime="text/markdown",
    )


def lms_page():
    st.header("🏫 LMS — заглушка API")

    tab1, tab2, tab3 = st.tabs(["Расписание", "Задания", "Экспорт"])

    with tab1:
        schedule = load_schedule()
        st.json(schedule)

    with tab2:
        assignments = load_assignments()
        st.dataframe(assignments, width="stretch")

    with tab3:
        st.markdown("Имитация выгрузки данных для интеграции:")
        if st.button("Экспорт расписания в CSV"):
            path = export_schedule_csv()
            st.success(f"Сохранено: {path}")
            st.code(path.read_text(encoding="utf-8"), language="csv")


def about_page():
    st.header("ℹ️ О проекте")
    st.markdown("""
**CuratAI MVP** — ИИ-куратор для образовательной платформы.

### Возможности
- RAG-поиск по лекциям, методичкам и FAQ (Chroma + OpenAI Embeddings)
- Архитектура промптов: роль, сценарии, ограничения, адаптация уровня
- Few-shot примеры корректных и некорректных ответов
- Заглушка LMS (JSON расписание, CSV задания)
- Логирование и дашборд аналитики

### Документация
- `docs/ARCHITECTURE.md` — архитектура промптов и RAG
- `docs/KB_UPDATE_GUIDE.md` — обновление базы знаний
- `docs/ANALYTICS_REPORT.md` — структура аналитического отчёта

### Запуск
```bash
pip install -r requirements.txt
cp .env.example .env   # указать OPENAI_API_KEY
python scripts/index_knowledge_base.py
streamlit run app/streamlit_app.py
```
    """)


tab_chat, tab_analytics, tab_lms, tab_about = st.tabs([
    "💬 Чат", "📊 Аналитика", "🏫 LMS", "ℹ️ О проекте",
])

with tab_chat:
    chat_page()
with tab_analytics:
    analytics_page()
with tab_lms:
    lms_page()
with tab_about:
    about_page()
