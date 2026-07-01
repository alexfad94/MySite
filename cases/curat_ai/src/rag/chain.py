"""LangChain-цепочка RAG для куратора."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain_chroma import Chroma

from src.rag.retriever import create_retriever, format_context
from src.prompts.system_prompt import build_system_prompt
from src.prompts.few_shot_examples import format_few_shot_block


def _escape_prompt_braces(text: str) -> str:
    """Экранирует { } для LangChain ChatPromptTemplate."""
    return text.replace("{", "{{").replace("}", "}}")


HUMAN_TEMPLATE = """Контекст из базы знаний:
{context}

Данные LMS:
{lms_context}

Вопрос студента: {question}

Ответь как куратор, следуя системным инструкциям."""


def create_curator_chain(
    vectorstore: Chroma,
    level: str = "beginner",
    scenario: str = "general",
    model: str | None = None,
    k: int = 4,
    module_filter: str | None = None,
):
    """Создаёт LCEL-цепочку: retrieve → prompt → LLM."""
    llm = ChatOpenAI(model=model or "gpt-4o-mini", temperature=0.3)
    retriever = create_retriever(vectorstore, k=k, module=module_filter)

    system = _escape_prompt_braces(build_system_prompt(level=level, scenario=scenario))
    few_shot = _escape_prompt_braces(format_few_shot_block())

    prompt = ChatPromptTemplate.from_messages([
        ("system", system + "\n\n" + few_shot),
        ("human", HUMAN_TEMPLATE),
    ])

    def get_context(question: str) -> str:
        docs = retriever.invoke(question)
        return _escape_prompt_braces(format_context(docs))

    chain = (
        {
            "context": lambda x: get_context(x["question"]),
            "lms_context": lambda x: _escape_prompt_braces(x.get("lms_context", "")),
            "question": lambda x: x["question"],
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain
