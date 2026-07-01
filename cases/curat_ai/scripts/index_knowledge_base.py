#!/usr/bin/env python3
"""Скрипт индексации базы знаний."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from src.rag.indexer import index_knowledge_base, load_documents


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Индексация базы знаний CuratAI")
    parser.add_argument("--force", action="store_true", help="Переиндексация с нуля")
    args = parser.parse_args()

    docs = load_documents()
    print(f"Загружено документов: {len(docs)}")
    for d in docs:
        print(f"  - {d.metadata.get('source')} | {d.metadata}")

    print("\nИндексация в Chroma...")
    vs = index_knowledge_base(force=args.force)
    count = vs._collection.count()
    print(f"Готово. Чанков в индексе: {count}")


if __name__ == "__main__":
    main()
